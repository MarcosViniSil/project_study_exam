from shared.db.database import Database


def create_video_into_database(videos: dict) -> None:
    db = Database()
    for video_id in videos.values():
        db.execute("INSERT INTO video_study(video_id) VALUES (%s) ON CONFLICT DO NOTHING;", (video_id,))
    db.close()