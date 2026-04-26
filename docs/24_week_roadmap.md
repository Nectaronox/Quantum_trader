# 24 Week Quant Research Roadmap

## 1-4주: 시장 문법 + 매크로 상태벡터

산출물:

- `asset_contract_sheet.md`
- `data/processed/macro_state.csv`

핵심 감각:

매크로는 가격 수준을 직접 맞히는 도구가 아니라 할인율, 기대경로, 리스크 프리미엄의 경계조건을 바꾸는 힘입니다.

## 5-8주: 재무제표 + 기업가치평가

산출물:

- `data/processed/company_fundamentals.csv`
- `data/processed/company_cash_vs_earnings.csv`
- `data/processed/valuation_sensitivity.csv`

핵심 감각:

회계상 이익과 실제 현금창출은 다릅니다. 좋은 factor는 결국 회계 언어 위에 서 있습니다.

## 9-12주: 금리/채권/선물/옵션

산출물:

- 옵션 Greeks 계산기
- bond duration/convexity 계산기
- futures notional/margin simulator

핵심 감각:

채권 duration/convexity와 옵션 Greeks를 모두 민감도 언어로 읽습니다.

## 13-16주: 팩터와 통계적 차익거래

첫 전략 순서:

1. 단순 크로스섹셔널 모멘텀
2. 단순 가치/퀄리티 팩터
3. ETF 또는 유사 종목 간 pairs/cointegration
4. time-series momentum

핵심 감각:

팩터는 수익률 패턴이 아니라 경제적 청구권, 제약, 행동, 리스크 프리미엄을 압축한 언어입니다.

## 17-20주: 머신러닝, 백테스팅, 리스크 관리

필수 습관:

- random split 금지
- feature lagging 명시
- train/validation/test 구간 고정
- 시도한 전략과 hyperparameter 수 기록
- 거래비용/슬리피지/회전율/용량 보고
- Sharpe, drawdown, skew, kurtosis, turnover 동시 확인

핵심 감각:

첫 번째 적은 시장이 아니라 내가 만든 false positive입니다.

## 21-24주: 연구 인프라 + paper trading

산출물:

- raw/adjusted/features/signals/orders 분리 저장
- pre-trade risk check
- paper-trading log
- 일일 PnL/exposure 리포트

핵심 감각:

첫 6개월의 목표는 수익률이 아니라 재현 가능한 연구 파이프라인 1개입니다.
