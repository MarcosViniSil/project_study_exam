import yt_dlp

from pieces.audio_download.audio_download import AudioDownload
from pieces.audio_transcription.audio_transcription import AudioTranscription
from pieces.audio_download.audio_response import AudioResponse
from pieces.ai_summary.ai_summary import AiSummary
from pieces.audio_transcription.audio_transcription_response import AudioTranscriptionResponse
from pieces.ai_questions.ai_questions import AiQuestions
from shared.ai.orchestrator.orchestrator import AiOrchestrator
from shared.ai.caller.openai_caller import OpenAiCaller
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.caller.rest_caller import RestCaller
from shared.ai.entities.provider_config import ProviderConfig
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
orchestrator = AiOrchestrator(2)
print(storage.list_objects("videostudy"))


audio_download = AudioDownload(db=db,storage=storage,executionRegistration=execution)
audio_download_response: AudioResponse = audio_download.download_audio_from_video_id("nmXZiVVLRkk", None)

audio_transcription = AudioTranscription(db=db, storage=storage,executionRegistration=execution)
transcription_response: AudioTranscriptionResponse = audio_transcription.transcription_audio(
    audio_download_response.audio_path,
    audio_download_response.video_id,
    audio_download_response.tracking_id,
)

ai_summary = AiSummary(db=db, storage=storage,executionRegistration=execution, orchestrator=orchestrator)
res = ai_summary.summarize_video(tracking_id=transcription_response.tracking_id,transcription_path=transcription_response.transcription_url,video_id=transcription_response.video_id)
print("res.summary_path ",res.summary_path)

#ai_questions = AiQuestions(db=db, storage=storage,executionRegistration=execution, #orchestrator=orchestrator)
#ai_questions.generate_video_questions(tracking_id=transcription_response.tracking_id,#transcription_path=transcription_response.transcription_url,#video_id=transcription_response.video_id)

#config = ProviderConfig(url="https://api.openai.com/v1",api_key="sk-" ,model_name="gpt-5.6-luna", temperature=1)
#config = ProviderConfig(url="https://api.deepseek.com",api_key="sk-" ,model_name="deepseek-flash")


#messages:list[MessageProviderDefinition] = [MessageProviderDefinition(role="user",#content="O que é a vida?")]
#
#params = {
#    "temperature": 0.6,
#    "top_p": 1,
#    "stream": False,
#    "reasoning_effort": "medium",
#}
#
#caller = OpenAiCaller(config,messages,None)
#
#print(caller.chat())


#orch = AiOrchestrator()