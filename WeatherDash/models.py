"""
models.py
---------
აქ არის აპლიკაციის მონაცემთა მოდელები (კლასები):
- BaseModel      - აბსტრაქტული მშობელი კლასი
- City           - ქალაქი კოორდინატებით
- WeatherRecord  - ამინდის ერთი ჩანაწერი

OOP ცნებები, რომლებსაც აქ ვიყენებთ:
- მემკვიდრეობა:   City და WeatherRecord იღებენ BaseModel-ს
- encapsulation:  ატრიბუტები დაცულია (_name და ა.შ.), წვდომა property-ებით
- ვალიდაცია:      setter-ებში ვამოწმებთ მნიშვნელობებს
"""

from abc import ABC, abstractmethod
from datetime import datetime

from exceptions import ValidationError

# Open-Meteo-ს weather_code -> (აღწერა ქართულად, ემოჯი)
WEATHER_CODES = {
    0: ("მოწმენდილი ცა", "☀️"),
    1: ("ძირითადად მოწმენდილი", "🌤️"),
    2: ("ნაწილობრივ მოღრუბლული", "⛅"),
    3: ("ღრუბლიანი", "☁️"),
    45: ("ნისლი", "🌫️"),
    48: ("ჭირხლიანი ნისლი", "🌫️"),
    51: ("სუსტი ცვარ-წვიმა", "🌦️"),
    53: ("ცვარ-წვიმა", "🌦️"),
    55: ("ძლიერი ცვარ-წვიმა", "🌦️"),
    56: ("ყინულოვანი ცვარ-წვიმა", "🌧️"),
    57: ("ძლიერი ყინულოვანი ცვარ-წვიმა", "🌧️"),
    61: ("სუსტი წვიმა", "🌦️"),
    63: ("წვიმა", "🌧️"),
    65: ("ძლიერი წვიმა", "🌧️"),
    66: ("ყინულოვანი წვიმა", "🌧️"),
    67: ("ძლიერი ყინულოვანი წვიმა", "🌧️"),
    71: ("სუსტი თოვლი", "🌨️"),
    73: ("თოვლი", "❄️"),
    75: ("ძლიერი თოვლი", "❄️"),
    77: ("თოვლის მარცვლები", "❄️"),
    80: ("სუსტი კოკისპირული", "🌦️"),
    81: ("კოკისპირული წვიმა", "🌧️"),
    82: ("ძლიერი კოკისპირული", "⛈️"),
    85: ("თოვლის კოკისპირული", "🌨️"),
    86: ("ძლიერი თოვლის კოკისპირული", "🌨️"),
    95: ("ჭექა-ქუხილი", "⛈️"),
    96: ("ჭექა-ქუხილი სეტყვით", "⛈️"),
    99: ("ძლიერი ჭექა-ქუხილი სეტყვით", "⛈️"),
}


def _to_float(value, field_name):
    """ეხმარება setter-ებს: რიცხვად გადაყავს მნიშვნელობა ან ვალიდაციის შეცდომას აგდებს."""
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field_name}' უნდა იყოს რიცხვი, მიღებულია: {value!r}")


def _check_text(value, field_name):
    """ამოწმებს, რომ მნიშვნელობა არის არაცარიელი ტექსტი."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field_name}' უნდა იყოს არაცარიელი ტექსტი.")
    return value.strip()


class BaseModel(ABC):
    """
    აბსტრაქტული მშობელი კლასი.
    ABC ნიშნავს, რომ ამ კლასის უშუალოდ შექმნა არ შეიძლება,
    მხოლოდ მისი შვილობილი კლასების, რომლებიც ქვემოთ მოცემულ მეთოდებს დაწერენ.
    """

    @abstractmethod
    def to_dict(self):
        """ობიექტს გადააქცევს ლექსიკონად (JSON-ში შესანახად)."""

    @classmethod
    @abstractmethod
    def from_dict(cls, data):
        """ლექსიკონიდან ქმნის ობიექტს (JSON-დან წასაკითხად)."""


class City(BaseModel):
    """ქალაქი: სახელი, ქვეყანა და კოორდინატები."""

    def __init__(self, name, country, latitude, longitude):
        # აქ ვუყენებთ მნიშვნელობებს property setter-ების გავლით,
        # ამიტომ ვალიდაცია ავტომატურად სრულდება
        self.name = name
        self.country = country
        self.latitude = latitude
        self.longitude = longitude

    # ---------- სახელი ----------
    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = _check_text(value, "ქალაქის სახელი")

    # ---------- ქვეყანა ----------
    @property
    def country(self):
        return self._country

    @country.setter
    def country(self, value):
        # ქვეყანა არ არის სავალდებულო, ცარიელის შემთხვევაში ვწერთ "-"
        self._country = value.strip() if isinstance(value, str) and value.strip() else "-"

    # ---------- განედი ----------
    @property
    def latitude(self):
        return self._latitude

    @latitude.setter
    def latitude(self, value):
        number = _to_float(value, "განედი")
        # განედი უნდა იყოს -90-დან 90-მდე
        if not -90 <= number <= 90:
            raise ValidationError("განედი უნდა იყოს -90-დან 90-მდე.")
        self._latitude = number

    # ---------- გრძედი ----------
    @property
    def longitude(self):
        return self._longitude

    @longitude.setter
    def longitude(self, value):
        number = _to_float(value, "გრძედი")
        # გრძედი უნდა იყოს -180-დან 180-მდე
        if not -180 <= number <= 180:
            raise ValidationError("გრძედი უნდა იყოს -180-დან 180-მდე.")
        self._longitude = number

    def to_dict(self):
        return {
            "name": self._name,
            "country": self._country,
            "latitude": self._latitude,
            "longitude": self._longitude,
        }

    @classmethod
    def from_dict(cls, data):
        try:
            return cls(
                name=data["name"],
                country=data.get("country", "-"),
                latitude=data["latitude"],
                longitude=data["longitude"],
            )
        except KeyError as error:
            raise ValidationError(f"ქალაქის ჩანაწერში აკლია ველი: {error}")
        except AttributeError:
            raise ValidationError("ქალაქის ჩანაწერი უნდა იყოს ობიექტი (ლექსიკონი).")

    def __str__(self):
        return f"{self._name} ({self._country})"


class WeatherRecord(BaseModel):
    """ამინდის ერთი ჩანაწერი კონკრეტული ქალაქისთვის."""

    def __init__(self, city_name, country, temperature, wind_speed,
                 weather_code, observed_at, saved_at=None):
        self.city_name = city_name
        self.country = country
        self.temperature = temperature
        self.wind_speed = wind_speed
        self.weather_code = weather_code
        # დრო, რომელიც API-მ დააბრუნა (მაგ. "2025-06-17T12:00")
        self._observed_at = str(observed_at)
        # დრო, როცა ჩვენ შევინახეთ ჩანაწერი; თუ არ მოგვცეს, ახლანდელს ვიყენებთ
        self._saved_at = saved_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ---------- ქალაქის სახელი ----------
    @property
    def city_name(self):
        return self._city_name

    @city_name.setter
    def city_name(self, value):
        self._city_name = _check_text(value, "ქალაქის სახელი")

    # ---------- ქვეყანა ----------
    @property
    def country(self):
        return self._country

    @country.setter
    def country(self, value):
        self._country = value.strip() if isinstance(value, str) and value.strip() else "-"

    # ---------- ტემპერატურა ----------
    @property
    def temperature(self):
        return self._temperature

    @temperature.setter
    def temperature(self, value):
        self._temperature = _to_float(value, "ტემპერატურა")

    # ---------- ქარის სიჩქარე ----------
    @property
    def wind_speed(self):
        return self._wind_speed

    @wind_speed.setter
    def wind_speed(self, value):
        number = _to_float(value, "ქარის სიჩქარე")
        # ქარის სიჩქარე უარყოფითი ვერ იქნება
        if number < 0:
            raise ValidationError("ქარის სიჩქარე არ შეიძლება იყოს უარყოფითი.")
        self._wind_speed = number

    # ---------- ამინდის კოდი ----------
    @property
    def weather_code(self):
        return self._weather_code

    @weather_code.setter
    def weather_code(self, value):
        try:
            self._weather_code = int(value)
        except (TypeError, ValueError):
            raise ValidationError(f"ამინდის კოდი უნდა იყოს მთელი რიცხვი, მიღებულია: {value!r}")

    # ---------- მხოლოდ წასაკითხი თვისებები ----------
    @property
    def observed_at(self):
        return self._observed_at

    @property
    def saved_at(self):
        return self._saved_at

    @property
    def description(self):
        """კოდის ქართული აღწერა; უცნობი კოდისთვის ვწერთ 'უცნობი'."""
        return WEATHER_CODES.get(self._weather_code, ("უცნობი მდგომარეობა", "❔"))[0]

    @property
    def emoji(self):
        """კოდის შესაბამისი ემოჯი."""
        return WEATHER_CODES.get(self._weather_code, ("უცნობი მდგომარეობა", "❔"))[1]

    def to_dict(self):
        return {
            "city_name": self._city_name,
            "country": self._country,
            "temperature": self._temperature,
            "wind_speed": self._wind_speed,
            "weather_code": self._weather_code,
            "observed_at": self._observed_at,
            "saved_at": self._saved_at,
        }

    @classmethod
    def from_dict(cls, data):
        try:
            return cls(
                city_name=data["city_name"],
                country=data.get("country", "-"),
                temperature=data["temperature"],
                wind_speed=data["wind_speed"],
                weather_code=data["weather_code"],
                observed_at=data.get("observed_at", "-"),
                saved_at=data.get("saved_at"),
            )
        except KeyError as error:
            raise ValidationError(f"ამინდის ჩანაწერში აკლია ველი: {error}")
        except AttributeError:
            raise ValidationError("ამინდის ჩანაწერი უნდა იყოს ობიექტი (ლექსიკონი).")
