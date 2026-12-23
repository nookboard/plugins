"""Writes calendar/backend/holidays.json: the public holidays of Korea, with those of the lunar calendar and substitutes.

    uv run --no-project --with holidays python tools/korean_holidays.py

Run it again, with the newest "holidays", when the law changes or an election or a one-off holiday is announced.
"""

import json
from pathlib import Path

import holidays

YEARS = range(2026, 2037)


def main():
    days = {
        str(year): sorted(f"{day.month}-{day.day}" for day in holidays.country_holidays("KR", years=year))
        for year in YEARS
    }
    rows = ",\n".join(f"  {json.dumps(year)}: {json.dumps(found)}" for year, found in days.items())
    (Path(__file__).parents[1] / "calendar" / "backend" / "holidays.json").write_text(f"{{\n{rows}\n}}\n")


if __name__ == "__main__":
    main()
