#!/usr/bin/env python3
"""Generate the profile card from LeetCode's public GraphQL data."""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import time
import urllib.request

USER = "genraljo"
ENDPOINT = "https://leetcode.com/graphql"
QUERY = """query profile($username:String!,$year:Int!){
  matchedUser(username:$username){
    username
    submitStatsGlobal { acSubmissionNum { difficulty count } }
    userCalendar(year:$year) { activeYears submissionCalendar }
  }
}"""


def fetch_year(year):
    data = json.dumps({"query": QUERY, "variables": {"username": USER, "year": year}}).encode()
    request = urllib.request.Request(ENDPOINT, data=data, headers={
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0",
        "Referer": f"https://leetcode.com/u/{USER}/",
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=35) as response:
                result = json.load(response)
            if result.get("errors") or not result.get("data", {}).get("matchedUser"):
                raise ValueError("LeetCode returned an error or no public profile")
            return result["data"]["matchedUser"]
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def decode_calendar(raw):
    entries = json.loads(raw)
    if not isinstance(entries, dict):
        raise ValueError("Invalid submission calendar")
    days = {}
    for stamp, count in entries.items():
        day = dt.datetime.fromtimestamp(int(stamp), dt.timezone.utc).date()
        if type(count) is not int or count < 0:
            raise ValueError("Invalid submission count")
        days[day] = days.get(day, 0) + count
    return days


def longest_streak(days):
    best = run = 0
    previous = None
    for day in sorted(day for day, count in days.items() if count > 0):
        run = run + 1 if previous and day == previous + dt.timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def current_streak(days, today):
    # Keep yesterday's run visible until the current UTC day ends.
    day = today if days.get(today, 0) > 0 else today - dt.timedelta(days=1)
    run = 0
    while days.get(day, 0) > 0:
        run += 1
        day -= dt.timedelta(days=1)
    return run


def collect(today):
    user = fetch_year(today.year)
    if user["username"].lower() != USER.lower():
        raise ValueError("Unexpected profile")
    counts = {item["difficulty"]: item["count"] for item in user["submitStatsGlobal"]["acSubmissionNum"]}
    if any(type(counts.get(key)) is not int or counts[key] < 0 for key in ("All", "Easy", "Medium", "Hard")):
        raise ValueError("Incomplete solved statistics")
    if counts["All"] != sum(counts[key] for key in ("Easy", "Medium", "Hard")):
        raise ValueError("Inconsistent solved statistics")
    calendar = user["userCalendar"]
    days = decode_calendar(calendar["submissionCalendar"])
    for year in sorted(set(calendar["activeYears"]) - {today.year}):
        if not 1970 <= year <= today.year:
            raise ValueError("Invalid calendar year")
        older = fetch_year(year)["userCalendar"]
        days.update(decode_calendar(older["submissionCalendar"]))
    return counts, current_streak(days, today), days


def render(counts, current, days, today):
    esc = html.escape
    longest = longest_streak(days)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="495" height="316" viewBox="0 0 495 316" role="img" aria-labelledby="title desc">',
             '<title id="title">LeetCode Streak</title>',
             f'<desc id="desc">{counts["All"]} problems solved, {current} current streak, {longest} longest calendar streak.</desc>',
             '<rect x="0.5" y="0.5" width="494" height="315" rx="9" fill="#0d1117" stroke="#30363d"/>',
             '<g font-family="Segoe UI,Ubuntu,Arial,sans-serif">',
             '<g transform="translate(24 17)" fill="none" stroke="#f5bd36" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M16 1 4 13a6 6 0 0 0 0 9l7 7a6 6 0 0 0 9 0l4-4"/><path d="m16 1-5 5m3 13h12"/></g>',
             '<text x="59" y="39" fill="#f5bd36" font-size="21" font-weight="700">LeetCode Streak</text>',
             '<path d="M22 52h451" stroke="#30363d"/>',
             '<g text-anchor="middle">']
    for x in (165, 330):
        parts.append(f'<path d="M{x} 65v79" stroke="#30363d"/>')
    parts += [
        f'<text x="82" y="103" fill="#e6edf3" font-size="29" font-weight="700">{counts["All"]}</text>',
        '<text x="82" y="130" fill="#8b949e" font-size="12">Total Solved</text>',
        '<circle cx="247.5" cy="96" r="29" fill="#211b0b" stroke="#f5bd36" stroke-width="2.5"/>',
        '<path d="M247 73c2 9 10 12 10 21 0 7-5 12-10 12-7 0-12-5-12-12 0-6 4-10 8-15 0 6 2 8 4 10 2-6 1-11 0-16z" fill="#f5bd36" opacity=".35"/>',
        f'<text x="247.5" y="104" fill="#ffd66b" font-size="20" font-weight="700">{current}</text>',
        '<text x="247.5" y="139" fill="#f5bd36" font-size="12">Activity Streak</text>',
        f'<text x="412" y="103" fill="#e6edf3" font-size="29" font-weight="700">{longest}</text>',
        '<text x="412" y="130" fill="#8b949e" font-size="12">Longest Streak</text>',
        '<path d="M22 151h451" stroke="#30363d"/>'
    ]
    for x, key, color in ((82,"Easy","#3fb950"),(247.5,"Medium","#e3b341"),(412,"Hard","#f85149")):
        parts.append(f'<text x="{x}" y="174" fill="{color}" font-size="16" font-weight="600">{counts[key]}</text>')
        parts.append(f'<text x="{x}" y="190" fill="{color}" font-size="11">{key}</text>')
    parts.append('</g><path d="M22 201h451" stroke="#30363d"/>')
    parts.append('<text x="24" y="218" fill="#8b949e" font-size="11">Submission activity · last 26 weeks</text>')
    sunday = today - dt.timedelta(days=(today.weekday() + 1) % 7)
    start = sunday - dt.timedelta(weeks=25)
    for week in range(26):
        for weekday in range(7):
            day = start + dt.timedelta(days=week*7+weekday)
            if day > today:
                continue
            count = days.get(day, 0)
            color = "#161b22" if not count else ("#795b12" if count == 1 else "#b88716" if count < 4 else "#f5bd36")
            x, y = 25 + week*17, 227 + weekday*10
            parts.append(f'<rect x="{x}" y="{y}" width="8" height="8" rx="2" fill="{color}" stroke="#30363d" stroke-width=".5"><title>{esc(day.isoformat())}: {count} submissions</title></rect>')
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="assets/leetcode-streak.svg")
    args = parser.parse_args()
    today = dt.datetime.now(dt.timezone.utc).date()
    counts, current, days = collect(today)
    svg = render(counts, current, days, today)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(svg, encoding="utf-8")
    os.replace(temporary, path)
    print(f"Generated card for {USER}: {counts['All']} solved, current {current}, calendar longest {longest_streak(days)}")


if __name__ == "__main__":
    main()
