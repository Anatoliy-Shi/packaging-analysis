"""Агрегация data/raw_data.json -> analytics.json для React-фронта.

Источник — data/raw_data.json (сырые строки, синтетика или реальные).
Структура JSON совпадает с той, что ждёт React.

Запуск:
    python backend/scripts/make_demo_data.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # backend/

import json
from datetime import datetime

import pandas as pd
import config

ROOT = Path(__file__).resolve().parent.parent.parent
RAW_JSON = ROOT / "data" / "raw_data.json"
OUTPUTS = [
    ROOT / "frontend" / "public" / "data" / "analytics.json",
    ROOT / "frontend" / "dist" / "data" / "analytics.json",
]

MONTHS_RU = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн",
             "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]


def load_raw_df() -> pd.DataFrame:
    """Читает сырые строки из data/raw_data.json."""
    if not RAW_JSON.exists():
        raise FileNotFoundError(
            f"{RAW_JSON} не найден. Сначала запусти "
            f"`python backend/scripts/make_synthetic_df.py`."
        )
    with open(RAW_JSON, encoding="utf-8") as f:
        records = json.load(f)
    df = pd.DataFrame(records)
    df["Дата"] = pd.to_datetime(df["Дата"], errors="coerce")
    df = df[df["Дата"].notna()].copy()
    df["УПАКОВАНО_КГ"] = pd.to_numeric(df["УПАКОВАНО_КГ"], errors="coerce")
    df["Простой_минуты"] = pd.to_numeric(df["Простой_минуты"], errors="coerce")
    return df


def build_payload(df: pd.DataFrame) -> dict:
    """Агрегирует DataFrame в структуру, которую ждёт React."""
    df = df.copy()
    df["Год"] = df["Дата"].dt.year
    df["Месяц"] = df["Дата"].dt.month
    df["_tons"] = df["УПАКОВАНО_КГ"] / 1000
    df["_hours"] = df["Простой_минуты"] / 60

    # --- by_month ---
    by_month = []
    for (year, month), g in df.groupby(["Год", "Месяц"], sort=True):
        by_month.append({
            "year": int(year),
            "month": int(month),
            "label": f"{MONTHS_RU[int(month) - 1]} {int(year)}",
            "tons": round(g["_tons"].sum(), 1),
            "hours": round(g["_hours"].sum(), 1),
        })

    # --- by_month_shift ---
    by_month_shift = []
    for (year, month), g in df.groupby(["Год", "Месяц"], sort=True):
        shifts = []
        for shift_num in range(1, config.SHIFT_COUNT + 1):
            sg = g[g["Смена_номер"] == shift_num]
            if sg.empty:
                continue
            shifts.append({
                "shift": int(shift_num),
                "tons": round(sg["_tons"].sum(), 1),
                "hours": round(sg["_hours"].sum(), 1),
            })
        by_month_shift.append({
            "year": int(year),
            "month": int(month),
            "label": f"{MONTHS_RU[int(month) - 1]} {int(year)}",
            "shifts": shifts,
        })

    # --- volume_by_shift / downtime_by_shift / combined_by_shift ---
    volume_by_shift = []
    downtime_by_shift = []
    for shift_num in range(1, config.SHIFT_COUNT + 1):
        sg = df[df["Смена_номер"] == shift_num]
        volume_by_shift.append({
            "shift": int(shift_num),
            "tons": round(sg["_tons"].sum(), 1),
        })
        downtime_by_shift.append({
            "shift": int(shift_num),
            "hours": round(sg["_hours"].sum(), 1),
        })
    combined_by_shift = [
        {
            "shift": s,
            "tons": volume_by_shift[s - 1]["tons"],
            "hours": downtime_by_shift[s - 1]["hours"],
        }
        for s in range(1, config.SHIFT_COUNT + 1)
    ]

    total_tons = round(df["_tons"].sum(), 1)
    total_hours = round(df["_hours"].sum(), 1)

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "period": {
            "from": df["Дата"].min().strftime("%Y-%m-%d"),
            "to": df["Дата"].max().strftime("%Y-%m-%d"),
            "days": (df["Дата"].max() - df["Дата"].min()).days + 1,
        },
        "summary": {
            "total_kg": round(total_tons * 1000, 0),
            "total_tons": total_tons,
            "total_downtime_minutes": round(total_hours * 60, 0),
            "total_downtime_hours": total_hours,
            "shift_count": int(df["Смена_номер"].nunique()),
            "line_count": int(df["Линия"].nunique()),
            "row_count": int(len(df)),
        },
        "volume_by_shift": volume_by_shift,
        "downtime_by_shift": downtime_by_shift,
        "combined_by_shift": combined_by_shift,
        "by_month": by_month,
        "by_month_shift": by_month_shift,
        "_demo": True,
        "_note": "Синтетические данные. Не связаны с реальным производством.",
    }


def main() -> None:
    df = load_raw_df()
    payload = build_payload(df)
    text = json.dumps(payload, ensure_ascii=False, indent=2)

    for path in OUTPUTS:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"✅ {path.relative_to(ROOT)}")

    print(f"\n🎉 Готово: {len(df)} строк → analytics.json")
    print(f"   Период: {payload['period']['from']} → {payload['period']['to']}")
    print(f"   Всего: {payload['summary']['total_tons']} т")
    print(f"   Простой: {payload['summary']['total_downtime_hours']} ч")


if __name__ == "__main__":
    main()