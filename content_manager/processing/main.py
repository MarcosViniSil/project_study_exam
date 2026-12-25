from pieces.audio_download.audio_download import AudioDownload
from pieces.audio_transcription.audio_transcription import AudioTranscription
from pieces.ai_summary.ai_summary import AiSummary
from pieces.ai_questions.ai_questions import AiQuestions
from input.video_manager import is_csv_already_processed, read_files,get_video_dict, update_video_metadata
from input.video_database import create_video_into_database
from pieces.audio_download.audio_response import AudioResponse
from pieces.audio_transcription.audio_transcription_response import AudioTranscriptionResponse
from pieces.ai_summary.ai_summary_response import AiSummaryResponse
from pieces.ai_questions.ai_questions_response import AiQuestionsResponse
from shared.utils.logger import DailyLogger
from shared.ai.entities.processing_response import ProcessingResponse
from shared.ai.orchestrator.orchestrator import AiOrchestrator
from shared.db.database import Database
from shared.execution.executionRegistration import ExecutionRegistration
from shared.storage.bucket import LocalStackS3
import os
from shared.utils.logger import logger

CSV_FOLDER = "./study_contents"
os.makedirs(CSV_FOLDER, exist_ok=True)

MAX_ERRORS_PER_VIDEO = 5

db = Database()
storage = LocalStackS3()
execution = ExecutionRegistration(db)
orchestrator = AiOrchestrator()

audio_download = AudioDownload(db=db,storage=storage,executionRegistration=execution)

audio_transcription = AudioTranscription(db=db, storage=storage,executionRegistration=execution)

ai_summary = AiSummary(db=db, storage=storage,executionRegistration=execution, orchestrator=orchestrator)

ai_questions = AiQuestions(db=db, storage=storage,executionRegistration=execution, orchestrator=orchestrator)


def is_csv_error_limit_reached(video_errors_dict:dict,videos_dict:dict):
    error_limit_reached = True
    for _, video_id in videos_dict.items():
        if video_errors_dict.get(video_id,0) < MAX_ERRORS_PER_VIDEO:
            error_limit_reached = False

    return error_limit_reached

def process_video(video_id: str) -> ProcessingResponse:
    audio_download_response: AudioResponse = audio_download.download_audio_from_video_id(video_id, None)

    transcription_response: AudioTranscriptionResponse = audio_transcription.           transcription_audio(
        audio_download_response.audio_path,
        audio_download_response.video_id,
        audio_download_response.tracking_id,
    )
    ai_summary_response:AiSummaryResponse = ai_summary.summarize_video(tracking_id=transcription_response.tracking_id,transcription_path=transcription_response.transcription_url,video_id=transcription_response.video_id)

    ai_questions_response:AiQuestionsResponse = ai_questions.generate_video_questions(tracking_id=transcription_response.tracking_id,transcription_path=transcription_response.transcription_url,video_id=transcription_response.video_id)

    return ProcessingResponse(video_id=video_id,audio_path=audio_download_response.audio_path,transcription_path=transcription_response.transcription_url,summary_path=ai_summary_response.summary_path,questions_path=ai_questions_response.questions_path)


video_errors_dict = {}
error_count_per_csv = {}

while(True):
    csv_files = read_files(CSV_FOLDER)
    all_files_processed = True

    if not csv_files:
        logger.info("No CSV files found to process.")
        db.close()
        break
    
    if len(error_count_per_csv) == len(csv_files):
        logger.info(f"All the csv files reached the limit of error, which is {MAX_ERRORS_PER_VIDEO}. So, the execution stopped")
        db.close()
        break

    for csv_file in csv_files:
        file_path = f"{CSV_FOLDER}/{csv_file}"
        if not is_csv_already_processed(file_path):
            all_files_processed = False
            videos_dict = get_video_dict(file_path)
            create_video_into_database(videos_dict)

            if is_csv_error_limit_reached(video_errors_dict,videos_dict):
                error_count_per_csv[csv_file] = 1
                continue

            for i, video_id in videos_dict.items():
                try:
                    if video_errors_dict.get(video_id,0) >= MAX_ERRORS_PER_VIDEO:
                        continue
                    processing_response = process_video(video_id)
                    update_video_metadata(file_path,i,processing_response)
                except Exception as e:
                    video_errors_dict[video_id] = video_errors_dict.get(video_id,0) + 1
                    logger.error(f"The following error occurred in the main loop when trying to process the video id: {video_id}. Error: {str(e)}")

    if all_files_processed:
        logger.info(f"All the csv files were processed")
        db.close()
        break