import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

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

    return  f"postgresql://{user}:{password}@{host}:{port}/{database}"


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
                kwargs={"row_factory": dict_row}
            )
            
            self.pool.open(wait=True, timeout=5.0)
        
        except PoolTimeout as e:
            self.pool.close()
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

