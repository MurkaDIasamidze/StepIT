# Asynchronous Weather Dashboard

კონსოლური აპლიკაცია, რომელიც Open-Meteo API-დან ასინქრონულად იღებს ამინდს.

## გაშვება

```bash
# 1. virtual environment-ის შექმნა
python -m venv venv

# 2. გააქტიურება
#    Windows:      venv\Scripts\activate
#    macOS/Linux:  source venv/bin/activate

# 3. ბიბლიოთეკების დაყენება
pip install -r requirements.txt

# 4. გაშვება
python main.py
```

## ფაილები

| ფაილი | დანიშნულება |
|---|---|
| `main.py` | მენიუ და მომხმარებელთან კომუნიკაცია |
| `models.py` | კლასები: `BaseModel`, `City`, `WeatherRecord` |
| `api_client.py` | async მოთხოვნები (`aiohttp`, `asyncio.gather`) |
| `storage.py` | JSON ფაილები: ქალაქები და ისტორია |
| `decorators.py` | `validate_city_name`, `retry`, `async_cache` |
| `exceptions.py` | საკუთარი შეცდომები |
| `display.py` | კონსოლში გამოტანა |

მონაცემები ინახება `data/` საქაღალდეში (`cities.json`, `history.json`), რომელიც პირველ გაშვებაზე თავისით შეიქმნება.
