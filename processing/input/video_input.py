import pandas as pd
from os import walk
import os

def read_files(folder_name: str) -> list[str]:
    if not os.path.isdir(folder_name):
        raise ValueError(f"The folder {folder_name} does not exists")
    files_name:list[str] = []
    for (dirpath, dirnames, filenames) in walk(folder_name):
        files_name.extend(filenames)
        break
    return files_name

def get_video_id_list(csv_path: str) -> dict:
    video_id_list = {}
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(str(e))
        raise e
    for i,d in df.iterrows():
        video_id_list[i] = d['video_id']

    return video_id_list


