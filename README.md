# Quant Trader Starter

이 폴더는 퀀트 트레이더를 바로 "수익 봇"으로 만들기보다, 6개월 동안 확장할 수 있는 재현 가능한 리서치 엔진으로 시작합니다.

첫 목표는 다음 5개입니다.

1. 매크로 상태 대시보드
2. 공시/재무제표 파서
3. DCF + 멀티플 가치평가
4. 옵션 민감도 계산기
5. 백테스트 위생 실험
6. 뉴스/SNS/정치/전쟁 이벤트 feature store
7. AI research copilot fine-tuning dataset
8. multi-asset quant formula lab

현재 버전은 외부 패키지 없이도 `py` 명령으로 실행됩니다. `pandas`, `pyarrow`, `matplotlib` 등을 설치하면 parquet 저장, 차트, 노트북 분석으로 확장할 수 있습니다.

## 빠른 실행

Windows PowerShell 기준:

```powershell
cd C:\Quant_Trader
py -m unittest discover -s tests
py scripts\01_macro_state.py --source sample
py scripts\02_filings_parser.py --sample
py scripts\03_valuation.py
py scripts\04_option_pricer.py
py scripts\05_backtest_hygiene.py
py scripts\06_bond_sensitivity.py
py scripts\07_paper_trading_dry_run.py
py scripts\08_altdata_ingest.py --source sample
py scripts\09_market_data.py --source sample --start 2024-01-01
py scripts\10_quant_strategy_lab.py
py scripts\11_make_finetune_dataset.py
py scripts\12_integrated_research_packet.py
```

생성 파일은 기본적으로 `data\processed` 아래에 저장됩니다.

## 실제 데이터 연결

환경변수는 `.env.example`을 참고하세요. `.env` 파일을 만들면 스크립트가 자동으로 읽습니다.

- FRED: `py scripts\01_macro_state.py --source fred`
- SEC: `py scripts\02_filings_parser.py --fetch-sec --cik 0000789019`
- OpenDART: `py scripts\02_filings_parser.py --fetch-opendart --stock-code 005930 --bsns-year 2025 --reprt-code annual`
- Alpaca paper order JSONL: `py scripts\07_paper_trading_dry_run.py`
- Alpaca paper submit: `py scripts\07_paper_trading_dry_run.py --submit-alpaca`
- News/SNS sample: `py scripts\08_altdata_ingest.py --source sample`
- GDELT news: `py scripts\08_altdata_ingest.py --source gdelt`
- X recent search: `py scripts\08_altdata_ingest.py --source x`
- Multi-asset sample prices: `py scripts\09_market_data.py --source sample --start 2024-01-01`
- Multi-asset Yahoo prices: `py scripts\09_market_data.py --source yahoo --start 2024-01-01`
- Multi-asset Stooq prices: `py scripts\09_market_data.py --source stooq --start 2024-01-01`
- Integrated research packet: `py scripts\12_integrated_research_packet.py`

SEC 호출에는 `SEC_USER_AGENT`가 필요합니다. 예:

```powershell
$env:SEC_USER_AGENT="your-name your-email@example.com"
py scripts\02_filings_parser.py --fetch-sec --cik 0000789019
```

OpenDART, X, Alpaca는 각각 `OPENDART_API_KEY`, `X_BEARER_TOKEN`, `ALPACA_API_KEY`, `ALPACA_SECRET_KEY`가 필요합니다.

## 폴더 구조

```text
C:\Quant_Trader
  asset_contract_sheet.md
  config\
    macro_series.json
  data\
    sample\
    raw\
    processed\
  docs\
    24_week_roadmap.md
    research_memo_template.md
  notebooks\
    README.md
  scripts\
    01_macro_state.py
    02_filings_parser.py
    03_valuation.py
    04_option_pricer.py
    05_backtest_hygiene.py
    06_bond_sensitivity.py
    07_paper_trading_dry_run.py
    08_altdata_ingest.py
    09_market_data.py
    10_quant_strategy_lab.py
    11_make_finetune_dataset.py
    12_integrated_research_packet.py
  src\quant_trader\
  tests\
  training\
    README.md
    trl_sft_lora.py
```

## 설계 원칙

- 모든 feature는 그 시점에 알 수 있었던 정보만 사용합니다.
- 매크로/재무/옵션/백테스트를 같은 "민감도와 오차 통제" 언어로 연결합니다.
- 샤프비율만 보지 않고 drawdown, turnover, 시도 횟수, OOS 성능을 같이 기록합니다.
- LLM은 alpha oracle이 아니라 parser, orchestrator, copilot으로 씁니다.
- SNS와 뉴스는 공식 API/RSS/라이선스 데이터만 사용합니다.
- AI agent는 주문을 직접 결정하지 않고 evidence, scenario, risk flag를 출력합니다.

## 다음에 붙이면 좋은 것

1. `py -m venv .venv` 후 `pip install -r requirements.txt`로 pandas/pyarrow 기반 parquet 저장 켜기
2. FRED 실데이터로 `macro_state.csv`를 매일 업데이트하는 자동화
3. OpenDART 키를 넣고 한국 기업 XBRL 파서 확장
4. Alpaca paper trading 계정 연결 전 pre-trade risk check 추가
5. `data\processed\finetune_sft_sample.jsonl`을 실제 analyst label로 확장
6. time-split evaluation set으로 AI agent의 source-grounding을 평가
7. `requirements-finetune.txt`를 별도 GPU 환경에 설치하고 `training\trl_sft_lora.py`로 LoRA/QLoRA 실험
