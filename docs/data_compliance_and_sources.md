# Data Compliance And Source Policy

실전 퀀트 시스템에서 데이터 권리는 성능만큼 중요합니다.

## 원칙

- 공식 API, 라이선스 데이터, RSS, 공개 다운로드만 사용합니다.
- 로그인 우회, rate limit 우회, 약관 위반 스크래핑을 하지 않습니다.
- 원문 전체를 재배포하지 않고, 필요한 snippet/hash/URL/feature만 저장합니다.
- 모든 record에 `collected_at`, `published_at`, `source`, `url`, `raw_id`, `raw_hash`를 둡니다.
- 모델 학습 데이터에는 민감한 개인정보와 비공개 정보를 넣지 않습니다.

## SNS/X

X 데이터는 공식 API를 전제로 합니다.

- Recent Search: 최근 게시물 기반 모니터링
- Full Archive: 과거 backtest용, 유료/상위 접근 권한 필요
- 저장: post id, timestamp, author id, metrics, text feature, URL

브라우저 자동화로 우회 수집하는 구조는 넣지 않았습니다. 그 방식은 연구 재현성과 법적 안정성이 모두 약합니다.

## News/Geopolitics

권장 소스:

- GDELT DOC/Cloud
- 공식 기관 RSS
- 유료 뉴스 vendor
- 거래소/규제기관/중앙은행 release

## Financial Statements

권장 소스:

- SEC companyfacts/submissions
- OpenDART
- 거래소 공시
- vendor fundamentals

재무제표는 발표일과 period end가 다릅니다. 백테스트 feature에는 발표일 기준 lag를 둡니다.
