from pieces.audio_download.audio_download import AudioDownload
from pieces.audio_transcription.audio_transcription import AudioTranscription
from pieces.ai_summary.ai_summary import AiSummary
from pieces.ai_questions.ai_questions import AiQuestions
from input.video_input import read_files,get_video_id_list
from input.video_database import create_video_into_database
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

i = 0

csv_files = read_files(CSV_FOLDER)


for csv_file in csv_files:
    file_path = f"{CSV_FOLDER}/{csv_file}"
    videos_dict = get_video_id_list(file_path)
    print("videos_dict ",videos_dict)
    create_video_into_database(videos_dict)

#while(i < 10):
#    csv_files = read_files(CSV_FOLDER)
#    for csv_file in csv_files:
#        file_path = f"{CSV_FOLDER}/{csv_file}"
#        print(get_video_id_list(file_path))
#
#
#    i += 10

