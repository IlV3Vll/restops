# Restops (Restaurant Operations) DB

식당 운영에 필요한 **주문, 발주, 재고 데이터를 통합 관리**하는 데이터베이스 및 웹 애플리케이션입니다.  
Flask 기반의 SSR(Server-Side Rendering) 웹 인터페이스와 자연어 데이터 조회를 지원하는 AI 챗봇 위젯을 제공합니다.

## 주요 기능

- **운영 현황 대시보드:** 주문 내역, 발주 상태, 실시간 재고 현황을 탭별로 조회
- **자연어 기반 데이터 질의(챗봇):** 우측 하단 챗봇 위젯을 통해 SQL 지식 없이도 운영 데이터 검색

## 시스템 구조

RestOps는 화면 조회와 AI 챗봇 두 가지 경로로 서버와 통신합니다.

- **화면 조회:** 사용자 요청 → Routes → Repositories → PostgreSQL → HTML 렌더링 → 응답
- **AI 챗봇 기반 자연어 데이터 조회:** 챗 위젯 → /chat/ask → ChatService → Groq LLM → ToolRegistry → Repositories → PostgreSQL → 응답

두 경로는 동일한 Repositories를 공유하므로 데이터 조회 및 집계 기준의 일관성을 유지합니다.

## 시스템 요구사항

- Docker & Docker Compose
- Python 3.10 이상

## 설치 및 실행
### 0) 저장소 클론 후 progressed 브랜치로 전환
```bash
git switch progressed
```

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

### 4) Flask 서버 실행

```bash
python server/app.py
```

서버 실행 후 브라우저에서 `http://localhost:5000`으로 접속합니다.

## 사용 방법

1. **탭별 현황 조회:** 상단(또는 좌측)의 각 탭에서 주문, 발주, 재고 테이블 데이터를 확인합니다.
2. **챗봇 데이터 질의:** 화면 우측 하단의 챗봇 위젯을 열고 궁금한 운영 현황을 질문합니다.
   - *질문 예시:* `"현재 안전 재고 미만인 식자재 목록 알려줘"`
   - *질문 예시:* `"이번 주 가장 많이 팔린 메뉴 TOP 5는 뭐야?"`
  
## AI 활용 및 개발 기여
1. **레포지토리 분리 패턴 구현**
   - 기존 파일에 포함되어 있던 SQL 쿼리 및 데이터 처리 로직을 Repository로 분리하여 데이터 접근 로직의 재사용성과 유지보수성 향상
   - 기존 구조(ex- orders.py, orders.html)에서 Repository 계층을 추가한 구조(ex- orders.py, orders.html, order_repository.py)로 개선 
2. **데이터셋 생성 스크립트 구현** 
   - 정의된 테이블 스키마에 맞춰 초기 데이터를 생성하고 데이터베이스에 삽입하는 함수 구현
   - 랜덤 데이터 생성으로 인한 비현실적인 데이터 생성(예: 음료 단일 주문 4만 원, 마이너스 매출, 콜라 재고 10,000개) 및 테이블 스키마 변경으로 인해 기존 생성 로직을 대폭 수정하고, 일부 함수 구조만 재활용
3. **서버 안정성 및 보안 테스트 구현**
   - 잘못된 입력값, 비정상적인 API 요청, SQL Injection 등 예외 및 보안 취약 상황에 대한 방어 로직 검증
   - 챗봇의 반복 도구 호출 제한, 응답 형식 오류 처리, 토큰 및 API 호출 횟수 제한 검증
   - 15개 챗봇 도구의 정상·오류 입력 및 읽기 전용 Repository 동작 검증
   - 메뉴·재고 수정, 삭제 등 주요 화면 흐름과 데이터 처리 예외 상황 검증
   - 결과: 총 194개 테스트 항목 중 194개 통과 (100%)

