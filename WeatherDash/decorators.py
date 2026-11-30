"""
decorators.py
-------------
აქ არის დეკორატორები. დეკორატორი არის ფუნქცია, რომელიც სხვა ფუნქციას
"ახვევს" და მას დამატებით ქცევას ამატებს, თვითონ ფუნქციის კოდის შეცვლის გარეშე.

გვაქვს სამი დეკორატორი:
1. validate_city_name - ამოწმებს ქალაქის სახელს
2. retry              - ხელახლა ცდის, თუ ქსელის შეცდომა მოხდა
3. async_cache        - ინახავს შედეგს დროებით, რომ ერთსა და იმავე მოთხოვნას ორჯერ არ გავუგზავნოთ
"""

import asyncio
import functools
import time

from exceptions import NetworkError, ValidationError


def validate_city_name(func):
    """
    ამოწმებს ქალაქის სახელს ფუნქციის გაშვებამდე.
    დეკორირებული ფუნქცია უნდა იყოს ასეთი: async def f(self, city_name, ...)
    """

    # functools.wraps ინარჩუნებს თავდაპირველი ფუნქციის სახელს და აღწერას
    @functools.wraps(func)
    async def wrapper(self, city_name, *args, **kwargs):
        # სახელი უნდა იყოს ტექსტი
        if not isinstance(city_name, str):
            raise ValidationError("ქალაქის სახელი უნდა იყოს ტექსტი.")

        # ზედმეტ ცარიელ ადგილებს ვაშორებთ თავში და ბოლოში
        cleaned = city_name.strip()

        # ძალიან მოკლე სახელი არ გვინდა
        if len(cleaned) < 2:
            raise ValidationError("ქალაქის სახელი უნდა შეიცავდეს მინიმუმ 2 სიმბოლოს.")

        # ძალიან გრძელი სახელიც არასწორია
        if len(cleaned) > 100:
            raise ValidationError("ქალაქის სახელი ძალიან გრძელია (მაქსიმუმ 100 სიმბოლო).")

        # ქალაქის სახელში ციფრები არ უნდა იყოს
        if any(char.isdigit() for char in cleaned):
            raise ValidationError("ქალაქის სახელში ციფრები არ შეიძლება.")

        # ყველაფერი რიგზეა, ვუშვებთ ორიგინალ ფუნქციას გასუფთავებული სახელით
        return await func(self, cleaned, *args, **kwargs)

    return wrapper


def retry(attempts=3, delay=1.0, exceptions=(NetworkError,)):
    """
    თუ ფუნქცია შეცდომას დააგდებს, ვცდით თავიდან.
    attempts   - რამდენჯერ ვცადოთ სულ
    delay      - რამდენი წამი დაველოდოთ ცდებს შორის
    exceptions - რომელ შეცდომებზე გავიმეოროთ ცდა
    """

    # ეს გარე ფუნქცია იღებს პარამეტრებს, შიდა კი თვითონ დეკორატორია
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_error = None

            for attempt in range(1, attempts + 1):
                try:
                    # ვცდილობთ ფუნქციის გაშვებას
                    return await func(*args, **kwargs)
                except exceptions as error:
                    # შეცდომა მოხდა, ვიმახსოვრებთ მას
                    last_error = error

                    # თუ ეს ბოლო ცდა არ იყო, ვიცდით და თავიდან ვცდით
                    if attempt < attempts:
                        # asyncio.sleep არ ბლოკავს სხვა ამოცანებს (time.sleep დაბლოკავდა)
                        await asyncio.sleep(delay)

            # ყველა ცდა ჩავარდა, ბოლო შეცდომას ვაგდებთ
            raise last_error

        return wrapper

    return decorator


def async_cache(ttl_seconds=600):
    """
    ინახავს async ფუნქციის შედეგს ttl_seconds წამით.
    თუ იგივე არგუმენტებით ისევ გამოვიძახებთ, API-ს აღარ ვკითხულობთ,
    შენახულ პასუხს ვაბრუნებთ. ეს ზოგავს დროს.
    დეკორირებული ფუნქცია უნდა იყოს მეთოდი: async def f(self, ...)
    """

    def decorator(func):
        # ეს ლექსიკონი ინახავს შედეგებს: გასაღები -> (შენახვის დრო, მნიშვნელობა)
        cache = {}

        @functools.wraps(func)
        async def wrapper(self, *args, **kwargs):
            # გასაღებს ვაკეთებთ არგუმენტებისგან; lower() იმისთვის, რომ
            # "Tbilisi" და "tbilisi" ერთი და იგივე ჩანაწერი იყოს
            key = repr((args, sorted(kwargs.items()))).lower()
            now = time.monotonic()

            # თუ ჩანაწერი არსებობს და ვადა არ გასულა, ვაბრუნებთ მას
            if key in cache:
                saved_time, saved_value = cache[key]
                if now - saved_time < ttl_seconds:
                    return saved_value

            # სხვა შემთხვევაში ვუშვებთ რეალურ ფუნქციას
            value = await func(self, *args, **kwargs)

            # შედეგს ვინახავთ მომავალი გამოყენებისთვის
            cache[key] = (now, value)
            return value

        # საჭიროების შემთხვევაში ქეშის გასასუფთავებელი ფუნქცია
        wrapper.clear_cache = cache.clear
        return wrapper

    return decorator
