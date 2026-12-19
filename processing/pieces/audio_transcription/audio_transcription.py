from datetime import datetime, timedelta, timezone
import logging
import os
from typing import NoReturn
from pieces.audio_transcription.audio_transcription_response import (
    AudioTranscriptionResponse,
)
from shared.models.enum.execution_type import ExecutionType
from shared.config.whisper_config import get_whisper_config
from shared.execution.executionRegistration import ExecutionRegistration
from src.exception.application import DomainException
from shared.db.database import Database
from shared.storage.bucket import LocalStackS3
import whisper

AUDIO_DOWNLOAD_PATH = "./audio_download"
BUCKET_NAME = "videostudy"
BRAZIL_TZ = timezone(timedelta(hours=-3))
TRANSCRIPTION_FOLDER="transcription"

logger = logging.getLogger(__name__)


class AudioTranscription:
    def __init__(
        self,
        db: Database,
        storage: LocalStackS3,
        executionRegistration: ExecutionRegistration,
    ):
        self.db = db
        self.storage = storage
        self.executionRegistration = executionRegistration
        self.started_at = None
        self.tracking_id = None
        
        self.whisper_config = get_whisper_config()

        os.makedirs(AUDIO_DOWNLOAD_PATH, exist_ok=True)

    def transcription_audio(
        self, audio_path: str, video_id: str, tracking_id: str
    ) -> AudioTranscriptionResponse:
        log_ctx = {"video_id": video_id, "tracking_id": tracking_id}

        logger.info("Starting audio transcription flow", extra=log_ctx)

        if not audio_path:
            self._fail(f"The audio_path variable was not informed, so, it is not possible to generate audio transcription")

        if self._is_audio_transcription_already_generated(video_id):
            audio_transcription_path = self._get_audio_transcription_path(video_id)
            logger.info(
                "Audio transcription generated, returning cached path",
                extra={**log_ctx, "audio_path": audio_path},
            )
            return AudioTranscriptionResponse(
                video_id=video_id,
                transcription_url=audio_transcription_path,
                tracking_id=tracking_id,
            )

        self.started_at = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        self.tracking_id = tracking_id

        if tracking_id is None:
            tracking_id_created = self.executionRegistration.create_tracking(video_id, ExecutionType.AUDIO_TRANSCRIPTION)
            self.tracking_id = tracking_id_created
            log_ctx["tracking_id"] = tracking_id_created
            logger.info("Tracking created", extra=log_ctx)


        if not self.storage.object_exists(BUCKET_NAME, audio_path):
            self._fail(f"The object {audio_path} does not exists on bucket")

        file_data = self.storage.read_object(BUCKET_NAME, audio_path, encoding=None)

        local_path = f"{AUDIO_DOWNLOAD_PATH}/{TRANSCRIPTION_FOLDER}/{video_id}.mp3"

        try:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, "wb") as file:
                file.write(file_data)

            transcription = self._get_transcription(local_path)
            bucket_path = self._save_transcription_to_bucket(video_id=video_id,    transcription=transcription)

            self.executionRegistration.save_successfully_execution(self.tracking_id,self.  started_at, ExecutionType.AUDIO_TRANSCRIPTION)
            self._save_transcription_path(video_id=video_id,   audio_transcription_path=bucket_path)

            return AudioTranscriptionResponse(video_id=video_id,transcription_url=bucket_path,tracking_id=self.tracking_id)
        finally:
            if local_path and os.path.exists(local_path):
                try:
                    os.remove(local_path)
                    logger.debug("Temporary audio file to transcription removed", extra={**log_ctx, "audio_path": audio_path})
                except OSError as e:
                    logger.warning(
                        "Failed to remove temporary audio file transcription",
                        extra={**log_ctx, "audio_path": audio_path},
                        exc_info=True,
                    )


    def _get_transcription(self, audio_path: str) -> str:
        logger.debug(f"generating transcript from audio: {audio_path}")
        try:
            model = whisper.load_model(self.whisper_config.model_size)
            result = model.transcribe(audio_path, language=self.whisper_config.language, fp16=False, verbose=True)
            return result['text']
        except Exception as e:
            logger.exception("Failed to generate transcript from audio")
            self._fail(f"The following error occurred when trying to generate transcription: {str(e)}")

    def _save_transcription_to_bucket(self, video_id: str, transcription: str) -> None:
        key = f"{video_id}/audio2transcription/{video_id}.txt"
        logger.debug(
            "Uploading audio_transcription to bucket",
            extra={"video_id": video_id, "key": key, "size": len(transcription)},
        )
        try:
            self.storage.create_bucket(BUCKET_NAME)
            self.storage.write_object(BUCKET_NAME, key, transcription)
            return key
        except Exception as e:
            logger.exception(
                "Failed to send audio transcription to bucket",
                extra={"video_id": video_id, "key": key, "bucket": BUCKET_NAME},
            )
            self._fail(
                f"The following error occurred when trying send audio transcription to the bucket: {str(e)}",
                extra={"video_id": video_id, "key": key},
            )

    def _save_transcription_path(self, video_id: str, audio_transcription_path: str) -> None:
        try:
            logger.debug(f"Saving audio audio_transcription_path for video_id: {video_id}")
            self.db.insert("UPDATE video_study SET transcription_path = %s WHERE video_id = %s", (audio_transcription_path,video_id))

        except Exception as e:
            self._fail(f"It was not possible to save transcription_path on database. Error: {str(e)}",extra={"video_id": video_id})

    def _is_audio_transcription_already_generated(self, video_id: str) -> str:
        result = self.db.fetch_one(
            "SELECT COUNT(*) AS video_count FROM video_study WHERE video_id = %s AND transcription_path IS NOT NULL",
            (video_id,),
        )
        already = result["video_count"] > 0
        logger.debug(
            "Checked if audio transcription already generated",
            extra={"video_id": video_id, "already_generated": already},
        )
        return already

    def _get_audio_transcription_path(self,video_id: str) -> str:
        result = self.db.fetch_one(
            "SELECT transcription_path AS audio_transcription_path FROM video_study WHERE video_id = %s AND transcription_path IS NOT NULL",
            (video_id,),
        )

        if not result:
            logger.error("audio_transcription_path query returned no result", extra={"video_id": video_id})
            self._fail(
                "It was not possible to get audio_transcription_path because the value result is none",
                extra={"video_id": video_id},
            )

        if result['audio_transcription_path'] is None:
            logger.error("audio_transcription_path is NULL", extra={"video_id": video_id})
            self._fail(
                "It was not possible to get audio_transcription_path because audio_transcription_path is none",
                extra={"video_id": video_id},
            )

        return result['audio_transcription_path']

    def _fail(self, msg: str, extra: dict | None = None) -> NoReturn:
        logger.error(
            "Audio download flow failed",
            extra={"tracking_id": self.tracking_id, **(extra or {})},
        )
        self.executionRegistration._register_error(msg, self.tracking_id,self.started_at,ExecutionType.AUDIO_TRANSCRIPTION, extra=extra)
        raise DomainException(
            f"There was an error when trying to transcript audio. Tracking_id: {self.tracking_id}"
        )
