from __future__ import annotations

from .paths import PROCESSED_DIR, ROOT


def main() -> None:
    print("Quant Trader Starter")
    print(f"root={ROOT}")
    print(f"processed_data={PROCESSED_DIR}")
    print("Run scripts\\01_macro_state.py through scripts\\05_backtest_hygiene.py")


if __name__ == "__main__":
    main()
