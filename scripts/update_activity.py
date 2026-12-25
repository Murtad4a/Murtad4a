#!/usr/bin/env python3
"""Generate a monochrome view of GitHub's contribution calendar.

Uses the repository's GitHub Actions token; never substitutes invented data.
A failed request leaves the last successful card (or the initial pending card)
untouched. This script requires Python 3. No additional libraries.
"""
import datetime as dt
import json
import os
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

USER = "Murtad4a"
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "system-log.svg"
PURPLE = "#8B79C6"
BLACK = "#0C0810"
QUERY = """
query ($login: String!) {
  user(login: $login) {
    login
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""

def fetch_calendar():
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("No GH_TOKEN supplied; leaving the existing card untouched.")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "PHOSPHOR-02-activity"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL returned errors. Inspect token permissions.")
    user = result["data"]["user"]
    if not user or user["login"].lower() != USER.lower():
        raise RuntimeError("Could not verify the GitHub username.")
    return user["contributionsCollection"]["contributionCalendar"]


def validate_calendar(cal):
    total = cal["totalContributions"]
    weeks = cal["weeks"]
    if type(total) is not int or total < 0 or not 1 <= len(weeks) <= 54:
        raise ValueError("Invalid contribution calendar.")
    dates = []
    for week in weeks:
        days = week["contributionDays"]
        if not 1 <= len(days) <= 7:
            raise ValueError("Invalid contribution week.")
        weekdays = set()
        for day in days:
            count, weekday = day["contributionCount"], day["weekday"]
            date = dt.date.fromisoformat(day["date"])
            if type(count) is not int or count < 0 or type(weekday) is not int or weekday not in range(7):
                raise ValueError("Invalid contribution day.")
            if weekday in weekdays or (date.weekday() + 1) % 7 != weekday:
                raise ValueError("Duplicate or inconsistent weekday.")
            weekdays.add(weekday)
            dates.append(date)
    if len(dates) != len(set(dates)) or dates != sorted(dates):
        raise ValueError("Calendar dates not unique and chronological.")
    return dates


def render(cal, updated):
    dates = validate_calendar(cal)
    weeks, total = cal["weeks"], cal["totalContributions"]
    cells = []
    for x, week in enumerate(weeks):
        for day in week["contributionDays"]:
            n = day["contributionCount"]
            opacity = ".12" if n == 0 else ".35" if n <= 2 else ".58" if n <= 5 else ".8" if n <= 9 else "1"
            cells.append(f'<rect x="{63+x*14}" y="{81+day["weekday"]*14}" width="11" height="11" rx="1" fill="{PURPLE}" opacity="{opacity}"><title>{day["date"]}: {n} contributions</title></rect>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="250" viewBox="0 0 900 250" role="img" aria-labelledby="title desc">
  <title id="title">PHOSPHOR/02 — GitHub contribution activity</title>
  <desc id="desc">{total} contributions reported by GitHub, from {dates[0]} to {dates[-1]}. Snapshot refreshed {updated} UTC.</desc>
  <defs><pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 3H4" stroke="{BLACK}" stroke-opacity=".32"/></pattern></defs>
  <rect width="900" height="250" rx="17" fill="{BLACK}"/>
  <rect x="8" y="8" width="884" height="234" rx="13" fill="none" stroke="{PURPLE}" stroke-opacity=".44"/>
  <g font-family="monospace" fill="{PURPLE}">
    <text x="31" y="36" font-size="13" letter-spacing="1.5">ACTIVITY / GITHUB</text>
    <text x="869" y="36" text-anchor="end" font-size="12">SYNC: {updated} UTC</text>
    <path d="M31 49H869" stroke="{PURPLE}" stroke-opacity=".45" stroke-dasharray="4 5"/>
    <text x="31" y="69" font-size="14">{total:,} CONTRIBUTIONS / {dates[0]} - {dates[-1]}</text>
    <g font-size="10" opacity=".8"><text x="31" y="104">MON</text><text x="31" y="132">WED</text><text x="31" y="160">FRI</text></g>
    {"".join(cells)}
    <text x="63" y="198" font-size="11" opacity=".8">EARLIER</text>
    <text x="809" y="198" text-anchor="end" font-size="11" opacity=".8">RECENT</text>
    <path d="M31 211H869" stroke="{PURPLE}" stroke-opacity=".45" stroke-dasharray="4 5"/>
    <text x="31" y="231" font-size="12">SOURCE: GITHUB GRAPHQL / SNAPSHOT, NOT REAL-TIME</text>
    <text x="725" y="231" text-anchor="end" font-size="10">LESS</text>
    <g fill="{PURPLE}"><rect x="734" y="221" width="10" height="10" opacity=".12"/><rect x="748" y="221" width="10" height="10" opacity=".35"/><rect x="762" y="221" width="10" height="10" opacity=".58"/><rect x="776" y="221" width="10" height="10" opacity=".8"/><rect x="790" y="221" width="10" height="10"/></g>
    <text x="809" y="231" font-size="10">MORE</text>
  </g>
  <rect x="9" y="9" width="882" height="232" rx="12" fill="url(#scan)" pointer-events="none"/>
</svg>
'''


def main():
    calendar = fetch_calendar()
    svg = render(calendar, dt.datetime.now(dt.timezone.utc).date().isoformat())
    ET.fromstring(svg)
    OUTPUT.write_text(svg, encoding="utf-8")
    print("Updated activity card from GitHub.")


if __name__ == "__main__":
    main()
