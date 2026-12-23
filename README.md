# 📦 Packaging Analysis

Аналитический дашборд для производственной отчётности упаковочного цеха.
[🌐 Демо](https://anatoliy-shi.github.io/packaging-analysis/) 
<img src="docs/dashboard.png" alt="alt" width="350" height='240'>
<img src="docs/powerbi%20-%203%20shift.png" alt="alt" width="400">
<img src="docs/powerbi%20-%20all%20shifts.png" alt="alt" width="400">
---

## 🎯 О проекте

Сквозной аналитический пайплайн для производственных данных упаковочного цеха:

- **Backend (Python + pandas)** — парсинг «грязного» Excel, очистка, расчёт метрик, экспорт в JSON/CSV
- **Frontend (React + Recharts)** — интерактивный дашборд: KPI-карточки, графики по сменам и месяцам
- **SQL-слой (PostgreSQL)** — загрузка данных в БД (ELT, flat table), 7 аналитических запросов с CTE и оконными функциями
- **BI-слой (Power BI + DAX)** — подключение к PostgreSQL, меры DAX, дашборд с инсайтами и срезами

**Публичная версия** работает на **синтетических данных** (2024 год, март–сентябрь, 5 смен, 5 линий, ~1000 строк), структурно идентичных реальному отчёту. Реальный проект используется в закрытом контуре компании.

---

## 🚀 Быстрый старт

### 1. Клонировать и установить

```bash
git clone https://github.com/Anatoliy-Shi/packaging-analysis.git
cd packaging-analysis
```

### 2. Backend — генерация данных

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/make_demo_data.py
```

### 3. Frontend — запуск дашборда

```bash
cd ../frontend
npm install
npm run dev
```

Открой `http://localhost:5173`.

---

### 4. BI-пайплайн (PostgreSQL + Power BI) — опционально

```bash
pip install sqlalchemy "psycopg[binary]" pandas
python backend/scripts/make_synthetic_df.py     # → data/raw_data.json
python backend/scripts/load_to_db.py            # → Postgres
```

## 📊 Что умеет

| Функция | Реализация |
|---------|-----------|
| Парсинг «грязного» Excel | pandas + openpyxl, авто-поиск шапки |
| Очистка данных | обработка пропусков, три формата времени, объединённые ячейки |
| Агрегация | по сменам, по месяцам, «месяц × смена» |
| Визуализация | Recharts: bar, stacked bar, line, composed |
| Фильтр по периоду | пресеты + кастомный диапазон |
| Экспорт | CSV (для BI) + JSON (для фронта) |
| Загрузка в БД | pandas to_sql → PostgreSQL (ELT, flat table) |
| SQL-аналитика | CTE + оконные функции: LAG, SUM OVER, RANK OVER, RANK OVER (PARTITION BY), AVG OVER (PARTITION BY) |
| BI-визуализация | Power BI: KPI-карточки, line/bar/pie, slicers по смене и месяцу |
| DAX-меры | SUM, AVERAGE, DIVIDE, CALCULATE, ALL |
| Адаптив | работает на телефоне |

---

## 🗄 BI Pipeline (SQL + Power BI)
https://docs/powerbi.png

Источник — PostgreSQL. Синтетика (make_synthetic_df.py, seed=42) загружается через pandas to_sql в одну плоскую таблицу raw_production_data (load_to_db.py).

Почему flat table, а не звезда: отчёт на ~1000 строк — нормализация не даёт выигрыша в производительности и усложняет пайплайн. Все агрегации вынесены в SQL (sql/queries.sql) и DAX-меры.

SQL: 7 запросов с CTE и оконными функциями:
LAG OVER — MoM-динамика объёма
SUM OVER (ORDER BY) — накопительный итог
RANK OVER — рейтинг линий
SUM OVER () — доля линии в общем объёме
RANK OVER (PARTITION BY) — топ-3 линии в каждом месяце
AVG OVER (PARTITION BY) — «плохие» дни (простой выше среднего по линии)

Агрегаты округлены через ::numeric + ROUND(..., 2) — стандартная практика для отчётов, чтобы избежать артефактов IEEE 754 (double precision).

Power BI: подключение через Get Data → PostgreSQL (Import). Меры: Total Volume, Total Downtime, Avg Downtime, Volume per Downtime, Pct Downtime. Визуалы: KPI-карточки, динамика по месяцам, доля простоев, средний простой по сменам, объём по месяцам, slicers по смене и месяцу.

Инсайт: Вторая смена — 43.11% всех простоев при среднем объёме (8.27M кг). Третья — лидер по объёму (11.55M кг) и минимальный простой (240 мин). Контраст ≈4.75× по простою. Динамика: просадки в июне (≈6.2M) и августе (≈6.3M), пик в июле (≈6.6M), восстановление в сентябре.

Единый источник данных: make_synthetic_df.py → data/raw_data.json. Из него:
load_to_db.py → Postgres → Power BI
make_demo_data.py → агрегаты → analytics.json → React-фронт
Один датасет — два инструмента. Цифры на React- и Power BI-дашбордах согласованы.
Конфиг: backend/config.py (публичный) + backend/local_config.py (не коммитится, реальный DB_URL).

---

## 🛠 Стек

**Backend:**
- Python 3.10+
- pandas, openpyxl
- SQLAlchemy, psycopg3
- PostgreSQL 16+

**BI:**
- Power BI Desktop
- DAX

**Frontend:**
- React 18 + Vite
- Recharts
- TailwindCSS

**Инфраструктура:**
- Git, GitHub Pages

---

## 🏗 Архитектура

```
Excel (.xlsm) — реальные данные (закрытый контур)
    │
    ▼  backend/loader.py  (ffill для объединённых дат)
DataFrame (очищенный, ~2242 строки)
    │
    ├──► backend/exporters.py ──► analytics.json + *.csv ──► React-дашборд
    │
    └──► backend/scripts/export_real_to_raw_json.py
                │
                ▼
        data/raw_data.json
                │
                ├──► backend/scripts/load_to_db.py
                │       │
                │       ▼
                │   PostgreSQL: raw_production_data (flat table, ELT)
                │       │
                │       ▼
                │   sql/queries.sql (7 запросов, CTE + OVER)
                │       │
                │       ▼
                │   Power BI (Import + DAX)
                │
                └──► backend/scripts/make_demo_data.py
                        │
                        ▼
                  analytics.json → React-фронт
```
Публичная демо-версия использует синтетику (make_synthetic_df.py, make_demo_data.py) — реальные данные в репозиторий не попадают.
---

## 📂 Структура проекта

```
packaging-analysis/
├── backend/                    # Python
│   ├── config.py               # настройки, пути, колонки, DB_URL (публичный)
│   ├── local_config.py         # локальные переопределения (не коммитится)
│   ├── loader.py               # Excel → DataFrame (ffill для дат)
│   ├── analytics.py            # DataFrame → метрики
│   ├── exporters.py            # метрики → CSV + JSON
│   ├── main.py                 # оркестрация
│   └── scripts/
│       ├── make_demo_data.py   # агрегация raw_data.json → analytics.json
│       ├── make_synthetic_df.py# синтетика → data/raw_data.json
│       ├── export_real_to_raw_json.py  # реальные → data/raw_data.json
│       └── load_to_db.py       # raw_data.json → Postgres
│
├── frontend/                   # React
│   ├── src/
│   │   ├── components/
│   │   ├── charts/
│   │   └── hooks/
│   └── public/data/
│       └── analytics.json      # синтетические данные
│
├── sql/
│   └── queries.sql             # 7 запросов: CTE, окна, top-N
│
├── data/
│   └── raw_data.json           # сырые строки (синтетика или реальные)
│
├── docs/
│   ├── dashboard.png           # React-дашборд
│   └── powerbi.png             # Power BI-дашборд
│
├── README.md
├── LICENSE
└── .gitignore
```

---

## 🔒 Конфиденциальность

Проект работает с реальными производственными данными, которые
не могут быть опубликованы.

В публичном репозитории — **синтетическая версия**:

- Данные за **2024 год** (не реальный период)
- **5 смен** и **5 линий** (не реальные)
- Объём и простои **выдуманы**
- В JSON стоит флаг `_demo: true`
- Синтетика структурно идентична реальному отчёту (те же колонки, типы, гранулярность)

Относительные соотношения (какая смена эффективнее) **сохранены** —
чтобы дашборд показывал осмысленные тренды.

**Переключается одним скриптом:**

```bash
python backend/scripts/make_synthetic_df.py    # синтетика → data/raw_data.json
python backend/scripts/make_demo_data.py       # агрегаты → analytics.json
```

---

## 📄 Лицензия

MIT — см. [LICENSE](LICENSE)

---

## 👤 Автор

**Анатолий Шипилов**
- GitHub: [@Anatoliy-Shi](https://github.com/Anatoliy-Shi)