import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.parser import RozetkaParser, detect_brand


class TestDetectBrand(unittest.TestCase):
    """Юніт-тести функції detect_brand — обидва етапи розпізнавання."""

    def test_known_brand_from_dictionary(self):
        """Відомий бренд зі словника розпізнається точно."""
        self.assertEqual(detect_brand("Apple iPhone 15 Pro Max"), "APPLE")
        self.assertEqual(detect_brand("Samsung Galaxy S24 Ultra"), "SAMSUNG")
        self.assertEqual(detect_brand("Xiaomi Redmi Note 13"), "XIAOMI")

    def test_heuristic_first_word_extraction(self):
        """Якщо бренд не у словнику — береться перше змістовне слово назви."""
        self.assertEqual(detect_brand("Itel Vision 5G 128GB"), "ITEL")
        self.assertEqual(detect_brand("Oscal C80 Pro"), "OSCAL")

    def test_service_word_is_skipped(self):
        """Службове слово 'Смартфон' пропускається, далі береться бренд."""
        self.assertEqual(detect_brand("Смартфон Samsung Galaxy A55"), "SAMSUNG")
        self.assertEqual(detect_brand("Мобільний телефон Nokia 3310"), "NOKIA")

    def test_empty_name_returns_inshyi(self):
        """Порожня назва → 'ІНШИЙ'."""
        self.assertEqual(detect_brand(""), "ІНШИЙ")

    def test_unknown_brand_extracted_heuristically(self):
        """Невідомий бренд витягується евристично з першого слова."""
        result = detect_brand("Doogee S98 Pro Rugged Phone")
        self.assertEqual(result, "DOOGEE")


class TestRozetkaParser(unittest.TestCase):
    """Юніт-тести парсера HTML."""

    def test_correct_parsing(self):
        """Перевірка коректного вилучення всіх полів із валідного HTML."""
        html = """
        <rz-product-tile>
            <a class="tile-title">Apple iPhone 15 Pro Max</a>
            <div class="price">45 000 ₴</div>
            <div class="old-price">50 000 ₴</div>
            <div class="rating-block-content">120 відгуків</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)

        self.assertEqual(len(results), 1)
        product = results[0]
        self.assertEqual(product["brand"], "APPLE")
        self.assertEqual(product["price"], 45000)
        self.assertEqual(product["old_price"], 50000)
        self.assertEqual(product["discount_percent"], 10.0)
        self.assertEqual(product["reviews"], 120)

    def test_unknown_brand_parsed_heuristically(self):
        """Невідомий бренд розпізнається евристично, а не повертає 'ІНШИЙ'."""
        html = """
        <rz-product-tile>
            <a class="tile-title">Itel Vision 5G 128GB Black</a>
            <div class="price">5000 ₴</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["brand"], "ITEL")

    def test_service_word_skipped(self):
        """Службовий префікс 'Смартфон' не стає брендом."""
        html = """
        <rz-product-tile>
            <a class="tile-title">Смартфон Samsung Galaxy A55</a>
            <div class="price">18000 ₴</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)
        self.assertEqual(results[0]["brand"], "SAMSUNG")

    def test_missing_price_defaults_to_zero(self):
        """Якщо ціна відсутня — price дорівнює 0."""
        html = """
        <rz-product-tile>
            <div class="tile-title">Nokia 3310</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)
        self.assertEqual(results[0]["price"], 0)

    def test_discount_calculation(self):
        """(40000 - 30000) / 40000 * 100 = 25%."""
        html = """
        <rz-product-tile>
            <a class="tile-title">Samsung Galaxy S24</a>
            <div class="price">30000 ₴</div>
            <div class="old-price">40000 ₴</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)
        self.assertEqual(results[0]["discount_percent"], 25.0)

    def test_empty_html_returns_empty_list(self):
        """Порожній HTML повертає порожній список."""
        self.assertEqual(RozetkaParser.parse_products(""), [])

    def test_reviews_without_digits(self):
        """Текст без цифер у відгуках → reviews = 0."""
        html = """
        <rz-product-tile>
            <a class="tile-title">Xiaomi Redmi Note</a>
            <div class="rating-block-content">немає відгуків</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)
        self.assertEqual(results[0]["reviews"], 0)

    def test_multiple_products_parsed(self):
        """Кілька карток парсяться коректно."""
        html = """
        <rz-product-tile>
            <a class="tile-title">Samsung Galaxy A54</a>
            <div class="price">15000 ₴</div>
        </rz-product-tile>
        <rz-product-tile>
            <a class="tile-title">Xiaomi Redmi 13</a>
            <div class="price">8000 ₴</div>
        </rz-product-tile>
        """
        results = RozetkaParser.parse_products(html)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["brand"], "SAMSUNG")
        self.assertEqual(results[1]["brand"], "XIAOMI")


if __name__ == "__main__":
    unittest.main()
