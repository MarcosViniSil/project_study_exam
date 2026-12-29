from shared.db.database import Database
import math, pandas as pd

def create_video_into_database(videos: dict) -> None:
    db = Database()
    for video_id in videos.values():
        if video_id is None:
            continue
        if isinstance(video_id, float) and math.isnan(video_id):
            continue
        if pd.isna(video_id):
            continue
        vid = str(video_id).strip()
        if not vid or vid.lower() == 'nan':
            continue
        db.execute("INSERT INTO video_study(video_id) VALUES (%s) ON CONFLICT DO NOTHING;", (vid,))
    db.close()

def is_video_already_processed(video_id: str) -> bool:
    db = Database()
    try:
        result = db.fetch_one(
            "SELECT COUNT(*) AS video_count FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL AND transcription_path IS NOT NULL AND summary_path IS NOT NULL AND questions_path IS NOT NULL",
            (str(video_id),),
        )
        already = result['video_count'] > 0
        return already  
    finally:
        db.close()
    