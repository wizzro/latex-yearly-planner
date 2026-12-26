from typing import Callable
import json
import re
from sys import argv
from glob import glob

language = argv[1].lower()
TRANSLATION_FOLDER = "translations/"
file = f"{TRANSLATION_FOLDER}{language}.json"

if file in glob(f"{TRANSLATION_FOLDER}*.json"):
    with open(file, "r") as f:
        translation = json.load(f)
else:
    raise ValueError("Requested translation is not currently supported.\nThe program will now exit.")


if any(not word.isascii() for word in translation.values()):
    print("unicode found")
    font_edit = r""
else:
    font_edit = ""
print(f"Translating pdf to {language}")

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAYS_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEK = ["Week"]
NOTES = ["Notes"]
NOTE = ["Note"]
NOTES_INDEX = ["Notes Index"]
ALL_NOTES = ["All notes"]
SCHEDULE = ["Schedule"]
PRIORITIES = ["Top priorities"]
MORE = ["More"]
REFLECT = ["Reflect"]
PHRASES = ["Things I'm grateful for", "The best thing that happened today", "Daily log"]
# Optional keys: languages that do not define them keep the English text.
NAVIGATION = ["Calendar", "Q1", "Q2", "Q3", "Q4", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
INDEX_TITLE = "Index Notes"
WEEK_INITIAL = "W"
WEEKLY_DAY_FORMAT = "Weekly day format"
PAGES = ["annual", "quarterly", "monthly", "weekly", "daily", "daily_reflect", "daily_notes", "notes_indexed"]

def handle_all() -> None:
    handle_annual()
    handle_quarterly()
    handle_monthly()
    handle_weekly()
    handle_daily()
    handle_daily_reflect()
    handle_daily_notes()
    handle_notes_indexed()
    if WEEK_INITIAL in translation:
        handle_navigation()
    if WEEKLY_DAY_FORMAT in translation:
        handle_weekly_day_format()

def add_identifier(keys: list[str], func: Callable[[str], str] = lambda x: x, dictionary: dict[str, str] = translation) -> dict[str, str]:
    return {func(key): func(dictionary.get(key)) for key in keys}

def handle_annual() -> None:
    with open("out/annual.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "{" + x + "}}")
    replace |= add_identifier(NOTES, lambda x: "{" + x + "}")
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/annual.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_quarterly() -> None:
    with open("out/quarterly.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "{" + x + "}}")
    replace |= add_identifier(NOTES, lambda x: "{" + x + "}")
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/quarterly.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_monthly() -> None:
    with open("out/monthly.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "}{" + x + "}")
    replace |= add_identifier(WEEKDAYS)
    replace |= add_identifier(WEEK, lambda x: "[c]{" + x)
    replace |= add_identifier(NOTES, lambda x: "{" + x + "}")
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/monthly.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_weekly() -> None:
    with open("out/weekly.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "}{" + x + "}")
    replace |= add_identifier(WEEK, lambda x: "}{" + x)
    replace |= add_identifier(WEEKDAYS, lambda x: ", " + x + "}")
    replace |= add_identifier(NOTES, lambda x: "{" + x)
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/weekly.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_daily() -> None:
    with open("out/daily.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "}{" + x + "}")
    replace |= add_identifier(WEEK, lambda x: "}{" + x)
    replace |= add_identifier(WEEKDAYS, lambda x: "}{" + x + ",")
    replace |= add_identifier(WEEKDAYS_SHORT, lambda x: "}{" + x + ",")
    replace |= add_identifier(SCHEDULE, lambda x: "{" + x + "\\")
    replace |= add_identifier(PRIORITIES, lambda x: "{" + x + "\\")
    replace |= add_identifier(NOTES, lambda x: "{" + x + " $")
    replace |= add_identifier(MORE, lambda x: "{" + x + "}")
    replace |= add_identifier(REFLECT, lambda x: "{" + x + "}")
    replace |= add_identifier(ALL_NOTES)
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/daily.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_daily_reflect() -> None:
    with open("out/daily_reflect.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "}{" + x + "}")
    replace |= add_identifier(WEEK, lambda x: "}{" + x)
    replace |= add_identifier(WEEKDAYS, lambda x: "}{" + x + ",")
    replace |= add_identifier(WEEKDAYS_SHORT, lambda x: "}{" + x + ",")
    replace |= add_identifier(REFLECT, lambda x: "{" + x + "}")
    replace |= add_identifier(PHRASES)
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/daily_reflect.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_daily_notes() -> None:
    with open("out/daily_notes.tex", "r") as file:
        text = file.read()

    replace = add_identifier(MONTHS, lambda x: "}{" + x + "}")
    replace |= add_identifier(WEEK, lambda x: "}{" + x)
    replace |= add_identifier(WEEKDAYS, lambda x: "}{" + x + ",")
    replace |= add_identifier(WEEKDAYS_SHORT, lambda x: "}{" + x + ",")
    replace |= add_identifier(NOTES, lambda x: "{" + x + "}")
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/daily_notes.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_notes_indexed() -> None:
    with open("out/notes_indexed.tex", "r") as file:
        text = file.read()

    replace = add_identifier(NOTES_INDEX, lambda x: "}{" + x)
    replace |= add_identifier(NOTE, lambda x: "}{" + x)
    for english, spanish in replace.items():
        text = text.replace(english, spanish)

    with open("out/notes_indexed.tex", "w") as file:
        file.write(font_edit)
        file.write(text)

def handle_navigation() -> None:
    """Translate the tabs, day headers and small calendar headers of every page.

    Only displayed text is matched, never the link targets, which stay in English.
    """
    labels = {key: translation[key] for key in NAVIGATION if key in translation}
    label_pattern = re.compile(r"\}\{(" + "|".join(labels) + r")\}")
    weekday_pattern = re.compile(r"\\textbf\{(" + "|".join(WEEKDAYS) + r")\}")
    month_pattern = re.compile(r"^((?: & ){1,2})(" + "|".join(MONTHS) + r")(?= &|$)", re.MULTILINE)
    initials_pattern = re.compile(r"\bW((?: & [MTWFS]){7})(?= \\\\)")

    def initials(match: re.Match) -> str:
        # Find the first day of the week from the English initials.
        letters = match.group(1).replace(" & ", "")
        start = next(i for i in range(7) if "".join(WEEKDAYS[(i + j) % 7][0] for j in range(7)) == letters)
        days = [translation[WEEKDAYS[(start + j) % 7]][0] for j in range(7)]
        return " & ".join([translation[WEEK_INITIAL]] + days)

    for page in PAGES:
        path = f"out/{page}.tex"
        with open(path, "r") as file:
            text = file.read()

        text = label_pattern.sub(lambda m: "}{" + labels[m.group(1)] + "}", text)
        text = weekday_pattern.sub(lambda m: r"\textbf{" + translation[m.group(1)] + "}", text)
        text = month_pattern.sub(lambda m: m.group(1) + translation[m.group(2)], text)
        text = initials_pattern.sub(initials, text)
        if INDEX_TITLE in translation:
            text = text.replace("}{" + INDEX_TITLE, "}{" + translation[INDEX_TITLE])

        with open(path, "w") as file:
            file.write(text)

def handle_weekly_day_format() -> None:
    """Rewrite the "1, Friday" labels of the weekly pages, already translated, in the language's own format."""
    weekdays = "|".join(translation[weekday] for weekday in WEEKDAYS)
    with open("out/weekly.tex", "r") as file:
        text = file.read()

    text = re.sub(
        r"\}\{(\d+), (" + weekdays + r")\}",
        lambda m: "}{" + translation[WEEKLY_DAY_FORMAT].format(day=m.group(1), weekday=m.group(2)) + "}",
        text,
    )

    with open("out/weekly.tex", "w") as file:
        file.write(text)

handle_all()
