from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FILES = [
    "manage.py",
    "stayfinder_project/settings.py",
    "stayfinder_project/urls.py",
    "stayfinder_project/wsgi.py",
    "stayfinder_project/asgi.py",
    "listings/models.py",
    "members/models.py",
]

for filename in FILES:
    try:
        with open(BASE_DIR / filename, "r", encoding="utf-8") as file:
            print(f"{filename}: {len(file.readlines())} lines")
    except FileNotFoundError:
        print(f"{filename}: MISSING")
