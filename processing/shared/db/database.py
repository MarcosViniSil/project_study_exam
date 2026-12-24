import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout
from shared.config.database_connection import get_connection_url
from shared.exception.database import DatabaseError


class Database:

    def __init__(self):
        try:
            url_database = get_connection_url()
        except Exception as e:
            raise e
        try:
            self.pool = ConnectionPool(
                conninfo=url_database,
                min_size=2,
                max_size=10,
                kwargs={"row_factory": dict_row},
            )

            self.pool.open(wait=True, timeout=5.0)

        except PoolTimeout as e:
            self.pool.close()
            raise ValueError(
                "There was en error when trying to connect to database"
            ) from e

    def execute(self, query: str, params=None):
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, params or ())
                    return cursor.rowcount

        except psycopg.Error as e:
            raise DatabaseError(str(e)) from e

    def fetch_one(self, query: str, params=None):
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, params or ())
                    return cursor.fetchone()

        except psycopg.Error as e:
            raise DatabaseError(str(e)) from e

    def fetch_all(self, query: str, params=None):
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, params or ())
                    return cursor.fetchall()

        except psycopg.Error as e:
            raise DatabaseError(str(e)) from e

    def insert(self, query: str, params=None, returning: str | None = "id"):
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cursor:
                    query_stripped = query.strip().rstrip(";")
                    if returning and "returning" not in query_stripped.lower():
                        query_stripped += f" RETURNING {returning}"

                    cursor.execute(query_stripped, params or ())

                    if returning is None:
                        return cursor.rowcount

                    row = cursor.fetchone()
                    if row is None:
                        raise DatabaseError("INSERT did not return any value")
                    return (
                        row["id"]
                        if isinstance(row, dict) and "id" in row
                        else (row[0] if not isinstance(row, dict) else row[returning])
                    )

        except psycopg.Error as e:
            raise DatabaseError(str(e)) from e

    def close(self):
        self.pool.close()


db = Database()

print(
    db.fetch_one(
        "SELECT audio_path FROM video_study WHERE video_id = %s AND audio_path IS NOT NULL",
        ("1",),
    )
)
