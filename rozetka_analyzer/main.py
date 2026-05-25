import asyncio
from core.scraper import RozetkaScraper
from core.parser import RozetkaParser
from data.db_manager import DBManager
from analysis.visualizer import DataVisualizer

PAGES_TO_SCAN = 3
DELAY_BETWEEN_PAGES = 2  # секунди


async def main():
    print("\n" + "=" * 60)
    print("ЗАПУСК СИСТЕМИ ЗБОРУ ТА АНАЛІЗУ ДАНИХ")
    print("=" * 60 + "\n")

    scraper = RozetkaScraper()
    db = DBManager()

    for page_number in range(1, PAGES_TO_SCAN + 1):
        print(f"[INFO] Обробка сторінки №{page_number}...")

        html = await scraper.fetch_page_html(page_number)

        if not html:
            print(f"[ERROR] Не вдалося завантажити сторінку {page_number}.")
            await asyncio.sleep(DELAY_BETWEEN_PAGES)
            continue

        products = RozetkaParser.parse_products(html)

        if products:
            db.save_products(products)
            print(f"[INFO] Знайдено {len(products)} товарів на сторінці {page_number}.")
        else:
            print(f"[WARN] На сторінці {page_number} товарів не знайдено.")

        await asyncio.sleep(DELAY_BETWEEN_PAGES)

    print("\n[INFO] Побудова графіків та формування звітів...")
    visualizer = DataVisualizer()
    visualizer.create_all_charts()

    print("\n" + "=" * 60)
    print("РОБОТУ СИСТЕМИ ЗАВЕРШЕНО")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
