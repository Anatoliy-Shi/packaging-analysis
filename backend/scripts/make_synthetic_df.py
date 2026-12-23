"""Синтетический DataFrame с той же структурой, что loader.load_dataframe().
Данные выдуманные, seed фиксирован. Для загрузки в Postgres (демо)."""
from pathlib import Path
import random
from datetime import date, timedelta

import pandas as pd

random.seed(42)

# ─── Параметры демо ────────────────────────────────────────────────
DEMO_YEAR = 2024
DEMO_MONTHS = [3, 4, 5, 6, 7, 8, 9]        # Мар–Сен, как в make_demo_data.py
SHIFT_COUNT = 5
LINE_COUNT = 5

SHIFT_NAMES = {
    1: "Первая",
    2: "Вторая",
    3: "Третья",
    4: "Четвертая",
    5: "Пятая",
}

SHIFT_PROFILES = {
    1: {"tons": (30, 60), "hours": (3, 8)},
    2: {"tons": (25, 55), "hours": (12, 25)},   # проблемная
    3: {"tons": (40, 75), "hours": (2, 6)},     # лучшая
    4: {"tons": (30, 65), "hours": (4, 10)},
    5: {"tons": (20, 50), "hours": (6, 14)},
}

PROBLEMS = ["Переналадка", "Остановка линии", "Брак", "Наладка", "Плановый ремонт"]


from calendar import monthrange

def make_synthetic_df() -> pd.DataFrame:
    """Возвращает DataFrame с колонками как у loader.load_dataframe()."""
    records = []

    for month in DEMO_MONTHS:
        last_day = monthrange(DEMO_YEAR, month)[1]          # ← реальное число дней в месяце
        for day in range(1, last_day + 1):
            base_date = date(DEMO_YEAR, month, day)
            for shift_num in range(1, SHIFT_COUNT + 1):
                day_offset = shift_num - 1
                if day + day_offset > last_day:              # ← смена уехала бы в следующий месяц
                    continue
                current_date = base_date + timedelta(days=day_offset)
                profile = SHIFT_PROFILES[shift_num]
                line = random.randint(1, LINE_COUNT)

                volume_kg = round(random.uniform(*profile["tons"]) * 1000, 1)
                downtime_min = round(random.uniform(*profile["hours"]) * 60, 1)

                records.append({
                    "Дата": current_date,
                    "Смена": SHIFT_NAMES[shift_num],
                    "Линия": line,
                    "УПАКОВАНО_КГ": volume_kg,
                    "Простой_минуты": downtime_min,
                    "Проблема": random.choice(PROBLEMS) if downtime_min > 120 else None,
                    "Комментарий": None,
                })

    df = pd.DataFrame(records)

    # добиваем колонки, которые loader добавляет в _clean()
    df["Смена_номер"] = df["Смена"].map({v: k for k, v in SHIFT_NAMES.items()})
    df["Год"] = pd.to_datetime(df["Дата"]).dt.year
    df["Месяц"] = pd.to_datetime(df["Дата"]).dt.month
    months_ru = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн",
                 "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]
    df["Месяц_имя"] = df["Месяц"].apply(lambda m: months_ru[m - 1])

    return df

def export_raw_json(df: pd.DataFrame, path: Path) -> None:
    """Сохраняет сырые строки в JSON для load_to_db.py."""
    df_json = df.copy()
    df_json["Дата"] = df_json["Дата"].astype(str)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        df_json.to_json(orient="records", force_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"✅ {path}")


def main() -> None:
    df = make_synthetic_df()
    root = Path(__file__).parent.parent.parent
    export_raw_json(df, root / "data" / "raw_data.json")
    print(f"OK: {len(df)} строк, {len(df.columns)} колонок -> data/raw_data.json")


if __name__ == "__main__":
    main()