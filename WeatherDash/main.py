"""
main.py
-------
პროგრამის შესასვლელი წერტილი: მენიუ და მომხმარებელთან კომუნიკაცია.
გაშვება:  python main.py

ლოგიკა სხვა ფაილებშია:
- api_client.py - ინტერნეტთან მუშაობა (async)
- storage.py    - JSON ფაილები
- models.py     - კლასები
- display.py    - კონსოლში გამოტანა
"""

import asyncio
import sys
import time

import display
from api_client import WeatherClient
from exceptions import ValidationError, WeatherAppError
from storage import CityStorage, HistoryStorage

# ერთდროულად მაქსიმუმ ამდენი ქალაქის შეყვანა შეიძლება ხელით
MAX_MANUAL_CITIES = 10

# ისტორიის ნახვისას რამდენ ბოლო ჩანაწერს ვაჩვენებთ
HISTORY_VIEW_LIMIT = 20


def ask(prompt):
    """ითხოვს ტექსტს მომხმარებლისგან და აბრუნებს გასუფთავებულს."""
    return input(prompt).strip()


class WeatherApp:
    """მთავარი აპლიკაციის კლასი: ყველა მენიუს მოქმედება აქ არის."""

    def __init__(self):
        # ორი საცავი: ქალაქებისთვის და ისტორიისთვის
        self._city_storage = CityStorage()
        self._history_storage = HistoryStorage()

    # ---------- async დამხმარე მეთოდები ----------
    # თითოეული მათგანი თავისი კლიენტით მუშაობს და ბოლოს ავტომატურად ხურავს სესიას

    async def _fetch_by_names(self, names):
        async with WeatherClient() as client:
            return await client.get_weather_for_names(names)

    async def _fetch_by_cities(self, cities):
        async with WeatherClient() as client:
            return await client.get_weather_for_cities(cities)

    async def _find_city(self, name):
        async with WeatherClient() as client:
            return await client.find_city(name)

    # ---------- შედეგების ჩვენება და შენახვა ----------
    def _show_and_save(self, records, errors, seconds):
        """აჩვენებს მიღებულ ამინდს, შეცდომებს და წარმატებულებს ინახავს ისტორიაში."""
        if len(records) == 1:
            # ერთი ქალაქისთვის ლამაზი ბარათი
            display.print_weather_card(records[0])
        elif records:
            # რამდენიმესთვის ცხრილი
            display.print_weather_table(records)

        display.print_errors(errors)

        if records:
            self._history_storage.add_many(records)
            print(f"\n  ✓ მიღებულია {len(records)} ქალაქის ამინდი {seconds:.2f} წამში "
                  "და შენახულია ისტორიაში.")

    # ---------- მენიუს მოქმედებები ----------
    def single_city(self):
        """1. ერთი ქალაქის ამინდი სახელით."""
        name = ask("\n  შეიყვანე ქალაქის სახელი (მაგ. Tbilisi ან თბილისი): ")

        start = time.perf_counter()
        records, errors = asyncio.run(self._fetch_by_names([name]))
        seconds = time.perf_counter() - start

        self._show_and_save(records, errors, seconds)

    def saved_cities(self):
        """2. ჩემი ქალაქების სიის ამინდი პარალელურად."""
        cities = self._city_storage.load_all()
        if not cities:
            print("\n  ქალაქების სია ცარიელია. ჯერ დაამატე ქალაქი (მენიუ 4).")
            return

        print(f"\n  ვიღებ {len(cities)} ქალაქის ამინდს ერთდროულად...")

        start = time.perf_counter()
        records, errors = asyncio.run(self._fetch_by_cities(cities))
        seconds = time.perf_counter() - start

        self._show_and_save(records, errors, seconds)

    def many_cities(self):
        """3. ხელით ჩაწერილი რამდენიმე ქალაქი, მძიმით გამოყოფილი."""
        text = ask("\n  ჩაწერე ქალაქები მძიმით გამოყოფილი (მაგ. Tbilisi, Paris, Tokyo): ")

        # ვყოფთ მძიმით, ვასუფთავებთ და ცარიელებს ვაგდებთ
        names = [part.strip() for part in text.split(",") if part.strip()]

        # დუბლიკატებს ვაშორებთ (დიდი/პატარა ასოების გარეშე), რიგი რჩება
        unique_names = []
        for name in names:
            if name.lower() not in [n.lower() for n in unique_names]:
                unique_names.append(name)

        if not unique_names:
            raise ValidationError("არც ერთი ქალაქი არ შეგიყვანია.")

        if len(unique_names) > MAX_MANUAL_CITIES:
            raise ValidationError(f"ერთდროულად მაქსიმუმ {MAX_MANUAL_CITIES} ქალაქის შეყვანა შეიძლება.")

        print(f"\n  ვიღებ {len(unique_names)} ქალაქის ამინდს ერთდროულად...")

        start = time.perf_counter()
        records, errors = asyncio.run(self._fetch_by_names(unique_names))
        seconds = time.perf_counter() - start

        self._show_and_save(records, errors, seconds)

    def manage_cities(self):
        """4. ქალაქების სიის მართვის ქვემენიუ."""
        while True:
            display.print_menu("ქალაქების სია", [
                ("1", "სიის ნახვა"),
                ("2", "ქალაქის დამატება"),
                ("3", "ქალაქის წაშლა"),
                ("0", "უკან"),
            ])
            choice = ask("  აირჩიე: ")

            try:
                if choice == "1":
                    display.print_cities(self._city_storage.load_all())
                elif choice == "2":
                    self._add_city()
                elif choice == "3":
                    self._remove_city()
                elif choice == "0":
                    return
                else:
                    print("\n  არასწორი არჩევანი, სცადე თავიდან.")
            except WeatherAppError as error:
                # ქვემენიუში შეცდომა მენიუს არ ხურავს
                print(f"\n  ✗ შეცდომა: {error}")

    def _add_city(self):
        """ამატებს ქალაქს: ჯერ ვამოწმებთ, რომ ის რეალურად არსებობს."""
        name = ask("\n  შეიყვანე ახალი ქალაქის სახელი: ")

        # გეოკოდინგით ვპოულობთ ქალაქს და კოორდინატებს
        city = asyncio.run(self._find_city(name))

        self._city_storage.add(city)
        print(f"\n  ✓ დაემატა: {city.name} ({city.country})")

    def _remove_city(self):
        """შლის ქალაქს სიიდან ნომრით."""
        cities = self._city_storage.load_all()
        if not cities:
            print("\n  ქალაქების სია ცარიელია.")
            return

        display.print_cities(cities)
        text = ask("\n  რომელი ნომრის წაშლა გინდა? ")

        # ვამოწმებთ, რომ ნომერი მთელი რიცხვია
        if not text.isdigit():
            raise ValidationError("ჩაწერე ნომერი ციფრებით.")

        # მომხმარებელი 1-დან ითვლის, სია 0-დან, ამიტომ 1-ს ვაკლებთ
        removed = self._city_storage.remove(int(text) - 1)
        print(f"\n  ✓ წაიშალა: {removed.name}")

    def show_history(self):
        """5. წარსული ჩანაწერების ნახვა."""
        records = self._history_storage.load_all()
        print(f"\n  სულ ისტორიაში: {len(records)} ჩანაწერი "
              f"(ვაჩვენებ ბოლო {HISTORY_VIEW_LIMIT}-ს)")
        display.print_history(records[-HISTORY_VIEW_LIMIT:])

    def clear_history(self):
        """6. ისტორიის გასუფთავება დადასტურებით."""
        answer = ask("\n  ნამდვილად გინდა მთელი ისტორიის წაშლა? (კი/არა): ").lower()

        if answer in ("კი", "yes", "y"):
            self._history_storage.clear()
            print("\n  ✓ ისტორია გასუფთავდა.")
        else:
            print("\n  გაუქმდა.")

    # ---------- მთავარი ციკლი ----------
    def run(self):
        """აჩვენებს მთავარ მენიუს, სანამ მომხმარებელი არ გავა."""
        # მენიუს ღილაკი -> შესაბამისი მეთოდი
        actions = {
            "1": self.single_city,
            "2": self.saved_cities,
            "3": self.many_cities,
            "4": self.manage_cities,
            "5": self.show_history,
            "6": self.clear_history,
        }

        while True:
            display.print_menu("🌦️  ასინქრონული ამინდის დაშბორდი", [
                ("1", "ამინდი ერთი ქალაქისთვის"),
                ("2", "ამინდი ჩემი ქალაქების სიისთვის (პარალელურად)"),
                ("3", "ამინდი რამდენიმე ქალაქისთვის ერთდროულად"),
                ("4", "ქალაქების სიის მართვა (დამატება / წაშლა)"),
                ("5", "ამინდის ისტორიის ნახვა"),
                ("6", "ისტორიის გასუფთავება"),
                ("0", "გასვლა"),
            ])

            try:
                choice = ask("  აირჩიე: ")

                if choice == "0":
                    print("\n  ნახვამდის!")
                    return

                action = actions.get(choice)
                if action is None:
                    print("\n  არასწორი არჩევანი, სცადე თავიდან.")
                    continue

                action()

            except WeatherAppError as error:
                # ჩვენი შეცდომები: ვაჩვენებთ გასაგებ შეტყობინებას
                print(f"\n  ✗ შეცდომა: {error}")
            except (KeyboardInterrupt, EOFError):
                # Ctrl+C ან Ctrl+D: ლამაზად გამოვდივართ
                print("\n\n  პროგრამა შეწყდა. ნახვამდის!")
                return
            except Exception as error:
                # ნებისმიერი სხვა მოულოდნელი შეცდომა პროგრამას არ ჩამოაგდებს
                print(f"\n  ✗ მოულოდნელი შეცდომა: {error}")


def main():
    """პროგრამის დაწყება."""
    # Windows-ზე ქართული ასოების სწორად საჩვენებლად UTF-8-ს ვრთავთ
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

    WeatherApp().run()


# ეს ხაზი ნიშნავს: main() გაეშვას მხოლოდ მაშინ, როცა ფაილს პირდაპირ ვუშვებთ
if __name__ == "__main__":
    main()
