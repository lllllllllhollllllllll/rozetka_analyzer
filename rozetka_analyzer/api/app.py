import os
import sqlite3
import pandas as pd
from flask import Flask, send_from_directory

app = Flask(__name__)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")
DB_PATH = os.path.join(PROJECT_ROOT, "data", "rozetka_data.db")

BRAND_NOISE_PATTERN = r"КНОПКОВИЙ|ТЕЛЕФОН|МОБІЛЬНИЙ|ІНШИЙ"

# Префікси, які прибираємо з назви найдорожчого товару
TITLE_PREFIXES_TO_STRIP = [
    "Мобільний телефон ",
    "Смартфон ",
    "смартфон ",
    "Телефон ",
    "телефон ",
]

MAX_TITLE_LENGTH = 35


def clean_product_title(title: str) -> str:
    """Видаляє технічні префікси з назви товару та обрізає занадто довгу назву."""
    for prefix in TITLE_PREFIXES_TO_STRIP:
        if title.startswith(prefix):
            title = title[len(prefix):]
            break
    title = title.strip()
    if len(title) > MAX_TITLE_LENGTH:
        title = title[:MAX_TITLE_LENGTH - 3] + "..."
    return title


def calculate_market_metrics() -> "dict | None":
    """
    Розраховує ключові метрики ринку на основі даних із БД:
    - загальна кількість, середня ціна, частка зі знижкою
    - лідер за зваженим індексом знижок
    - домінуючий бренд
    - найдорожчий товар

    Повертає словник або None у разі відсутності даних.
    """
    if not os.path.exists(DB_PATH):
        return None

    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql("SELECT * FROM products", conn)
        conn.close()
    except Exception as e:
        print(f"[API] Помилка читання БД: {e}")
        return None

    if df.empty:
        return None

    # Очищення технічних брендів
    df = df[~df["brand"].str.contains(BRAND_NOISE_PATTERN, case=False, na=False)]
    if df.empty:
        return None

    # Найдорожчий товар
    most_expensive_row = df.loc[df["price"].idxmax()]
    max_price = int(most_expensive_row["price"])
    max_title = clean_product_title(most_expensive_row["title"])

    # Загальні метрики
    total = len(df)
    with_discount = len(df[df["discount_percent"] > 0])
    avg_price = int(df["price"].mean())
    avg_discount = round(df["discount_percent"].mean(), 1)

    # Зважений індекс знижок: avg_discount * sqrt(кількість акційних товарів)
    discount_df = df[df["discount_percent"] > 0]
    if not discount_df.empty:
        brand_stats = discount_df.groupby("brand").agg(
            avg_discount=("discount_percent", "mean"),
            product_count=("discount_percent", "count"),
        )
        brand_stats["weighted_index"] = (
            brand_stats["avg_discount"] * brand_stats["product_count"] ** 0.5
        )
        discount_leader = brand_stats["weighted_index"].idxmax()
    else:
        discount_leader = "Немає акційних товарів"

    # Домінуючий бренд (за кількістю моделей)
    dominant_brand = df["brand"].value_counts().idxmax()
    dominant_count = df["brand"].value_counts().max()

    return {
        "total": total,
        "with_discount": with_discount,
        "avg_price": avg_price,
        "avg_discount": avg_discount,
        "discount_leader": discount_leader,
        "dominant_brand": dominant_brand,
        "dominant_count": dominant_count,
        "max_price": max_price,
        "max_title": max_title,
    }


@app.route("/")
def index():
    metrics = calculate_market_metrics()

    if not metrics:
        return """
        <body style='background:#000;color:#fff;padding:50px;font-family:sans-serif;'>
            <h2>База даних не ініціалізована або порожня.</h2>
            <p>Запустіть <code>main.py</code> для збору даних.</p>
        </body>
        """

    try:
        charts = sorted([f for f in os.listdir(REPORTS_DIR) if f.endswith(".png")])
    except Exception:
        charts = []

    chart_items = ""
    if not charts:
        chart_items = "<div class='empty-msg'>Графіки ще не згенеровані. Запустіть main.py.</div>"
    else:
        for chart in charts:
            chart_items += f'<div class="chart-box"><img src="/reports/{chart}"></div>\n'

    return f"""<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="utf-8">
    <title>Система аналізу даних Rozetka</title>
    <style>
        *, *::before, *::after {{ box-sizing: border-box; }}

        body {{
            background: #000;
            color: #fff;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            padding: 40px;
            margin: 0;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        h1 {{
            font-size: 22px;
            text-transform: uppercase;
            letter-spacing: 2px;
            border-bottom: 2px solid #fff;
            padding-bottom: 20px;
            margin-bottom: 40px;
        }}

        .stats-grid {{
            display: flex;
            gap: 20px;
            margin-bottom: 50px;
            flex-wrap: wrap;
        }}

        .metric-card {{
            border: 1px solid #fff;
            padding: 25px;
            flex: 1;
            min-width: 180px;
            background: #050505;
            transition: transform 0.2s;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}

        .metric-card:hover {{
            transform: translateY(-5px);
        }}

        .metric-card label {{
            display: block;
            color: #666;
            font-size: 11px;
            margin-bottom: 15px;
            font-weight: bold;
            letter-spacing: 1px;
        }}

        .metric-card span {{
            font-size: 22px;
            font-weight: bold;
            display: block;
            line-height: 1.2;
        }}

        .metric-card small {{
            display: block;
            color: #888;
            font-size: 11px;
            margin-top: 10px;
            border-top: 1px solid #222;
            padding-top: 8px;
        }}

        .charts-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }}

        .chart-box {{
            border: 1px solid #222;
            background: #0a0a0a;
            padding: 15px;
        }}

        img {{
            width: 100%;
            filter: grayscale(100%);
            transition: filter 0.4s ease, transform 0.4s ease;
            display: block;
        }}

        img:hover {{
            filter: grayscale(0%) contrast(1.1);
            transform: scale(1.02);
            cursor: zoom-in;
        }}

        .empty-msg {{
            color: #444;
            font-style: italic;
            grid-column: span 2;
            text-align: center;
            padding: 50px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Система збору та аналізу даних Rozetka</h1>

        <div class="stats-grid">
            <div class="metric-card">
                <label>ОБСЯГ ВИБІРКИ</label>
                <span>{metrics['total']} од.</span>
                <small>З них зі знижкою: {metrics['with_discount']} од.</small>
            </div>
            <div class="metric-card">
                <label>СЕРЕДНЯ ВАРТІСТЬ</label>
                <span>{metrics['avg_price']} грн</span>
                <small>Середня знижка: {metrics['avg_discount']}%</small>
            </div>
            <div class="metric-card">
                <label>ЛІДЕР ЗА РІВНЕМ ЗНИЖОК</label>
                <span>{metrics['discount_leader']}</span>
                <small>Зважений індекс активності</small>
            </div>
            <div class="metric-card">
                <label>ДОМІНУЮЧИЙ БРЕНД</label>
                <span>{metrics['dominant_brand']}</span>
                <small>Кількість моделей: {metrics['dominant_count']} од.</small>
            </div>
            <div class="metric-card">
                <label>НАЙДОРОЖЧИЙ ТОВАР</label>
                <span>{metrics['max_price']} грн</span>
                <small title="{metrics['max_title']}">Модель: {metrics['max_title']}</small>
            </div>
        </div>

        <div class="charts-grid">
            {chart_items}
        </div>
    </div>
</body>
</html>"""


@app.route("/reports/<filename>")
def serve_report(filename):
    return send_from_directory(REPORTS_DIR, filename)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
