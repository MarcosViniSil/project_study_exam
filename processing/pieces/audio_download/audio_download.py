from processing.shared.db.database import Database
from processing.shared.storage.bucket import LocalStackS3

class AudioDownload:
    def __init__(self, db: Database, storage: LocalStackS3):
        self.db = db
        self.storage = storage