# Asset Contract Sheet

한 줄 요약: 주식은 residual claim, 채권은 debt claim, ETF는 wrapper, 선물은 margin-based leveraged contract, 옵션은 nonlinear payoff입니다.

| 상품 | 무엇을 사는가 | 현금흐름 | 레버리지 | 주요 리스크 | 만기 여부 | 가격 민감도 |
|---|---|---|---|---|---|---|
| 주식 | 회사 자산과 이익에 대한 잔여청구권 | 배당, 자사주 매입, 장기적으로 FCF 성장의 잔여분 | 현물 자체는 1배, 마진/파생으로 확대 가능 | 실적, 할인율, 희석, 지배구조, 밸류에이션 multiple 압축 | 없음 | 성장률, 마진, 할인율, equity risk premium, terminal value |
| 채권 | 약정 이자와 원금에 대한 부채청구권 | 쿠폰, 원금 상환 | 현물은 보통 1배, 레포/선물로 확대 가능 | 금리, 신용, 유동성, 재투자, 콜/조기상환 | 있음 | duration, convexity, credit spread DV01 |
| ETF | 기초자산 바스켓을 담는 wrapper | 기초자산 배당/이자/롤 수익에서 비용 차감 | 일반 ETF는 1배, leveraged/inverse ETF는 일일 목표수익률 기반 | 추적오차, 비용, 유동성, 세금, path dependence | 보통 없음 | 기초자산 beta, tracking difference, 일일 재조정 효과 |
| 선물 | 표준화된 미래 인수도/현금결제 계약 | 일일 mark-to-market 손익 | 증거금 기반 명목 노출로 구조적 레버리지 | basis, roll yield, margin call, gap, 유동성 | 있음 | notional, tick value, basis, carry, term structure |
| 옵션 | 특정 가격에 사거나 팔 권리 | 프리미엄 지급/수취, 만기 payoff | 프리미엄 대비 convex payoff로 내재 레버리지 | 변동성, 시간가치, gamma, vega, jump, assignment | 있음 | Delta, Gamma, Theta, Vega, Rho |

## 민감도 언어

- 채권 duration은 금리 변화에 대한 1차 민감도입니다.
- 채권 convexity는 금리 변화에 대한 2차 민감도입니다.
- 옵션 Greeks는 가격 함수 `V(S, sigma, t, r)`의 Jacobian/Hessian입니다.
- 포트폴리오 리스크는 민감도 벡터와 공분산 구조가 만나는 곳에서 생깁니다.
