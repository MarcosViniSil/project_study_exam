from datetime import datetime, timedelta,timezone
import logging
import os
from typing import NoReturn
from pieces.ai_summary.ai_summary_response import AiSummaryResponse
from shared.ai.orchestrator.orchestrator import AiOrchestrator
from shared.ai.prompt.ai_summary import SYSTEM_PROMPT_AI_SUMMARY, USER_PROMPT_AI_SUMMARY
from shared.utils.logger import DailyLogger
from shared.models.enum.execution_type import ExecutionType
from shared.exception.application import DomainException
from shared.db.database import Database
from shared.execution.executionRegistration import ExecutionRegistration
from shared.storage.bucket import LocalStackS3

AUDIO_DOWNLOAD_PATH = './audio_download'
BUCKET_NAME = "videostudy"
BRAZIL_TZ = timezone(timedelta(hours=-3))

logger = DailyLogger("video_study")

class AiSummary:
    def __init__(self, db: Database, storage: LocalStackS3, executionRegistration: ExecutionRegistration, orchestrator: AiOrchestrator):
        self.db = db
        self.storage = storage
        self.executionRegistration = executionRegistration
        self.started_at = None
        self.tracking_id = None
        self.orchestrator = orchestrator

        os.makedirs(AUDIO_DOWNLOAD_PATH, exist_ok=True)

    def summarize_video(self, video_id: str, transcription_path: str,tracking_id: int) -> AiSummaryResponse:
        if not transcription_path:
            self._fail(f"The transcription_path variable was not informed, so, it is not possible to generate audio summary")

        logger.info("Starting audio summary flow")

        if self._is_audio_summary_already_generated(video_id):
            summary_path = self._get_audio_summary_path(video_id)
            logger.info(
                "Audio summary already generated, returning cached path",
            )
            return AiSummaryResponse(video_id=video_id, summary_path=summary_path, tracking_id=tracking_id)

        self.started_at = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        self.tracking_id = tracking_id

        if tracking_id is None:
            tracking_id_created = self.executionRegistration.create_tracking(video_id,ExecutionType.AI_CONTENT_SUMMARY)
            self.tracking_id = tracking_id_created
            logger.info("Tracking created")

        transcription_data = self._get_transcription_from_bucket(transcription_path)

        try:
            llm_response = self.orchestrator.chat_llm(SYSTEM_PROMPT_AI_SUMMARY,USER_PROMPT_AI_SUMMARY.format(transcription=transcription_data))
        except Exception as e:
            self._fail(f"The following error occurred when trying to generating audio summary using llm: {str(e)}")
            raise e        
        
        summary_path = self._save_summary_to_bucket(video_id,llm_response.llm_response)

        self._save_summary_path(video_id,summary_path)
            
        try:    
            self.executionRegistration.save_successfully_execution(self.tracking_id,self.started_at, ExecutionType.AI_CONTENT_QUESTIONS) 
        except Exception as e:
            self._fail(f"The following error occurred when trying to insert successfully execution ai questions: {str(e)}")
            raise e  

        return AiSummaryResponse(video_id=video_id,summary_path=summary_path,tracking_id=self.tracking_id) 


    def _is_audio_summary_already_generated(self,video_id: str) -> bool:
        result = self.db.fetch_one(
            "SELECT COUNT(*) AS video_summary_count FROM video_study WHERE video_id = %s AND summary_path IS NOT NULL",
            (video_id,),
        )
        already = result['video_summary_count'] > 0
        logger.debug(
            "Checked if audio summary already generated",
        )
        return already   

    def _get_audio_summary_path(self, video_id: str) -> str:
        result = self.db.fetch_one(
            "SELECT summary_path AS summary_path_content FROM video_study WHERE video_id = %s AND summary_path IS NOT NULL",
            (video_id,),
        )

        if not result:
            logger.error("summary_path_content query returned no result")
            self._fail(
                "It was not possible to get summary_path_content because the value is none",
                extra={"video_id": video_id},
            )

        if result['summary_path_content'] is None:
            logger.error("audio_path is NULL")
            self._fail(
                "It was not possible to get summary_path_content because audio_path is none",
                extra={"video_id": video_id},
            )

        return result['summary_path_content'] 

    def _get_transcription_from_bucket(self, transcription_path: str) -> str:
        try:
              transcription_data = self.storage.read_object(BUCKET_NAME, transcription_path)
              return transcription_data
        except Exception as e:
            logger.error(f"the following error occurred when trying to get transcription data from bucket: {str(e)}")
            self._fail(
                f"the following error occurred when trying to get transcription data from bucket: {str(e)}")

    def _save_summary_to_bucket(self, video_id: str, summary: str) -> None:
        key = f"{video_id}/summary/{video_id}.md"
        logger.debug("Uploading summary to bucket",)
        try:
            self.storage.create_bucket(BUCKET_NAME)
            self.storage.write_object(BUCKET_NAME, key, summary)
            return key
        except Exception as e:
            logger.exception("Failed to send audio summary to bucket")
            self._fail(
                f"The following error occurred when trying send audio summary to the bucket: {str(e)}",
                extra={"video_id": video_id, "key": key},
            )
            raise e
    
    def _save_summary_path(self, video_id: str, summary_path: str) -> None:
        try:
            logger.debug(f"Saving summary_path for video_id: {video_id}")
            self.db.insert("UPDATE video_study SET summary_path = %s WHERE video_id = %s", (summary_path,video_id))

        except Exception as e:
            self._fail(f"It was not possible to save video summary on database. Error: {str(e)}",extra={"video_id": video_id})
            raise e

    def _fail(self, msg: str, extra: dict | None = None) -> NoReturn:
        logger.error(
            "Audio summary flow failed",
        )
        self.executionRegistration._register_error(msg, self.tracking_id, self.started_at,ExecutionType.AI_CONTENT_SUMMARY, extra=extra)
        raise DomainException(
            f"There was an error when trying to summary audio. Tracking_id: {self.tracking_id}"
        )