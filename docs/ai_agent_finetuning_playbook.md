# AI Agent Fine-Tuning Playbook

목표는 가격을 맞히는 모델을 만드는 것이 아니라, 금융 문법을 아는 보조 연구원을 만드는 것입니다.

좋은 역할:

- 공시, 뉴스, SNS, 매크로 release에서 구조화된 evidence 추출
- "무슨 사건이 어떤 시장 채널로 전파될 수 있는가" 정리
- valuation input 변화와 risk flag 제안
- 실험 로그와 실패한 백테스트 기록

나쁜 역할:

- 출처 없이 매수/매도 결론 내기
- random split으로 학습한 return predictor
- 뉴스가 공개되기 전 가격 데이터를 label로 섞는 학습
- 리스크 체크 없이 주문 생성

## Hardware Plan

| 장비 | 역할 | 권장 작업 |
|---|---|---|
| Local 5080 | 빠른 실험 | 데이터셋 검증, 3B-8B QLoRA, extraction classifier, 작은 reranker |
| Remote 4090 | 주력 단일 GPU | 7B-14B QLoRA, 긴 context SFT, batch inference/eval |
| Remote 3x H100 | 큰 실험 | 32B-70B adapter, distributed inference, 대규모 labeling/evaluation |

처음부터 H100을 태우면 비용이 연구 품질을 가립니다. 작은 모델에서 dataset schema와 evaluation을 먼저 고정한 뒤 큰 모델로 올리는 편이 낫습니다.

## Training Stages

1. SFT for extraction

공시/뉴스/SNS에서 아래 JSON을 뽑게 합니다.

```json
{
  "claim": "One sentence claim",
  "evidence": [{"timestamp": "...", "source_url": "...", "snippet": "..."}],
  "confidence": 0.0,
  "market_channels": ["rates", "credit", "fx", "energy", "equity"],
  "risk_flags": ["lookahead_risk", "small_sample"]
}
```

2. SFT for scenario reasoning

"이 사건이 금리, 원유, 달러, 크레딧, 주식 risk premium에 어떤 방향으로 전파될 수 있는가"를 구조화합니다.

3. Preference tuning

좋은 analyst note와 나쁜 analyst note를 쌍으로 모은 뒤, source-grounded output을 선호하게 만듭니다.

4. Tool-use evaluation

모델이 FRED, SEC, OpenDART, price data, text signal을 언제 호출해야 하는지 평가합니다.

## Dataset Rules

- `collected_at`은 모델이 실제로 알 수 있었던 시간입니다.
- `published_at`은 원문 공개 시간입니다.
- price label은 반드시 `collected_at` 이후 구간만 씁니다.
- 같은 사건을 train/test에 동시에 넣지 않습니다.
- news/social 중복 URL은 canonical URL과 hash로 제거합니다.
- 사람의 해석 label에는 `analyst_id`, `label_time`, `confidence`를 남깁니다.

## LoRA/QLoRA Baseline

초기값:

- method: QLoRA
- rank: 16
- alpha: 32
- dropout: 0.05
- learning rate: 2e-4
- epochs: 1-3
- target modules: attention + MLP linear layers

과적합 징후:

- evaluation JSON schema failure 증가
- source 없이 단정하는 문장 증가
- 특정 종목/정치 이벤트에 대한 과도한 확신
- time-split holdout 성능 하락

## Evaluation

최소 지표:

- JSON schema validity
- evidence precision
- timestamp correctness
- source URL coverage
- market channel F1
- risk flag recall
- time-split holdout quality

수익률 예측 평가는 가장 나중입니다. 먼저 "틀린 근거를 자신 있게 말하지 않는가"를 봐야 합니다.
