# Restops (Restaurant Operations) DB

식당 운영에 필요한 **주문, 발주, 재고 데이터를 통합 관리**하는 데이터베이스 및 웹 애플리케이션입니다.  
FastAPI 기반의 SSR(Server-Side Rendering) 웹 인터페이스와 자연어 데이터 조회를 지원하는 AI 챗봇 위젯을 제공합니다.

## 주요 기능

- **운영 현황 대시보드:** 주문 내역, 발주 상태, 실시간 재고 현황을 탭별로 조회
- **자연어 기반 데이터 질의(챗봇):** 우측 하단 챗봇 위젯을 통해 SQL 지식 없이도 운영 데이터 검색

## 시스템 요구사항

- Docker & Docker Compose
- Python 3.10 이상

## 설치 및 실행

### 1) 가상환경 생성 및 의존성 패키지 설치

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2) 환경 변수 설정 및 DB 컨테이너 실행

`.env.example`을 복사한 뒤 DB 접속 정보 및 챗봇 API 키 등 필수 환경 변수를 입력합니다.

```bash
cp .env.example .env
docker compose up -d --build
```

### 3) 샘플 데이터셋 적재

식당 운영 테이블을 생성하고 샘플 데이터(치킨 매장 운영 데이터)를 DB에 적재합니다.

```bash
python scripts/4_chicken_seed_dataset.py
```

### 4) FastAPI 서버 실행

```bash
python server/app.py
```

서버 실행 후 브라우저에서 `http://localhost:8000`으로 접속합니다.

## 사용 방법

1. **탭별 현황 조회:** 상단(또는 좌측)의 각 탭에서 주문, 발주, 재고 테이블 데이터를 확인합니다.
2. **챗봇 데이터 질의:** 화면 우측 하단의 챗봇 위젯을 열고 궁금한 운영 현황을 질문합니다.
   - *질문 예시:* `"현재 안전 재고 미만인 식자재 목록 알려줘"`
   - *질문 예시:* `"이번 주 가장 많이 팔린 메뉴 TOP 5는 뭐야?"`