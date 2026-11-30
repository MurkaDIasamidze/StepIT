"""
api_client.py
-------------
აქ არის Open-Meteo API-სთან ასინქრონული მუშაობა (aiohttp-ით).

ასინქრონულობის იდეა: როცა ერთ მოთხოვნას პასუხს ველოდებით, პროგრამა
არ "იყინება", ამ დროს სხვა მოთხოვნებსაც ვაგზავნით. ამიტომ 5 ქალაქის ამინდს
ვიღებთ დაახლოებით ისეთივე დროში, როგორშიც ერთისას.

გამოყენების მაგალითი:
    async with WeatherClient() as client:
        record = await client.get_weather(city)
"""

import asyncio

import aiohttp

from decorators import async_cache, retry, validate_city_name
from exceptions import APIError, CityNotFoundError, NetworkError
from models import City, WeatherRecord

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# ერთდროულად მაქსიმუმ ამდენ მოთხოვნას ვგზავნით (სერვერს არ ვტვირთავთ)
MAX_PARALLEL_REQUESTS = 5


class WeatherClient:
    """ასინქრონული კლიენტი ამინდისა და ქალაქის მოსაძებნად."""

    def __init__(self, timeout_seconds=10):
        # ყველა მოთხოვნას მაქსიმუმ ამდენი წამი ეძლევა
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        # სესია ჯერ არ არის გახსნილი; ვხსნით __aenter__-ში
        self._session = None

    # ---------- async with-ის მხარდაჭერა ----------
    async def __aenter__(self):
        """გაეშვება `async with`-ის დაწყებისას: ვხსნით HTTP სესიას."""
        self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        """გაეშვება `async with`-ის ბოლოს: სესიას ყოველთვის ვხურავთ."""
        if self._session is not None:
            await self._session.close()
            self._session = None

    # ---------- დაბალი დონის მოთხოვნა ----------
    @retry(attempts=3, delay=1.0)
    async def _get_json(self, url, params):
        """
        აგზავნის GET მოთხოვნას და აბრუნებს JSON-ს.
        @retry იმეორებს მოთხოვნას, თუ NetworkError მოხდა.
        """
        # თუ კლიენტი `async with`-ის გარეშე გამოიყენეს, ვაცნობებთ
        if self._session is None:
            raise APIError("კლიენტი არ არის გახსნილი. გამოიყენე `async with WeatherClient()`.")

        try:
            async with self._session.get(url, params=params) as response:
                # 5xx ნიშნავს სერვერის პრობლემას, ვცდით ხელახლა
                if response.status >= 500:
                    raise NetworkError(f"სერვერი დროებით მიუწვდომელია (კოდი {response.status}).")

                # სხვა არა-წარმატებული სტატუსი (მაგ. 400, 429) გამეორებას არ ეხმარება
                if response.status != 200:
                    raise APIError(f"API-მ დააბრუნა შეცდომა (კოდი {response.status}).")

                return await response.json()

        except asyncio.TimeoutError:
            raise NetworkError("მოთხოვნას ძალიან დიდი დრო დასჭირდა (timeout).")
        except aiohttp.ClientError as error:
            # აქ შედის ყველა ქსელური პრობლემა: ინტერნეტი არ არის, DNS და ა.შ.
            raise NetworkError(f"ქსელის შეცდომა: {error}")
        except ValueError:
            # პასუხი JSON არ აღმოჩნდა
            raise APIError("API-მ დააბრუნა არასწორი (არა-JSON) პასუხი.")

    # ---------- ქალაქის პოვნა ----------
    @async_cache(ttl_seconds=3600)
    @validate_city_name
    async def find_city(self, city_name):
        """
        ქალაქის სახელიდან პოულობს კოორდინატებს გეოკოდინგის API-ით.
        დეკორატორების რიგი (ზემოდან ქვემოთ): ქეში -> ვალიდაცია -> ფუნქცია.
        """
        params = {"name": city_name, "count": 1, "language": "ka"}
        data = await self._get_json(GEOCODING_URL, params)

        # თუ ქალაქი ვერ მოიძებნა, API-ს პასუხში "results" არ იქნება
        results = data.get("results") if isinstance(data, dict) else None
        if not results:
            raise CityNotFoundError(f"ქალაქი '{city_name}' ვერ მოიძებნა.")

        first = results[0]
        try:
            return City(
                name=first["name"],
                country=first.get("country", "-"),
                latitude=first["latitude"],
                longitude=first["longitude"],
            )
        except KeyError as error:
            raise APIError(f"გეოკოდინგის პასუხში აკლია ველი: {error}")

    # ---------- ამინდის მიღება ----------
    async def get_weather(self, city):
        """იღებს მიმდინარე ამინდს City ობიექტისთვის და აბრუნებს WeatherRecord-ს."""
        params = {
            "latitude": city.latitude,
            "longitude": city.longitude,
            "current": "temperature_2m,wind_speed_10m,weather_code",
        }
        data = await self._get_json(FORECAST_URL, params)

        # "current" ბლოკში არის ჩვენთვის საჭირო მონაცემები
        current = data.get("current") if isinstance(data, dict) else None
        if not current:
            raise APIError(f"'{city.name}'-ის ამინდის პასუხი ცარიელია.")

        try:
            return WeatherRecord(
                city_name=city.name,
                country=city.country,
                temperature=current["temperature_2m"],
                wind_speed=current["wind_speed_10m"],
                weather_code=current["weather_code"],
                observed_at=current.get("time", "-"),
            )
        except KeyError as error:
            raise APIError(f"ამინდის პასუხში აკლია ველი: {error}")

    async def _weather_for_name(self, city_name):
        """ჯერ პოულობს ქალაქს სახელით, მერე იღებს მის ამინდს."""
        city = await self.find_city(city_name)
        return await self.get_weather(city)

    # ---------- პარალელური მიღება ----------
    async def get_weather_for_cities(self, cities):
        """ბევრი City ობიექტის ამინდს იღებს პარალელურად."""
        coroutines = [self.get_weather(city) for city in cities]
        labels = [city.name for city in cities]
        return await self._run_parallel(labels, coroutines)

    async def get_weather_for_names(self, city_names):
        """ბევრი ქალაქის ამინდს იღებს სახელებით, პარალელურად."""
        coroutines = [self._weather_for_name(name) for name in city_names]
        return await self._run_parallel(list(city_names), coroutines)

    async def _run_parallel(self, labels, coroutines):
        """
        უშვებს ყველა coroutine-ს ერთდროულად (asyncio.gather).
        აბრუნებს ორ სიას: (წარმატებული ჩანაწერები, შეცდომები).
        ერთი ქალაქის შეცდომა სხვების შედეგს არ აფუჭებს.
        """
        # Semaphore ზღუდავს, რამდენი მოთხოვნა სრულდება ერთდროულად
        semaphore = asyncio.Semaphore(MAX_PARALLEL_REQUESTS)

        async def limited(coroutine):
            async with semaphore:
                return await coroutine

        # return_exceptions=True ნიშნავს: შეცდომას არ ვაგდებთ, შედეგების სიაში ვდებთ
        results = await asyncio.gather(
            *(limited(coroutine) for coroutine in coroutines),
            return_exceptions=True,
        )

        records = []
        errors = []

        # labels და results ერთი და იმავე რიგითობისაა
        for label, result in zip(labels, results):
            if isinstance(result, WeatherRecord):
                records.append(result)
            else:
                # ეს შეცდომაა; ვინახავთ ქალაქის სახელთან ერთად
                errors.append((label, result))

        return records, errors
