from datetime import datetime, timedelta,timezone
import os
from typing import NoReturn
from pieces.ai_questions.ai_questions_response import AiQuestionsResponse
from shared.ai.prompt.ai_questions import SYSTEM_PROMPT_AI_QUESTIONS, USER_PROMPT_AI_QUESTIONS
from shared.ai.orchestrator.orchestrator import AiOrchestrator
from shared.utils.logger import DailyLogger
from shared.models.enum.execution_type import ExecutionType
from shared.exception.application import DomainException
from shared.db.database import Database
from shared.execution.executionRegistration import ExecutionRegistration
from shared.storage.bucket import LocalStackS3
from shared.utils.logger import logger

AUDIO_DOWNLOAD_PATH = './audio_download'
BUCKET_NAME = "videostudy"
BRAZIL_TZ = timezone(timedelta(hours=-3))


class AiQuestions:
    def __init__(self, db: Database, storage: LocalStackS3, executionRegistration: ExecutionRegistration, orchestrator: AiOrchestrator):
        self.db = db
        self.storage = storage
        self.executionRegistration = executionRegistration
        self.started_at = None
        self.tracking_id = None
        self.orchestrator = orchestrator

        os.makedirs(AUDIO_DOWNLOAD_PATH, exist_ok=True)

    def generate_video_questions(self, video_id: str, transcription_path: str,tracking_id: int) -> AiQuestionsResponse:
        if not transcription_path:
            self._fail(f"The transcription_path variable was not informed, so, it is not possible to generate audio questions")

        logger.info(f"Starting audio questions flow for video_id: {video_id}")

        if self._is_audio_questions_already_generated(video_id):
            questions_path = self._get_audio_questions_path(video_id)
            logger.info(
                "Audio questions already generated, returning cached path",
            )
            return AiQuestionsResponse(video_id=video_id, questions_path=questions_path, tracking_id=tracking_id)

        self.started_at = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        self.tracking_id = tracking_id

        if tracking_id is None:
            tracking_id_created = self.executionRegistration.create_tracking(video_id,ExecutionType.AI_CONTENT_QUESTIONS)
            self.tracking_id = tracking_id_created
            logger.info("Tracking created")

        transcription_data = self._get_transcription_from_bucket(transcription_path)

        try:
            llm_response = self.orchestrator.chat_llm(SYSTEM_PROMPT_AI_QUESTIONS,USER_PROMPT_AI_QUESTIONS.format(transcription=transcription_data))
        except Exception as e:
            self._fail(f"The following error occurred when trying to generating questions using llm: {str(e)}")
            raise e

        questions_path = self._save_questions_to_bucket(video_id,llm_response.llm_response)

        self._save_questions_path(video_id,questions_path)

        try:    
            self.executionRegistration.save_successfully_execution(self.tracking_id,self.started_at, ExecutionType.AI_CONTENT_QUESTIONS) 
        except Exception as e:
            self._fail(f"The following error occurred when trying to insert successfully execution ai questions: {str(e)}")
            raise e 

        return AiQuestionsResponse(video_id=video_id,questions_path=questions_path,tracking_id=self.tracking_id) 

    def _is_audio_questions_already_generated(self,video_id: str) -> bool:
        result = self.db.fetch_one(
            "SELECT COUNT(*) AS video_questions_count FROM video_study WHERE video_id = %s AND questions_path IS NOT NULL",
            (video_id,),
        )
        already = result['video_questions_count'] > 0
        logger.debug(
            "Checked if audio questions already generated",
        )
        return already   

    def _get_audio_questions_path(self, video_id: str) -> str:
        result = self.db.fetch_one(
            "SELECT questions_path AS questions_path_content FROM video_study WHERE video_id = %s AND questions_path IS NOT NULL",
            (video_id,),
        )

        if not result:
            logger.error("questions_path_content query returned no result")
            self._fail(
                "It was not possible to get questions_path_content because the value is none",
                extra={"video_id": video_id},
            )

        if result['questions_path_content'] is None:
            logger.error("audio_path is NULL")
            self._fail(
                "It was not possible to get questions_path_content because audio_path is none",
                extra={"video_id": video_id},
            )

        return result['questions_path_content'] 

    def _get_transcription_from_bucket(self, transcription_path: str) -> str:
        try:
              transcription_data = self.storage.read_object(BUCKET_NAME, transcription_path)
              return transcription_data
        except Exception as e:
            logger.error(f"the following error occurred when trying to get transcription data from bucket: {str(e)}")
            self._fail(
                f"the following error occurred when trying to get transcription data from bucket: {str(e)}")

    def _save_questions_to_bucket(self, video_id: str, questions: str) -> None:
        key = f"{video_id}/questions/{video_id}.json"
        logger.debug("Uploading summary to bucket",)
        try:
            self.storage.create_bucket(BUCKET_NAME)
            self.storage.write_object(BUCKET_NAME, key, questions)
            return key
        except Exception as e:
            logger.exception("Failed to send audio questions to bucket")
            self._fail(
                f"The following error occurred when trying send audio questions to the bucket: {str(e)}",
                extra={"video_id": video_id, "key": key},
            )
            raise e
    
    def _save_questions_path(self, video_id: str, questions_path: str) -> None:
        try:
            logger.debug(f"Saving questions_path for video_id: {video_id}")
            self.db.insert("UPDATE video_study SET questions_path = %s WHERE video_id = %s", (questions_path,video_id))

        except Exception as e:
            self._fail(f"It was not possible to save video questions on database. Error: {str(e)}",extra={"video_id": video_id})
            raise e

    def _fail(self, msg: str, extra: dict | None = None) -> NoReturn:
        logger.error(
            "Audio summary flow failed",
        )
        self.executionRegistration._register_error(msg, self.tracking_id, self.started_at,ExecutionType.AI_CONTENT_QUESTIONS, extra=extra)
        raise DomainException(
            f"There was an error when trying to generate questions. Tracking_id: {self.tracking_id}. Message: {msg}"
        )