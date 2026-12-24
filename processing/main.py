from pieces.audio_download.audio_download import AudioDownload
from pieces.audio_transcription.audio_transcription import AudioTranscription
from pieces.ai_summary.ai_summary import AiSummary
from pieces.ai_questions.ai_questions import AiQuestions
from input.video_manager import is_csv_already_processed, read_files,get_video_id_list, update_video_metadata
from input.video_database import create_video_into_database
from pieces.audio_download.audio_response import AudioResponse
from pieces.audio_transcription.audio_transcription_response import AudioTranscriptionResponse
from shared.ai.entities.processing_response import ProcessingResponse
from shared.ai.orchestrator.orchestrator import AiOrchestrator
from shared.db.database import Database
from shared.execution.executionRegistration import ExecutionRegistration
from shared.storage.bucket import LocalStackS3
import os
import pandas as pd

CSV_FOLDER = "./study_contents"
os.makedirs(CSV_FOLDER, exist_ok=True)

db = Database()
storage = LocalStackS3()
execution = ExecutionRegistration(db)
orchestrator = AiOrchestrator()

audio_download = AudioDownload(db=db,storage=storage,executionRegistration=execution)

audio_transcription = AudioTranscription(db=db, storage=storage,executionRegistration=execution)

ai_summary = AiSummary(db=db, storage=storage,executionRegistration=execution, orchestrator=orchestrator)

ai_questions = AiQuestions(db=db, storage=storage,executionRegistration=execution, orchestrator=orchestrator)


def process_video(video_id: str) -> ProcessingResponse:
    audio_download_response: AudioResponse = audio_download.download_audio_from_video_id(video_id, None)

    transcription_response: AudioTranscriptionResponse = audio_transcription.           transcription_audio(
        audio_download_response.audio_path,
        audio_download_response.video_id,
        audio_download_response.tracking_id,
    )
    ai_summary_response = ai_summary.summarize_video(tracking_id=transcription_response.tracking_id,transcription_path=transcription_response.transcription_url,video_id=transcription_response.video_id)

    ai_questions_response = ai_questions.generate_video_questions(tracking_id=transcription_response.tracking_id,transcription_path=transcription_response.transcription_url,video_id=transcription_response.video_id)

    return ProcessingResponse(video_id=video_id,audio_path=audio_download_response.audio_path,transcription_path=transcription_response.transcription_url,summary_path=ai_summary_response.summary_path,questions_path=ai_questions_response.questions_path)


i = 0

csv_files = read_files(CSV_FOLDER)

while(i < 1):
    ALL_FILES_PROCESSED = True

    for csv_file in csv_files:
        file_path = f"{CSV_FOLDER}/{csv_file}"
        if not is_csv_already_processed(file_path):
            ALL_FILES_PROCESSED = False
            videos_dict = get_video_id_list(file_path)
            create_video_into_database(videos_dict)

            for i, video_id in videos_dict.items():
                try:
                    processing_response = process_video(video_id)
                    update_video_metadata(file_path,i,processing_response)
                except Exception as e:
                    print(f"Error while processing video {video_id}")

    if ALL_FILES_PROCESSED:
        print("sair")


    i += 1


