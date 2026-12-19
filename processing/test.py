import yt_dlp

from pieces.audio_download.audio_download import AudioDownload
from pieces.audio_transcription.audio_transcription import AudioTranscription
from pieces.audio_download.audio_response import AudioResponse
from pieces.ai_summary.ai_summary import AiSummary
from pieces.audio_transcription.audio_transcription_response import AudioTranscriptionResponse
from shared.execution.executionRegistration import ExecutionRegistration
from shared.db.database import Database
from shared.storage.bucket import LocalStackS3


def baixar_audio(url: str, pasta: str = "./publico") -> str:
    opcoes = {
        "format": "bestaudio/best",
        "outtmpl": f"{pasta}/%(title)s.%(ext)s",
        "noplaylist": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    with yt_dlp.YoutubeDL(opcoes) as ydl:
        info = ydl.extract_info(url, download=True)
        caminho = ydl.prepare_filename(info)

    # Depois da conversão, a extensão muda para .mp3
    return caminho.rsplit(".", 1)[0] + ".mp3"


import requests


def video_existe_oembed(url: str) -> bool:
    r = requests.get(
        "https://www.youtube.com/oembed",
        params={"url": url, "format": "json"},
        timeout=5,
    )
    print(r.url)
    return r.status_code == 200


# print(video_existe_oembed("https://www.youtube.com/watch?v=Az3fs-Vq2Cc&list=RD1kEMUKGcr1U&index=9"))

# arquivo = baixar_audio('https://www.youtube.com/watch?v=eNvUS-6PTbs&list=RDpWO718iy5mY&#index=18')
# print('Salvo em:', arquivo)

db = Database()
storage = LocalStackS3()
execution = ExecutionRegistration(db)
print(storage.list_objects("videostudy"))


audio_download = AudioDownload(db=db,storage=storage,executionRegistration=execution)
audio_download_response: AudioResponse = audio_download.download_audio_from_video_id("W4A90WmsEko", None)

audio_transcription = AudioTranscription(db=db, storage=storage,executionRegistration=execution)
transcription_response: AudioTranscriptionResponse = audio_transcription.transcription_audio(
    audio_download_response.audio_path,
    audio_download_response.video_id,
    audio_download_response.tracking_id,
)

ai_summary = AiSummary(db=db, storage=storage,executionRegistration=execution)
ai_summary.summarize_video(tracking_id=transcription_response.tracking_id,transcription_path=transcription_response.transcription_url,video_id=transcription_response.video_id)
