# Rozetka Analyzer — Система збору та аналізу даних

Бакалаврський проєкт: автоматизована система збору, зберігання та візуального аналізу даних про мобільні телефони з сайту Rozetka.ua.

## Структура проєкту

```
rozetka_analyzer/
├── config.py              # Налаштування (URL, шлях до БД, User-Agent)
├── main.py                # Точка входу — запуск збору та аналізу
├── requirements.txt       # Залежності Python
│
├── core/
│   ├── scraper.py         # Завантаження HTML через Playwright
│   └── parser.py          # Парсинг HTML → список товарів
│
├── data/
│   ├── db_manager.py      # Збереження у SQLite, експорт у Excel
│   └── rozetka_data.db    # База даних (створюється автоматично)
│
├── analysis/
│   ├── statistics.py      # Зведений статистичний звіт
│   └── visualizer.py      # Генерація 7 аналітичних графіків
│
├── api/
│   └── app.py             # Flask-дашборд (порт 5000)
│
├── reports/               # Збережені графіки (.png)
│
└── tests/
    └── test_scraper.py    # Юніт-тести парсера
```

## Встановлення

```bash
pip install -r requirements.txt
playwright install chromium
```

## Запуск

### Збір даних та генерація графіків

```bash
python main.py
```

### Веб-дашборд

```bash
python api/app.py
# Відкрийте http://localhost:5000
```

### Тести

```bash
python -m pytest tests/
# або
python tests/test_scraper.py
```

## Що робить система

1. **Scraper** — відкриває браузер Playwright, завантажує N сторінок каталогу телефонів Rozetka, імітуючи поведінку реального користувача.
2. **Parser** — витягує з HTML назву, бренд, поточну ціну, стару ціну, відсоток знижки та кількість відгуків.
3. **DBManager** — зберігає дані у SQLite, видаляючи дублікати.
4. **Visualizer** — будує 7 графіків: boxplot цін, частку брендів, знижки, scatter ціна/відгуки, цінові сегменти, топ брендів, гістограму цін.
5. **Flask API** — дашборд із метриками та графіками у браузері.
