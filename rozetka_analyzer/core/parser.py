import re
from bs4 import BeautifulSoup

# Пріоритетний список відомих брендів.
# Перевіряються першими — якщо збіг є, повертається одразу.
KNOWN_BRANDS = [
    "APPLE", "SAMSUNG", "XIAOMI", "NOKIA", "MOTOROLA",
    "OPPO", "VIVO", "REALME", "TECNO", "INFINIX",
    "GOOGLE", "ONEPLUS", "HUAWEI", "HONOR", "ASUS",
    "SONY", "LG", "ZTE", "ALCATEL", "BLACKVIEW",
    "DOOGEE", "ULEFONE", "OUKITEL", "CUBOT", "AGM",
]

# Службові слова, які зустрічаються на початку назви товару на Rozetka
# і не є назвою бренду. Якщо перше слово з цього списку — пропускаємо його.
SERVICE_WORDS = {
    "МОБІЛЬНИЙ", "СМАРТФОН", "ТЕЛЕФОН", "КНОПКОВИЙ",
    "ЗАХИЩЕНИЙ", "РОЗКЛАДНИЙ", "СЕНСОРНИЙ", "БЮДЖЕТНИЙ",
}


def extract_number(element) -> int:
    """
    Витягує перше ціле число з тексту HTML-елемента.
    Повертає 0, якщо елемент відсутній або число не знайдено.
    """
    if not element:
        return 0
    digits = re.sub(r"\D", "", element.get_text())
    return int(digits) if digits else 0


def detect_brand(product_name: str) -> str:
    """
    Визначає бренд товару за його назвою двоетапним методом:

    1. Пошук по словнику відомих брендів (KNOWN_BRANDS).
       Надійний і точний — покриває більшість товарів.

    2. Якщо словник не дав результату — евристика першого слова:
       на Rozetka назва товару, як правило, починається з бренду
       (після можливого службового слова типу "Смартфон").
       Перше слово, яке не є службовим і складається лише з літер — бренд.

    Повертає 'ІНШИЙ' тільки якщо обидва методи не дали результату
    (наприклад, назва порожня або складається виключно з цифр/символів).
    """
    if not product_name or product_name.strip() == "":
        return "ІНШИЙ"

    name_upper = product_name.upper().strip()

    # Етап 1: пошук по відомому словнику
    for brand in KNOWN_BRANDS:
        if brand in name_upper:
            return brand

    # Етап 2: евристика — витягуємо перше змістовне слово з назви
    words = name_upper.split()
    for word in words:
        # Залишаємо тільки букви (прибираємо лапки, дефіси на початку тощо)
        clean_word = re.sub(r"[^А-ЯЁЇІЄA-Z]", "", word)

        # Слово має бути осмисленим: мінімум 2 літери і не службовим
        if len(clean_word) >= 2 and clean_word not in SERVICE_WORDS:
            return clean_word

    return "ІНШИЙ"


def calculate_discount(current_price: int, old_price: int) -> float:
    """
    Розраховує відсоток знижки між старою та поточною ціною.
    """
    if old_price > current_price and old_price > 0:
        return round((old_price - current_price) / old_price * 100, 1)
    return 0.0


class RozetkaParser:
    """
    Парсить HTML сторінки Rozetka та повертає список структурованих товарів.
    """

    @staticmethod
    def parse_products(html: str) -> list:
        """
        Приймає HTML-рядок і повертає список словників із даними товарів.
        """
        if not html:
            return []

        soup = BeautifulSoup(html, "html.parser")
        product_elements = soup.find_all("rz-product-tile")
        print(f"[PARSER] Знайдено карток товарів: {len(product_elements)}")

        products = []

        for element in product_elements:
            try:
                # Назва товару — перевіряємо кілька можливих селекторів
                title_element = (
                    element.select_one(".tile-title")
                    or element.select_one("a.goods-tile__heading")
                    or element.select_one("div.tile-title")
                )
                title = title_element.get_text(strip=True) if title_element else ""

                # Ціни
                current_price = (
                    extract_number(element.select_one(".price"))
                    or extract_number(element.select_one(".goods-tile__price-value"))
                )
                old_price = extract_number(element.select_one(".old-price")) or current_price

                # Відгуки
                reviews_element = (
                    element.select_one(".rating-block-content")
                    or element.select_one(".goods-tile__reviews-link")
                )

                products.append({
                    "title": title,
                    "brand": detect_brand(title),
                    "price": current_price,
                    "old_price": old_price,
                    "discount_percent": calculate_discount(current_price, old_price),
                    "reviews": extract_number(reviews_element),
                })

            except Exception as e:
                print(f"[PARSER] Помилка обробки картки товару: {e}")

        return products
