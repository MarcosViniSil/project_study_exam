from datetime import datetime, timedelta
from pieces.audio_download.audio_response import AudioResponse
from processing.shared.models.enum.execution_status import ExecutionStatus
from shared.db.database import Database
from shared.storage.bucket import LocalStackS3
import socket
from time import sleep, timezone
import requests
import yt_dlp
import os
from src.exception.application import DomainException
from shared.models.enum.execution_type import ExecutionType

AUDIO_DOWNLOAD_PATH = './audio_download'
BUCKET_NAME = "videostudy"
os.makedirs(AUDIO_DOWNLOAD_PATH,exist_ok=True)

BRAZIL_TZ = timezone(timedelta(hours=-3))

class AudioDownload:
    def __init__(self, db: Database, storage: LocalStackS3):
        self.db = db
        self.storage = storage
        self.started_at = None
        self.tracking_id = None

    def download_audio_from_video(self, video_id: str, tracking_id: str | None) -> AudioResponse:
        """"
        the download audio already completed? if so, return the url audio from the bucket
        
        the download is not completed? create a new tracking_id, get the audio, return 
        the audio path and the tracking_id created by this module and insert into the table execution the success and in the table video_study the audio_path
        
        if any error occurs, insert into table execution the error and return an Exception
        """

        if self._is_audio_already_generated(video_id):
            audio_path = self._get_audio_path(video_id)
            return AudioResponse(video_id=video_id,audio_path=audio_path, tracking_id=tracking_id)

        self.started_at = datetime.now(BRAZIL_TZ).date().strftime("%Y-%m-%d HH:MM")

        self.tracking_id = tracking_id

        if tracking_id is None:
            tracking_id_created = self._create_tracking(video_id)
            self.tracking_id = tracking_id_created

        if not self._has_internet_connection():
            self._register_error("There is not internet connection to download audio from video")
            sleep(60)
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")

        if not self._is_video_exists:
            self._register_error("The video was not found by id, thereof, it is not possible to download its audio")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")

        try:
            audio_path = self._download_audio(video_id)
            self._send_audio_to_bucket(audio_path,video_id)
        finally:
            if audio_path:
                os.remove(audio_path)
    
    def _download_audio(self,video_id: str) -> str:
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        
        options = {
            'format': 'bestaudio/best',
            'outtmpl': f'{AUDIO_DOWNLOAD_PATH}/%(title)s.%(ext)s',
            'noplaylist': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(video_url, download=True)
                path = ydl.prepare_filename(info)
        except Exception as e:
            raise DomainException(f"The following error occurred when trying to download audio from video: {str(e)}")

        return path.rsplit('.', 1)[0] + '.mp3'

    def _send_audio_to_bucket(self, audio_path: str, video_id: str) -> None:
        key = f"{video_id}/audio/{video_id}.mp3"
        try:
            with open(audio_path, 'rb') as audio:
                self.storage.create_bucket(BUCKET_NAME)
                self.storage.write_object(BUCKET_NAME,key,audio.read())
                audio.close()
        except Exception as e:
            raise DomainException(f"The following error occurred when trying send audio to the bucket: {str(e)}")
        
    def _is_audio_already_generated(self,video_id: str) -> bool:
        result = self.db.fetch_one("SELECT COUNT(*) AS video_count FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL", (video_id,))

        if not result:
            self._register_error("It was not possible verify if video already been processed because response is none [AudioDownload]- [_is_audio_already_generated()]-[if not result:]")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")
        
        if result['video_count'] is None:
            self._register_error("It was not possible to get audio_path because the value is none [AudioDownload]-[_get_audio_path()]-[if not result:]")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")

        return result['video_count'] > 0

    def _get_audio_path(self,video_id: str) -> str:
        result = self.db.fetch_one("SELECT audio_path AS video_count FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL", (video_id,))

        if not result:
            self._register_error("It was not possible to get audio_path because the value is none [AudioDownload]-[_get_audio_path()]-[if not result:]")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")

        if result['audio_path'] is None:
            self._register_error("It was not possible to get audio_path because audio_path is none [AudioDownload]-[_get_audio_path()]-[if result['audio_path'] is None:]")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")

        return result['audio_path']

    def _has_internet_connection(self,host: str = "8.8.8.8",port: int = 53,timeout: int = 3,) -> bool:
        try:
            with socket.create_connection(
                (host, port),
                timeout=timeout,
            ):
                return True
        except OSError:
            return False

    def _is_video_exists(self, videoId: str) -> bool:
        video_url = f"https://www.youtube.com/watch?v={videoId}"
        r = requests.get(
                'https://www.youtube.com/oembed',
                params={'url': video_url, 'format': 'json'},
                timeout=5,
            )
        return r.status_code == 200

    def _create_tracking(self, video_id: str) -> None:
        video_study_id = self._get_video_study_id(video_id)
        
        current_date = datetime.now(BRAZIL_TZ).date().strftime("%Y-%m-%d HH:MM")
        
        result = self.db.insert("INSERT INTO tracking(video_study_id,started_at) VALUES(%s,%s)",(video_study_id,current_date))

        return result

    def _get_video_study_id(self,video_id: str) -> int:
        result = self.db.fetch_one("SELECT id FROM video_study WHERE video_id = %s", (video_id,))

        if not result:
            self._register_error("It was not possible to get video_study_id because  the value is none [AudioDownload]-[_get_video_study_id()]-[if n   result:]")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")
        
        if result['id'] is None:
            self._register_error("It was not possible to get video_study_id because result['id'] is none [AudioDownload]-[_get_video_study_id()]-[if resu['id'] is None:]")
            raise DomainException(f"There was an error when trying to download audio from video. Tracking_id: {self.tracking_id}")

        return result['id']


    def _register_error(self,error_description: str) -> None:
        if not error_description:
            raise DomainException("error_description is required to register an error")
        
        current_date = datetime.now(BRAZIL_TZ).date().strftime("%Y-%m-%d HH:MM")
        execution_id = self.db.insert(
            "INSERT INTO execution(execution_type,started_at,end_at,status,error_description) VALUES(%s,%s,%s,%s,%s)",
            (str(ExecutionType.AUDIO_DOWNLOAD),self.started_at,current_date,str(ExecutionStatus.FAIL)))

        self.db.insert("INSERT INTO tracking_execution(tracking_id,execution_id) VALUES ",
            (self.tracking_id,execution_id))

        
        
