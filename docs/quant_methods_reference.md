# Quant Methods Reference

이 문서는 공개적으로 알려진 퀀트 사고방식을 코드에서 쓸 수 있는 공식으로 낮춘 것입니다. 특정 회사의 비공개 전략을 복제하는 문서가 아닙니다.

## Ed Thorp Style: Edge, Odds, Kelly

핵심 질문:

- 내 edge가 무엇인가?
- variance가 얼마인가?
- 손실이 누적될 때 살아남을 수 있는가?

공식:

```text
Kelly fraction = expected_excess_return / variance
```

실전에서는 full Kelly가 너무 공격적이므로 capped fractional Kelly를 씁니다.

코드: `quant_trader.quant_formulas.kelly_fraction`

## AQR/Fama-French Style: Factor Premia

핵심 질문:

- value, momentum, quality, carry, defensive 같은 premium이 아직 유효한가?
- factor crowding과 drawdown은 어느 정도인가?

공식:

```text
cross-sectional score = z(value) + z(momentum) + z(quality) - z(risk)
```

주의:

- 회계 데이터는 발표일 기준 lag를 둬야 합니다.
- universe survivorship bias를 피해야 합니다.

## Moskowitz/Ooi/Pedersen Style: Time-Series Momentum

핵심 질문:

- 자산 자체의 과거 초과수익률이 양수인가?
- 같은 방향으로 추세 exposure를 잡되 volatility를 맞췄는가?

공식:

```text
signal_i = sign(return_i over lookback)
weight_i = signal_i * target_vol / realized_vol_i
```

코드: `time_series_momentum`, `volatility_target_weight`

## Bridgewater Style: Macro State And Risk Balance

핵심 질문:

- growth up/down, inflation up/down 중 어느 regime인가?
- 포트폴리오 risk가 equity beta 하나에 몰려 있지 않은가?

공식:

```text
inverse_vol_weight_i = (1 / vol_i) / sum_j(1 / vol_j)
```

코드: `inverse_volatility_weights`

## Statistical Arbitrage: Spread Z-Score

핵심 질문:

- 두 자산의 spread가 평균회귀한다고 믿을 이유가 있는가?
- transaction cost와 borrow cost를 이긴 뒤에도 남는가?

공식:

```text
z = (spread_t - rolling_mean(spread)) / rolling_std(spread)
```

코드: `zscore_spread`

## Market Making: Inventory And Impact

핵심 질문:

- 주문 크기가 평균 거래대금 대비 얼마나 큰가?
- 내가 가격을 얼마나 밀어버리는가?

간단한 square-root impact:

```text
impact ~= coefficient * daily_vol * sqrt(order_notional / ADV)
```

코드: `market_impact_square_root`

## Renaissance/Two Sigma Style: Broad Data, Small Edges, Brutal Hygiene

공개적으로 알려진 핵심은 특정 신호가 아니라 운영 방식입니다.

- 많은 weak signal
- 고품질 데이터 정제
- point-in-time feature
- 비용과 capacity 반영
- 다중검정 관리
- 연구 로그와 재현성

이 폴더에서는 `multiple_testing_log.csv`, `text_signals.csv`, `market_features.csv`, `finetune_sft_sample.jsonl`이 그 출발점입니다.
