import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)

# 앱 전체의 시간 기준. '오늘' 계산(챗봇)과 DB 세션 타임존이 같은 값을 쓰도록 한 곳에서 정한다.
# orders.ordered_at 등은 TIMESTAMP(타임존 없음)라서, 세션 타임존이 다르면
# CURRENT_TIMESTAMP 로 저장된 시각과 '오늘' 경계가 어긋난다.
APP_TIMEZONE = os.getenv("APP_TIMEZONE") or "Asia/Seoul"

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "connect_timeout": 3,
    "options": f"-c timezone={APP_TIMEZONE}",
}

def get_db_connection():
    return psycopg.connect(**DB_CONFIG, row_factory=dict_row)