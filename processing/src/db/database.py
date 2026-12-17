import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

import os
from dotenv import load_dotenv

from src.exception.database import DatabaseError
load_dotenv()

def get_env(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise ValueError(f"The value for the key {key} was not found")

    return value

def get_connection_url():
    user = get_env("POSTGRESS_USER")
    password = get_env("POSTGRESS_PASSWORD")
    host = get_env("POSTGRESS_HOST")
    port = get_env("POSTGRESS_PORT")
    database = get_env("POSTGRESS_DATABASE")

    DATABASE_URL = f"postgresql://{user}:{password}@{host}:{port}/{database}"
    return DATABASE_URL


class Database:

    def __init__(self):
        try:
            self.pool = ConnectionPool(
                conninfo=get_connection_url(),
                min_size=2,
                max_size=10,
                kwargs={"row_factory": dict_row}
            )
        except Exception as e:
            raise ValueError("There was en error when trying to connect to database") from e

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

    def close(self):
        self.pool.close()

db = Database()

print(db.execute("SELECT * FROM tracking"))
