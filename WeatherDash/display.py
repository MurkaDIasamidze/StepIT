"""
display.py
----------
აქ არის კონსოლში ლამაზად გამოსატანი ფუნქციები.
ეს ფაილი მხოლოდ ბეჭდავს, არანაირ ლოგიკას არ შეიცავს.
"""

LINE = "=" * 78


def _cut(text, width):
    """თუ ტექსტი სვეტზე გრძელია, ვჭრით და ბოლოში '…' ვამატებთ."""
    text = str(text)
    return text if len(text) <= width else text[: width - 1] + "…"


def print_title(text):
    """ბეჭდავს სათაურს ჩარჩოში."""
    print()
    print(LINE)
    print(f"  {text}")
    print(LINE)


def print_menu(title, options):
    """ბეჭდავს მენიუს. options არის (ღილაკი, ტექსტი) წყვილების სია."""
    print_title(title)
    for key, text in options:
        print(f"  [{key}] {text}")
    print("-" * 78)


def print_weather_card(record):
    """ერთი ქალაქის ამინდს ბეჭდავს დიდი ბარათის სახით."""
    print()
    print(f"  {record.emoji}  {record.city_name}, {record.country}")
    print("  " + "-" * 40)
    print(f"  ტემპერატურა  : {record.temperature:.1f} °C")
    print(f"  ქარი         : {record.wind_speed:.1f} კმ/სთ")
    print(f"  მდგომარეობა  : {record.description}")
    print(f"  დაფიქსირდა   : {record.observed_at}")


def print_weather_table(records):
    """რამდენიმე ქალაქის ამინდს ბეჭდავს ცხრილის სახით."""
    # სვეტების სათაურები და სიგანეები
    headers = ("ქალაქი", "ქვეყანა", "ტემპ. °C", "ქარი კმ/სთ", "მდგომარეობა")
    widths = (16, 14, 9, 11, 26)

    # სათაურის ხაზი
    header_line = "  ".join(h.ljust(w) for h, w in zip(headers, widths))
    print()
    print("  " + header_line)
    print("  " + "-" * len(header_line))

    # თითო ჩანაწერი თითო ხაზზე
    for record in records:
        cells = (
            _cut(record.city_name, widths[0]),
            _cut(record.country, widths[1]),
            f"{record.temperature:.1f}",
            f"{record.wind_speed:.1f}",
            _cut(record.description, widths[4]),
        )
        print("  " + "  ".join(c.ljust(w) for c, w in zip(cells, widths)))


def print_errors(errors):
    """ბეჭდავს იმ ქალაქების შეცდომებს, რომლებისთვისაც ამინდი ვერ მივიღეთ."""
    if not errors:
        return

    print()
    print("  ვერ მივიღეთ ამინდი ამ ქალაქებისთვის:")
    for label, error in errors:
        print(f"    ✗ {label}: {error}")


def print_cities(cities):
    """ბეჭდავს ქალაქების სიას ნომრებით."""
    if not cities:
        print("\n  ქალაქების სია ცარიელია.")
        return

    print()
    for number, city in enumerate(cities, start=1):
        print(f"  {number:>2}. {city.name:<18} {city.country:<14} "
              f"({city.latitude:.2f}, {city.longitude:.2f})")


def print_history(records):
    """ბეჭდავს ისტორიას: ყველაზე ახალი ჩანაწერი პირველია."""
    if not records:
        print("\n  ისტორია ცარიელია.")
        return

    print()
    print(f"  {'შენახვის დრო':<20}  {'ქალაქი':<16}  {'ტემპ. °C':<9}  {'ქარი':<8}  მდგომარეობა")
    print("  " + "-" * 76)

    # reversed() გვაძლევს ახალიდან ძველისკენ რიგს
    for record in reversed(records):
        print(
            f"  {record.saved_at:<20}  {_cut(record.city_name, 16):<16}  "
            f"{record.temperature:<9.1f}  {record.wind_speed:<8.1f}  {record.description}"
        )
