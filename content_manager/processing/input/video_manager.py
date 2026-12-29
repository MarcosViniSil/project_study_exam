import pandas as pd
from os import walk
import os
from input.video_database import is_video_already_processed
from shared.ai.entities.processing_response import ProcessingResponse


METADATA_COLS = {
    "link_audio": "string",
    "link_transcrição": "string",
    "link_resumo": "string",
    "link_questões": "string",
}

def _get_csv_dataframe(csv_path: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_path, dtype=METADATA_COLS)
    except Exception as e:
        raise e  

    return df

def read_files(folder_name: str) -> list[str]:
    if not os.path.isdir(folder_name):
        raise ValueError(f"The folder {folder_name} does not exists")
    files_name:list[str] = []
    for (dirpath, dirnames, filenames) in walk(folder_name):
        files_name.extend(sorted(filenames))
        break
    return files_name

def update_video_metadata(csv_path: str,line_number: int, metadata:ProcessingResponse) -> None:
    df = _get_csv_dataframe(csv_path)

    cols = ['link_audio', 'link_transcrição', 'link_resumo', 'link_questões']
    df[cols] = df[cols].astype('object')

    df.loc[line_number, 'link_audio'] = metadata.audio_path
    df.loc[line_number, 'link_transcrição'] = metadata.transcription_path
    df.loc[line_number, 'link_resumo'] = metadata.summary_path
    df.loc[line_number, 'link_questões'] = metadata.questions_path
    df.to_csv(csv_path, index=False)

    return csv_path

def get_video_dict(csv_path: str) -> dict:
    df = _get_csv_dataframe(csv_path)
    if 'video_id' not in df.columns:
        raise ValueError(f"CSV {csv_path} does not contain the column 'video_id'")
    video_id_list = {}
    for i, d in df.iterrows():
        vid = d['video_id']
        if pd.isna(vid) or str(vid).strip() == "":
            continue 
        video_id_list[i] = str(vid).strip()
    return video_id_list

def is_csv_already_processed(csv_path: str) -> bool:
    df = _get_csv_dataframe(csv_path)
    for i,d in df.iterrows():
        video_id = d['video_id']
        if not is_video_already_processed(video_id):
            return False

    return True
