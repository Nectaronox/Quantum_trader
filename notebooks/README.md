# Notebooks

이 스타터는 외부 패키지가 없는 환경에서도 바로 실행되도록 `scripts/`를 먼저 제공합니다.

노트북으로 확장할 때는 아래 대응관계를 쓰면 됩니다.

| Notebook | Script |
|---|---|
| `01_macro_state.ipynb` | `scripts/01_macro_state.py` |
| `02_filings_parser.ipynb` | `scripts/02_filings_parser.py` |
| `03_valuation.ipynb` | `scripts/03_valuation.py` |
| `04_option_pricer.ipynb` | `scripts/04_option_pricer.py` |
| `05_backtest_hygiene.ipynb` | `scripts/05_backtest_hygiene.py` |
| `06_bond_sensitivity.ipynb` | `scripts/06_bond_sensitivity.py` |
| `07_paper_trading_dry_run.ipynb` | `scripts/07_paper_trading_dry_run.py` |

권장 순서:

1. `py -m venv .venv`
2. `.venv\Scripts\python -m pip install -r requirements.txt`
3. `.venv\Scripts\jupyter lab`
