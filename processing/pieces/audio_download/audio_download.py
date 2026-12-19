import logging
import os
import socket
import time
from datetime import datetime,timedelta,timezone
from typing import NoReturn
import requests
import yt_dlp
from pieces.audio_download.audio_response import AudioResponse
from shared.models.enum.execution_status import ExecutionStatus
from shared.db.database import Database
from shared.models.enum.execution_type import ExecutionType
from shared.storage.bucket import LocalStackS3
from src.exception.application import DomainException

AUDIO_DOWNLOAD_PATH = './audio_download'
BUCKET_NAME = "videostudy"
BRAZIL_TZ = timezone(timedelta(hours=-3))

logger = logging.getLogger(__name__)


class AudioDownload:
    def __init__(self, db: Database, storage: LocalStackS3):
        self.db = db
        self.storage = storage
        self.started_at = None
        self.tracking_id = None

        os.makedirs(AUDIO_DOWNLOAD_PATH, exist_ok=True)

    def download_audio_from_video(self, video_id: str, tracking_id: str | None) -> AudioResponse:
        log_ctx = {"video_id": video_id, "tracking_id": tracking_id}

        logger.info("Starting audio download flow", extra=log_ctx)

        if self._is_audio_already_generated(video_id):
            audio_path = self._get_audio_path(video_id)
            logger.info(
                "Audio already generated, returning cached path",
                extra={**log_ctx, "audio_path": audio_path},
            )
            return AudioResponse(video_id=video_id, audio_path=audio_path, tracking_id=tracking_id)

        self.started_at = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        self.tracking_id = tracking_id

        if tracking_id is None:
            tracking_id_created = self._create_tracking(video_id)
            self.tracking_id = tracking_id_created
            log_ctx["tracking_id"] = tracking_id_created
            logger.info("Tracking created", extra=log_ctx)

        if not self._has_internet_connection():
            logger.warning("No internet connection detected", extra=log_ctx)
            self._fail(
                "There is not internet connection to download audio from video",
                extra=log_ctx,
            )

        if not self._is_video_exists(video_id):
            logger.warning("Video does not exist on YouTube", extra=log_ctx)
            self._fail(
                "The video was not found by id, thereof, it is not possible to download its audio",
                extra=log_ctx,
            )

        audio_path = None
        try:
            audio_path = self._download_audio(video_id)
            logger.info("Audio downloaded locally", extra={**log_ctx, "audio_path": audio_path})
            bucket_path = f"{video_id}/audio/{video_id}.mp3"

            self._send_audio_to_bucket(audio_path, video_id,bucket_path)
            logger.info("Audio uploaded to bucket", extra={**log_ctx, "bucket": BUCKET_NAME})

            self.save_successfully_execution()
            self._save_audio_path(video_id,bucket_path)

            return AudioResponse(
                video_id=video_id,
                audio_path=bucket_path,
                tracking_id=self.tracking_id,
            )
        finally:
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                    logger.debug("Temporary audio file removed", extra={**log_ctx, "audio_path": audio_path})
                except OSError as e:
                    logger.warning(
                        "Failed to remove temporary audio file",
                        extra={**log_ctx, "audio_path": audio_path},
                        exc_info=True,
                    )

    def _download_audio(self, video_id: str) -> str:
        video_url = f"https://www.youtube.com/watch?v={video_id}"

        options = {
            'format': 'bestaudio/best',
            'outtmpl': f'{AUDIO_DOWNLOAD_PATH}/{video_id}.%(ext)s',
            'noplaylist': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        logger.debug("Calling yt_dlp to download audio", extra={"video_id": video_id, "video_url": video_url})
        
        MAX_RETRIES = 3
        
        for i in range(MAX_RETRIES):
            try:
                with yt_dlp.YoutubeDL(options) as ydl:
                    info = ydl.extract_info(video_url, download=True)
                    path = ydl.prepare_filename(info)
                    final_path = path.rsplit('.', 1)[0] + '.mp3'
                    logger.debug(
                        "yt_dlp finished",
                        extra={"video_id": video_id, "final_path": final_path},
                    )
                    return final_path
            except Exception as e:
                logger.exception(f"yt_dlp failed to download audio error: {str(e)}", extra={"video_id": video_id})
                if i == MAX_RETRIES - 1:
                    self._fail(
                        f"The following error occurred when trying download audio from  video: {str(e)}",
                        extra={"video_id": video_id},
                    )
                time.sleep(10)

    def _send_audio_to_bucket(self, audio_path: str, video_id: str, key: str) -> None:
        size = os.path.getsize(audio_path)
        logger.debug(
            "Uploading audio to bucket",
            extra={"video_id": video_id, "key": key, "size_bytes": size},
        )
        try:
            with open(audio_path, 'rb') as audio:
                self.storage.create_bucket(BUCKET_NAME)
                self.storage.write_object(BUCKET_NAME, key, audio.read())
        except Exception as e:
            logger.exception(
                "Failed to send audio to bucket",
                extra={"video_id": video_id, "key": key, "bucket": BUCKET_NAME},
            )
            self._fail(
                f"The following error occurred when trying send audio to the bucket: {str(e)}",
                extra={"video_id": video_id, "key": key},
            )

    def _is_audio_already_generated(self, video_id: str) -> bool:
        result = self.db.fetch_one(
            "SELECT COUNT(*) AS video_count FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL",
            (video_id,),
        )
        already = result['video_count'] > 0
        logger.debug(
            "Checked if audio already generated",
            extra={"video_id": video_id, "already_generated": already},
        )
        return already

    def _get_audio_path(self, video_id: str) -> str:
        result = self.db.fetch_one(
            "SELECT audio_path AS audio_path FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL",
            (video_id,),
        )

        if not result:
            logger.error("audio_path query returned no result", extra={"video_id": video_id})
            self._fail(
                "It was not possible to get audio_path because the value is none [AudioDownload]-[_get_audio_path()]-[if not result:]",
                extra={"video_id": video_id},
            )

        if result['audio_path'] is None:
            logger.error("audio_path is NULL", extra={"video_id": video_id})
            self._fail(
                "It was not possible to get audio_path because audio_path is none [AudioDownload]-[_get_audio_path()]-[if result['audio_path'] is None:]",
                extra={"video_id": video_id},
            )

        return result['audio_path']

    def _has_internet_connection(
        self,
        host: str = "8.8.8.8",
        port: int = 53,
        timeout: int = 3,
    ) -> bool:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            logger.debug("Internet connectivity check failed", extra={"host": host, "port": port})
            return False

    def _is_video_exists(self, video_id: str) -> bool:
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            r = requests.get(
                'https://www.youtube.com/oembed',
                params={'url': video_url, 'format': 'json'},
                timeout=5,
            )
            exists = r.status_code == 200
            logger.debug(
                "Checked if video exists",
                extra={"video_id": video_id, "status_code": r.status_code, "exists": exists},
            )
            return exists
        except Exception as e:
            logger.exception("Failed to verify if video exists", extra={"video_id": video_id})
            self._fail(
                f"The following error occurred when trying to verify if video exists: {str(e)}",
                extra={"video_id": video_id},
            )

    def _create_tracking(self, video_id: str) -> int:
        video_study_id = self._get_video_study_id(video_id)
        current_date = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")

        result = self.db.insert(
            "INSERT INTO tracking(video_study_id,started_at) VALUES(%s,%s)",
            (video_study_id, current_date),
        )
        logger.debug(
            "Inserted tracking row",
            extra={"video_id": video_id, "video_study_id": video_study_id, "tracking_id": result},
        )
        return result

    def _get_video_study_id(self, video_id: str) -> int:
        result = self.db.fetch_one("SELECT id FROM video_study WHERE video_id = %s", (video_id,))

        if not result:
            logger.error("video_study lookup returned no result", extra={"video_id": video_id})
            self._fail(
                "It was not possible to get video_study_id because  the value is none [AudioDownload]-[_get_video_study_id()]-[if n   result:]",
                extra={"video_id": video_id},
            )

        if result['id'] is None:
            logger.error("video_study.id is NULL", extra={"video_id": video_id})
            self._fail(
                "It was not possible to get video_study_id because result['id'] is none [AudioDownload]-[_get_video_study_id()]-[if resu['id'] is None:]",
                extra={"video_id": video_id},
            )

        return result['id']

    def save_successfully_execution(self) -> None:
        current_date = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        ctx = {"tracking_id": self.tracking_id}
        try:
            execution_id = self.db.insert("INSERT INTO execution(execution_type,started_at,end_at,status, error_description) VALUES(%s,%s,%s,%s,%s)",
                (
                    ExecutionType.AUDIO_DOWNLOAD.value,
                    self.started_at,
                    current_date,
                    ExecutionStatus.PASS.value,
                    None,
                ),
            )
            self.db.insert("INSERT INTO tracking_execution(tracking_id,execution_id) VALUES (%s,%s)",
                (self.tracking_id, execution_id),
                returning=None,
            )
            logger.debug("Success registration in database",
                extra={**ctx, "execution_id": execution_id},)
        except Exception as e:
            logger.exception("Failed to register successfully execution database", extra=ctx)
            raise DomainException(
                f"There was an error when trying to register successfully execution database. Tracking_id: {self.tracking_id}"
            ) from e

    def _save_audio_path(self, video_id: str, audio_path: str) -> None:
        try:
            logger.debug(f"Saving audio path for video_id: {video_id}")
            self.db.insert("UPDATE video_study SET audio_path = %s WHERE video_id = %s", (audio_path,video_id))

        except Exception as e:
            self._fail(f"It was not possible to save audio_path on database. Error: {str(e)}",extra={"video_id": video_id})
        
    def _register_error(self, error_description: str, extra: dict | None = None) -> None:
        if not error_description:
            raise DomainException("error_description is required to register an error")

        current_date = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        ctx = {"tracking_id": self.tracking_id, **(extra or {})}

        try:
            execution_id = self.db.insert(
                "INSERT INTO execution(execution_type,started_at,end_at,status, error_description) VALUES(%s,%s,%s,%s,%s)",
                (
                    ExecutionType.AUDIO_DOWNLOAD.value,
                    self.started_at,
                    current_date,
                    ExecutionStatus.FAIL.value,
                    error_description,
                ),
            )
            self.db.insert(
                "INSERT INTO tracking_execution(tracking_id,execution_id) VALUES (%s,%s)",
                (self.tracking_id, execution_id),
                returning=None,
            )
            logger.debug(
                "Error registered in database",
                extra={**ctx, "execution_id": execution_id, "error_description": error_description},
            )
        except Exception as e:
            logger.exception("Failed to register error on database", extra=ctx)
            raise DomainException(
                f"There was an error when trying to register error on database. Tracking_id: {self.tracking_id}"
            ) from e

    def _fail(self, msg: str, extra: dict | None = None) -> NoReturn:
        logger.error(
            "Audio download flow failed",
            extra={"tracking_id": self.tracking_id, **(extra or {})},
        )
        self._register_error(msg, extra=extra)
        raise DomainException(
            f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}"
        )