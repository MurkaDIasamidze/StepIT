"""
exceptions.py
-------------
აქ ვწერთ ჩვენს საკუთარ შეცდომებს (exception-ებს).
ყველა მათგანი მემკვიდრეობით იღებს WeatherAppError-ს,
ამიტომ main.py-ში ერთი `except WeatherAppError` დაიჭერს ყველა მათგანს.
"""


class WeatherAppError(Exception):
    """ჩვენი აპლიკაციის ყველა შეცდომის საერთო მშობელი კლასი."""


class ValidationError(WeatherAppError):
    """მომხმარებელმა არასწორი მონაცემი შეიყვანა (მაგ. ცარიელი ქალაქის სახელი)."""


class CityNotFoundError(WeatherAppError):
    """ქალაქი ვერ მოიძებნა გეოკოდინგის API-ში."""


class NetworkError(WeatherAppError):
    """ქსელის პრობლემა: ინტერნეტი არ არის, დრო გავიდა ან სერვერი მიუწვდომელია."""


class APIError(WeatherAppError):
    """API-მ დააბრუნა მოულოდნელი პასუხი ან შეცდომის სტატუსი."""


class StorageError(WeatherAppError):
    """JSON ფაილის წაკითხვის ან ჩაწერის პრობლემა."""
