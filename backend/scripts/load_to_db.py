"""JSON с сырыми строками -> Postgres. ELT: одна плоская таблица.

Источник — data/raw_data.json. Кто его сгенерировал (синтетика или реальные
данные) — не важно: load_to_db.py читает JSON и не зависит от генератора.

Конфиг (DB_URL, DB_TABLE) — в backend/config.py.
Реальный пароль — в backend/local_config.py (не коммитится).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))          # scripts/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # backend/

import json
import pandas as pd
from sqlalchemy import create_engine
import config

# кириллица -> snake_case латиницей
RENAME = {
    "Дата":           "date",
    "Смена":          "shift",
    "Линия":          "line",
    "УПАКОВАНО_КГ":   "volume_kg",
    "Простой_минуты": "downtime_min",
    "Проблема":       "problem",
    "Комментарий":    "comment",
    "Смена_номер":    "shift_number",
    "Год":            "year",
    "Месяц":          "month",
    "Месяц_имя":      "month_name",
}

RAW_JSON = Path(__file__).resolve().parent.parent.parent / "data" / "raw_data.json"


def load_source() -> pd.DataFrame:
    """Читает сырые строки из JSON. Не знает, синтетика это или реальные данные."""
    if not RAW_JSON.exists():
        raise FileNotFoundError(
            f"{RAW_JSON} не найден. Сначала запусти "
            f"`python backend/scripts/make_synthetic_df.py` (или свой генератор)."
        )
    with open(RAW_JSON, encoding="utf-8") as f:
        records = json.load(f)
    return pd.DataFrame(records)


def main() -> None:
    df = load_source().rename(columns=RENAME)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["volume_kg"]    = pd.to_numeric(df["volume_kg"], errors="coerce")
    df["downtime_min"] = pd.to_numeric(df["downtime_min"], errors="coerce")

    engine = create_engine(config.DB_URL)
    df.to_sql(
        config.DB_TABLE,
        engine,
        if_exists="replace",
        index=False,
        method="multi",
        chunksize=1000,
    )
    print(f"OK: {len(df)} строк, {len(df.columns)} колонок -> {config.DB_TABLE}")
    print("Колонки:", list(df.columns))


if __name__ == "__main__":
    main()