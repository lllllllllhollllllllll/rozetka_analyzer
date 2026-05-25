import os
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import config

# Налаштування глобального стилю графіків
plt.rcParams.update({
    "figure.facecolor": "#ffffff",
    "axes.facecolor": "#ffffff",
    "savefig.facecolor": "#ffffff",
    "text.color": "#000000",
    "axes.labelcolor": "#000000",
    "xtick.color": "#000000",
    "ytick.color": "#000000",
    "axes.edgecolor": "#000000",
    "font.family": "sans-serif",
})

# Значення брендів, які виключаємо з графіків.
# АНОНІМНИЙ — товари без розпізнаного бренду, не несуть аналітичної цінності.
BRAND_NOISE_PATTERN = r"КНОПКОВИЙ|ТЕЛЕФОН|МОБІЛЬНИЙ|ІНШИЙ"

# Межі цінових сегментів (у гривнях)
PRICE_SEGMENTS = [0, 12_000, 35_000, 300_000]
SEGMENT_LABELS = ["Бюджетний", "Середній", "Преміальний"]


def load_and_clean_data(db_path: str) -> "pd.DataFrame | None":
    """
    Завантажує дані з БД, очищує від технічних записів і нульових цін.
    Повертає DataFrame або None, якщо даних немає.
    """
    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql("SELECT * FROM products", conn)
        conn.close()
    except Exception as e:
        print(f"[ERROR] Помилка читання БД: {e}")
        return None

    if df.empty:
        print("[ERROR] База даних порожня.")
        return None

    # Видалення технічних записів у брендах
    df = df[~df["brand"].fillna("").str.contains(BRAND_NOISE_PATTERN, case=False)]

    # Приведення числових полів до правильного типу
    for col in ["price", "reviews", "discount_percent"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Видалення товарів із нульовою ціною
    df = df[df["price"] > 0]

    if df.empty:
        print("[ERROR] Після очищення валідних даних не залишилось.")
        return None

    return df


def save_chart(output_dir: str, filename: str) -> None:
    """Зберігає поточний активний графік і закриває його."""
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, filename), dpi=150)
    plt.close()


class DataVisualizer:
    """
    Генерує набір аналітичних графіків на основі даних із БД Rozetka.
    Результати зберігаються у директорії reports/.
    """

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def create_all_charts(self) -> None:
        """
        Основний метод: завантажує дані та будує всі 7 графіків.
        """
        df = load_and_clean_data(config.DB_PATH)
        if df is None:
            return

        # Дані тільки для топ-6 брендів (для порівняльних графіків)
        top_brand_names = df["brand"].value_counts().nlargest(6).index
        df_top = df[df["brand"].isin(top_brand_names)].copy()

        self._chart_price_boxplot(df_top)
        self._chart_market_share_pie(df)
        self._chart_discount_by_brand(df_top)
        self._chart_price_vs_reviews(df_top)
        self._chart_price_segments(df)
        self._chart_top_brands_bar(df)
        self._chart_price_histogram(df)

        print("[INFO] Всі графіки успішно створено.")

    # ------------------------------------------------------------------
    # Приватні методи — кожен відповідає за один графік
    # ------------------------------------------------------------------

    def _chart_price_boxplot(self, df: pd.DataFrame) -> None:
        """1. Boxplot розподілу цін за брендами."""
        plt.figure(figsize=(12, 6))

        sns.boxplot(
            x="brand", y="price", data=df,
            color="#ffffff", fliersize=0,
            boxprops=dict(edgecolor="#000000"),
        )
        sns.stripplot(
            x="brand", y="price", data=df,
            hue="brand", jitter=True, alpha=0.6,
            palette="viridis", legend=False,
        )

        plt.title("Розподіл вартості моделей за брендами", fontsize=14, pad=15)
        plt.xlabel("Бренд")
        plt.ylabel("Ціна (грн)")
        plt.grid(True, linestyle="--", alpha=0.3)

        save_chart(self.output_dir, "1_price_distribution.png")

    def _chart_market_share_pie(self, df: pd.DataFrame) -> None:
        """2. Кругова діаграма частки брендів у вибірці."""
        plt.figure(figsize=(8, 8))

        df["brand"].value_counts().nlargest(6).plot.pie(
            autopct="%1.1f%%",
            cmap="viridis",
            textprops={"color": "#000000", "weight": "bold"},
            wedgeprops={"edgecolor": "#ffffff", "linewidth": 2},
        )

        plt.title("Частка брендів у вибірці", fontsize=14, pad=15)
        plt.ylabel("")

        save_chart(self.output_dir, "2_market_share.png")

    def _chart_discount_by_brand(self, df: pd.DataFrame) -> None:
        """3. Стовпчаста діаграма середньої знижки за брендами."""
        plt.figure(figsize=(12, 6))

        avg_discounts = (
            df.groupby("brand")["discount_percent"]
            .mean()
            .sort_values(ascending=False)
        )

        bars = plt.bar(avg_discounts.index, avg_discounts.values)

        for bar in bars:
            height = bar.get_height()
            plt.text(
                bar.get_x() + bar.get_width() / 2,
                height + 0.5,
                f"{height:.1f}%",
                ha="center",
                fontsize=10,
            )

        plt.title("Середній відсоток знижки за брендами", fontsize=14, pad=15)
        plt.xlabel("Бренд")
        plt.ylabel("Середня знижка (%)")
        plt.xticks(rotation=15)
        plt.grid(True, linestyle="--", alpha=0.3, axis="y")

        save_chart(self.output_dir, "3_discounts_analysis.png")

    def _chart_price_vs_reviews(self, df: pd.DataFrame) -> None:
        """4. Scatter plot: ціна vs кількість відгуків."""
        try:
            plt.figure(figsize=(12, 6))

            sns.scatterplot(
                x="price", y="reviews", hue="brand", data=df,
                s=90, alpha=0.8, edgecolor="#000000",
                linewidth=0.6, palette="tab10",
            )

            plt.title("Залежність між ціною та кількістю відгуків", fontsize=14, pad=15)
            plt.xlabel("Ціна (грн)")
            plt.ylabel("Кількість відгуків")
            plt.legend(title="Бренди", loc="upper right")
            plt.grid(True, linestyle="--", alpha=0.3)

            save_chart(self.output_dir, "4_market_clusters.png")

        except Exception as e:
            print(f"[ERROR] Scatter plot: {e}")

    def _chart_price_segments(self, df: pd.DataFrame) -> None:
        """5. Розподіл товарів за ціновими сегментами."""
        plt.figure(figsize=(10, 6))

        df["segment"] = pd.cut(df["price"], bins=PRICE_SEGMENTS, labels=SEGMENT_LABELS)

        df["segment"].value_counts().sort_index().plot(
            kind="bar",
            color="#1f77b4",
            edgecolor="black",
            linewidth=1,
        )

        plt.title("Розподіл товарів за ціновими сегментами", fontsize=14, pad=15)
        plt.xlabel("Ціновий сегмент")
        plt.ylabel("Кількість товарів")
        plt.xticks(rotation=0)
        plt.grid(True, linestyle="--", alpha=0.3, axis="y")

        save_chart(self.output_dir, "5_segments.png")

    def _chart_top_brands_bar(self, df: pd.DataFrame) -> None:
        """6. Топ-10 брендів за кількістю моделей."""
        plt.figure(figsize=(12, 6))

        top_counts = df["brand"].value_counts().nlargest(10)

        sns.barplot(
            x=top_counts.index,
            y=top_counts.values,
            palette="viridis",
            hue=top_counts.index,
            legend=False,
        )

        plt.title("Топ брендів за кількістю моделей", fontsize=14, pad=15)
        plt.xlabel("Бренд")
        plt.ylabel("Кількість моделей")
        plt.xticks(rotation=20)
        plt.grid(True, linestyle="--", alpha=0.3, axis="y")

        save_chart(self.output_dir, "6_top_brands.png")

    def _chart_price_histogram(self, df: pd.DataFrame) -> None:
        """7. Гістограма розподілу цін із кривою густини (KDE)."""
        plt.figure(figsize=(12, 6))

        sns.histplot(df["price"], bins=30, kde=True, color="#4c72b0")

        plt.title("Гістограма розподілу цін", fontsize=14, pad=15)
        plt.xlabel("Ціна (грн)")
        plt.ylabel("Кількість товарів")
        plt.grid(True, linestyle="--", alpha=0.3)

        save_chart(self.output_dir, "7_price_histogram.png")
