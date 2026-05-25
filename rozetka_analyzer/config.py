import os

# URL каталогу мобільних телефонів Rozetka
BASE_URL = "https://rozetka.com.ua/ua/mobile-phones/c80003/"

# False — показувати браузер (корисно при відладці або обходженні капчі)
HEADLESS = False

# Шлях до бази даних SQLite
DB_PATH = os.path.join("data", "rozetka_data.db")

# User-Agent для імітації звичайного браузера
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)
