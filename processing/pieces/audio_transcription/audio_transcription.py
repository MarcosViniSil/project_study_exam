from datetime import datetime, timedelta, timezone
import logging
import os
from typing import NoReturn
from pieces.audio_transcription.audio_transcription_response import (
    AudioTranscriptionResponse,
)
from shared.config.whisper_config import get_whisper_config
from shared.execution.executionRegistration import ExecutionRegistration
from src.exception.application import DomainException
from shared.db.database import Database
from shared.storage.bucket import LocalStackS3
import whisper

AUDIO_DOWNLOAD_PATH = "./audio_download"
BUCKET_NAME = "videostudy"
BRAZIL_TZ = timezone(timedelta(hours=-3))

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
            tracking_id_created = self.executionRegistration.create_tracking(video_id)
            self.tracking_id = tracking_id_created
            log_ctx["tracking_id"] = tracking_id_created
            logger.info("Tracking created", extra=log_ctx)

        if audio_path.startswith("http"):
            bucket_key_splitted = audio_path.split(BUCKET_NAME + "/")
            if len(bucket_key_splitted) != 2:
                self._fail(
                    f"The object {bucket_key_splitted} has length different of two, so, is not possible to obtain object key"
                )

            bucket_key = bucket_key_splitted[1]
            if not self.storage.object_exists(BUCKET_NAME, bucket_key):
                self._fail(f"The object {bucket_key} does not exists on bucket")


    def _use_whisper(self, audio_path: str) -> str:
        #model = whisper.load_model(self.whisper_config.model_size)
        #result = model.transcribe(audio_path, language=self.whisper_config.language, fp16=False, verbose=True)
        #print(result['text'])
        pass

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
        self.executionRegistration._register_error(msg, self.tracking_id,self.started_at, extra=extra)
        raise DomainException(
            f"There was an error when trying to transcript audio. Tracking_id: {self.tracking_id}"
        )
