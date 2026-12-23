"""Реальные данные (loader.load_dataframe) -> data/raw_data.json.
Только локально. Не коммить raw_data.json с реальными данными.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # backend/

import json
import pandas as pd
from loader import load_dataframe

ROOT = Path(__file__).resolve().parent.parent.parent
RAW_JSON = ROOT / "data" / "raw_data.json"


def main() -> None:
    df = load_dataframe()

    # нормализуем дату и отбрасываем строки без даты
    df["Дата"] = pd.to_datetime(df["Дата"], errors="coerce")
    n_before = len(df)
    df = df[df["Дата"].notna()].copy()
    n_dropped = n_before - len(df)

    df_json = df.copy()
    df_json["Дата"] = df_json["Дата"].dt.strftime("%Y-%m-%d")
    RAW_JSON.parent.mkdir(parents=True, exist_ok=True)
    RAW_JSON.write_text(
        df_json.to_json(orient="records", force_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"OK: {len(df)} строк -> {RAW_JSON} (отброшено {n_dropped} без даты)")


if __name__ == "__main__":
    main()