FROM python:3.11-slim

WORKDIR /app

# 라이브러리 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 소스 코드 및 리소스 복사
COPY res/ ./res/
COPY scripts/ ./scripts/

# 컨테이너 실행 시 기본으로 스키마 초기화 스크립트 실행
CMD ["python", "scripts/0_init_db.py"]