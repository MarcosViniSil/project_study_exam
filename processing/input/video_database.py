from shared.db.database import Database


def create_video_into_database(videos: dict) -> None:
    db = Database()
    for video_id in videos.values():
        if video_id is not None:
            db.execute("INSERT INTO video_study(video_id) VALUES (%s) ON CONFLICT DO NOTHING;", (video_id,))
    db.close()

def is_video_already_processed(video_id: str) -> bool:
    db = Database()
    try:
        result = db.fetch_one(
            "SELECT COUNT(*) AS video_count FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL AND transcription_path IS NOT NULL AND summary_path IS NOT NULL AND questions_path IS NOT NULL",
            (str(video_id),),
        )
        print("result ",result)
        already = result['video_count'] > 0
        return already  
    finally:
        db.close()
    