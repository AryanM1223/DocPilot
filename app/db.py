import os

import psycopg
from pgvector.psycopg import register_vector


def connect():
    conn = psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10)
    register_vector(conn)
    return conn