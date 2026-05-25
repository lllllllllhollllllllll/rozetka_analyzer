import os
import sqlite3
import pandas as pd
import config


class DBManager:
    """
    Відповідає за збереження даних у SQLite та експорт у Excel.
    """

    def __init__(self):
        # Створюємо директорію для бази даних, якщо її немає
        os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)

    def save_products(self, products: list) -> None:
        """
        Зберігає список товарів у таблицю products.
        Дублікати за полем title видаляються (залишається останній запис).
        """
        if not products:
            return

        new_df = pd.DataFrame(products)

        # Відкидаємо товари без розпізнаного бренду — вони не несуть аналітичної цінності
        new_df = new_df[new_df["brand"] != "ІНШИЙ"]

        if new_df.empty:
            return

        conn = sqlite3.connect(config.DB_PATH)
        try:
            # Зчитуємо наявні дані (якщо таблиця вже існує)
            try:
                existing_df = pd.read_sql("SELECT * FROM products", conn)
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            except Exception:
                combined_df = new_df

            # Видаляємо дублікати — залишаємо останній запис для кожного title
            combined_df = combined_df.drop_duplicates(subset=["title"], keep="last")

            combined_df.to_sql("products", conn, if_exists="replace", index=False)
            conn.commit()

        finally:
            conn.close()

    def export_to_excel(self, output_path: str = "reports/export.xlsx") -> str:
        """
        Експортує всі дані з БД у Excel-файл.
        Повертає шлях до збереженого файлу.
        """
        conn = sqlite3.connect(config.DB_PATH)
        try:
            df = pd.read_sql("SELECT * FROM products", conn)
        finally:
            conn.close()

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_excel(output_path, index=False)
        return output_path
