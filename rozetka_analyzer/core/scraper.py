import asyncio
import random
import logging
from playwright.async_api import async_playwright
import config

logger = logging.getLogger(__name__)


class RozetkaScraper:
    """
    Завантажує HTML сторінок каталогу Rozetka через браузер Playwright.
    Імітує поведінку реального користувача для обходу базових захистів.
    """

    async def fetch_page_html(self, page_number: int = 1) -> "str | None":
        """
        Завантажує HTML вказаної сторінки каталогу.

        :param page_number: Номер сторінки пагінації.
        :return: HTML-рядок або None у разі помилки.
        """
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=config.HEADLESS)

            context = await browser.new_context(
                user_agent=config.USER_AGENT,
                viewport={"width": 1920, "height": 1080}
            )

            page = await context.new_page()

            # Приховуємо ознаки автоматизації
            await page.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )

            url = f"{config.BASE_URL}page={page_number}/"

            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)

                # Затримка + прокрутка для імітації живого користувача
                await asyncio.sleep(2)
                for _ in range(4):
                    await page.mouse.wheel(0, random.randint(500, 1200))
                    await asyncio.sleep(random.uniform(0.5, 1.2))

                # Очікуємо появи карток товарів
                try:
                    await page.wait_for_selector("rz-product-tile", timeout=15000)
                except Exception:
                    logger.warning("[SCRAPER] Картки товарів не знайдені або змінилась верстка.")

                return await page.content()

            except Exception as e:
                logger.error(f"[SCRAPER] Помилка завантаження сторінки {page_number}: {e}")
                return None

            finally:
                await browser.close()
