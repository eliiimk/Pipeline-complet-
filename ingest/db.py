import os
from contextlib import contextmanager
import oracledb


@contextmanager
def get_connection():
    dsn = os.getenv("ORACLE_DSN") or os.getenv("DB_DSN", "localhost:1521/FREEPDB1")
    user = os.getenv("STAGING_USER") or os.getenv("DB_USER", "staging")
    password = os.getenv("STAGING_PASSWORD") or os.getenv("DB_PASSWORD", "")
    conn = oracledb.connect(user=user, password=password, dsn=dsn)
    try:
        yield conn
    finally:
        conn.close()