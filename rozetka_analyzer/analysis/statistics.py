import sqlite3
import pandas as pd
import config


class DataAnalyzer:
    """
    Формує зведений статистичний звіт на основі даних із БД.
    """

    def get_report(self) -> "dict | str":
        """
        Повертає словник із основними метриками або рядок із повідомленням про помилку.
        """
        conn = sqlite3.connect(config.DB_PATH)
        try:
            df = pd.read_sql("SELECT * FROM products", conn)
        finally:
            conn.close()

        if df.empty:
            return "База даних порожня."

        return {
            "загальна_кількість": len(df),
            "середня_ціна": round(df["price"].mean(), 2),
            "максимальна_ціна": df["price"].max(),
            "мінімальна_ціна": df["price"].min(),
            "бренди": df["brand"].value_counts().to_dict(),
        }
