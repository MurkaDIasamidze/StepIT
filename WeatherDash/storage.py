"""
storage.py
----------
აქ არის JSON ფაილებთან მუშაობა (სერიალიზაცია / დესერიალიზაცია):
- JsonStorage     - საბაზო კლასი: ფაილის წაკითხვა და ჩაწერა
- CityStorage     - ქალაქების სიის შენახვა
- HistoryStorage  - ამინდის ისტორიის შენახვა

სერიალიზაცია   = Python ობიექტი -> JSON ტექსტი (ფაილში ჩასაწერად)
დესერიალიზაცია = JSON ტექსტი -> Python ობიექტი (ფაილიდან წასაკითხად)
"""

import json
import os
from pathlib import Path

from exceptions import StorageError, ValidationError
from models import City, WeatherRecord

# მონაცემების საქაღალდე: იქნება იმავე ადგილას, სადაც ეს ფაილია
DATA_DIR = Path(__file__).parent / "data"

# ისტორიაში მაქსიმუმ ამდენ ჩანაწერს ვინახავთ, რომ ფაილი არ გაიზარდოს
MAX_HISTORY_ITEMS = 200


class JsonStorage:
    """საბაზო კლასი JSON ფაილთან სამუშაოდ. შვილობილი კლასები ამას იყენებენ."""

    def __init__(self, file_path):
        # _file_path დაცული ატრიბუტია, გარედან პირდაპირ არ ვეხებით
        self._file_path = Path(file_path)

    def _read(self, default):
        """კითხულობს JSON ფაილს. თუ ფაილი არ არსებობს, აბრუნებს default-ს."""
        # პირველ გაშვებაზე ფაილი ჯერ არ იქნება, ეს ნორმალურია
        if not self._file_path.exists():
            return default

        try:
            with open(self._file_path, "r", encoding="utf-8") as file:
                return json.load(file)
        except json.JSONDecodeError:
            # ფაილი არსებობს, მაგრამ შიგთავსი არასწორი JSON-ია
            raise StorageError(
                f"ფაილი დაზიანებულია: {self._file_path}. "
                "წაშალე ეს ფაილი და პროგრამა ახალს შექმნის."
            )
        except OSError as error:
            raise StorageError(f"ფაილის წაკითხვა ვერ მოხერხდა ({self._file_path}): {error}")

    def _write(self, data):
        """წერს მონაცემებს JSON ფაილში უსაფრთხოდ."""
        try:
            # თუ data საქაღალდე არ არსებობს, ვქმნით
            self._file_path.parent.mkdir(parents=True, exist_ok=True)

            # ჯერ ვწერთ დროებით ფაილში, მერე ვანაცვლებთ ორიგინალს.
            # ასე შეცდომის შემთხვევაში ძველი ფაილი არ დაიკარგება.
            temp_path = self._file_path.with_suffix(".tmp")
            with open(temp_path, "w", encoding="utf-8") as file:
                # ensure_ascii=False იმიტომ, რომ ქართული ასოები ნორმალურად ჩაიწეროს
                json.dump(data, file, ensure_ascii=False, indent=2)
            os.replace(temp_path, self._file_path)
        except (OSError, TypeError) as error:
            raise StorageError(f"ფაილში ჩაწერა ვერ მოხერხდა ({self._file_path}): {error}")


class CityStorage(JsonStorage):
    """ქალაქების სიის მართვა (JsonStorage-ის მემკვიდრე)."""

    # ქალაქები, რომლებსაც პირველ გაშვებაზე ვამატებთ
    DEFAULT_CITIES = [
        City("თბილისი", "საქართველო", 41.7151, 44.8271),
        City("ბათუმი", "საქართველო", 41.6168, 41.6367),
        City("ქუთაისი", "საქართველო", 42.2679, 42.7080),
    ]

    def __init__(self, file_path=DATA_DIR / "cities.json"):
        super().__init__(file_path)

    def load_all(self):
        """აბრუნებს ყველა შენახულ ქალაქს City ობიექტების სახით."""
        # თუ ფაილი არ არსებობს, ვიყენებთ საწყის ქალაქებს და ვინახავთ
        if not self._file_path.exists():
            self.save_all(self.DEFAULT_CITIES)
            return list(self.DEFAULT_CITIES)

        raw_items = self._read(default=[])

        # JSON-ის ზედა დონე უნდა იყოს სია
        if not isinstance(raw_items, list):
            raise StorageError("ქალაქების ფაილის ფორმატი არასწორია (უნდა იყოს სია).")

        cities = []
        for item in raw_items:
            try:
                cities.append(City.from_dict(item))
            except ValidationError as error:
                # ერთი გაფუჭებული ჩანაწერი მთელ პროგრამას არ უნდა აფუჭებდეს
                print(f"  ! გამოტოვებულია არასწორი ქალაქის ჩანაწერი: {error}")
        return cities

    def save_all(self, cities):
        """ინახავს City ობიექტების სიას ფაილში."""
        self._write([city.to_dict() for city in cities])

    def add(self, city):
        """ამატებს ქალაქს, თუ ის უკვე არ არის სიაში."""
        cities = self.load_all()

        # დუბლიკატს ვამოწმებთ სახელით (დიდი/პატარა ასოების გარეშე)
        for existing in cities:
            if existing.name.lower() == city.name.lower():
                raise ValidationError(f"ქალაქი '{city.name}' უკვე არის სიაში.")

        cities.append(city)
        self.save_all(cities)

    def remove(self, index):
        """შლის ქალაქს ინდექსით (0-დან იწყება) და აბრუნებს წაშლილ ქალაქს."""
        cities = self.load_all()

        if not 0 <= index < len(cities):
            raise ValidationError("ასეთი ნომრის ქალაქი სიაში არ არის.")

        removed = cities.pop(index)
        self.save_all(cities)
        return removed


class HistoryStorage(JsonStorage):
    """ამინდის ისტორიის მართვა (JsonStorage-ის მემკვიდრე)."""

    def __init__(self, file_path=DATA_DIR / "history.json"):
        super().__init__(file_path)

    def load_all(self):
        """აბრუნებს ისტორიას WeatherRecord ობიექტების სახით (ძველიდან ახალისკენ)."""
        raw_items = self._read(default=[])

        if not isinstance(raw_items, list):
            raise StorageError("ისტორიის ფაილის ფორმატი არასწორია (უნდა იყოს სია).")

        records = []
        for item in raw_items:
            try:
                records.append(WeatherRecord.from_dict(item))
            except ValidationError as error:
                print(f"  ! გამოტოვებულია არასწორი ისტორიის ჩანაწერი: {error}")
        return records

    def add_many(self, new_records):
        """ამატებს ახალ ჩანაწერებს ისტორიის ბოლოში."""
        # ცარიელი სიის შემთხვევაში არაფერს ვაკეთებთ
        if not new_records:
            return

        records = self.load_all()
        records.extend(new_records)

        # ვტოვებთ მხოლოდ ბოლო MAX_HISTORY_ITEMS ჩანაწერს
        records = records[-MAX_HISTORY_ITEMS:]
        self._write([record.to_dict() for record in records])

    def clear(self):
        """ასუფთავებს მთელ ისტორიას."""
        self._write([])
