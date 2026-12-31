#!/usr/bin/env python3
"""Draw the GitHub section of index.html from GitHub's own contribution counts.

Needs the GitHub CLI, logged in (`gh auth login`). From the repository root:

    python3 _scripts/github_activity.py

It rewrites only what sits between the github:start and github:end comments in
index.html. Re-run it whenever you want fresh numbers, then commit the page.
The folder starts with an underscore, so GitHub Pages doesn't publish it.
"""
import datetime as dt
import html
import json
import pathlib
import subprocess

LOGIN = "alexpadraic"
PAGE = pathlib.Path(__file__).resolve().parent.parent / "index.html"
START = "<!-- github:start -->"
END = "<!-- github:end -->"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def ask(fields, period=""):
    """One GraphQL query for this user's contributionsCollection."""
    query = 'query { user(login: "%s") { contributionsCollection%s { %s } } }' % (LOGIN, period, fields)
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["data"]["user"]["contributionsCollection"]


def year_totals():
    totals = {}
    for year in sorted(ask("contributionYears")["contributionYears"]):
        period = f'(from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z")'
        totals[year] = ask("contributionCalendar { totalContributions }", period)["contributionCalendar"]["totalContributions"]
    return totals


def last_year():
    days = "weeks { contributionDays { date weekday contributionCount contributionLevel } }"
    return ask(f"contributionCalendar {{ totalContributions {days} }}")["contributionCalendar"]


def num(n):
    return f"{n:,}"


def day(d):
    return f"{d:%a}, {d:%b} {d.day}, {d.year}"


def count(n, unit="contribution"):
    return f"No {unit}s" if n == 0 else f"1 {unit}" if n == 1 else f"{num(n)} {unit}s"


def axis_top(peak):
    """A clean top for the y-axis, with at most four steps above zero."""
    for step in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000):
        if peak <= step * 4:
            return -(-peak // step) * step, step
    return peak, peak


def years_html(totals):
    best = max(totals, key=totals.get)
    earlier = [y for y in totals if y < best]
    claim = f"contributions in {best}, my busiest year on GitHub"
    if earlier and totals[best] > sum(totals[y] for y in earlier):
        claim += f", more than {earlier[0]} to {earlier[-1]} combined"
    top, step = axis_top(max(totals.values()))
    ticks = "".join(f'<span class="gh-tick" style="--v: {v}"><span>{num(v)}</span></span>' for v in range(0, top + 1, step))
    bars = []
    for year, total in totals.items():
        label = f"<b>{num(total)}</b>" if year == best else ""
        bars.append(f'<li style="--v: {total}" data-tip="{count(total)} in {year}">{label}<i></i><span>{year}</span></li>')
    rows = "".join(f'<tr><th scope="row">{y}</th><td>{num(t)}</td></tr>' for y, t in totals.items())
    return [
        '<div class="gh-top">',
        f'  <p class="gh-hero"><b>{num(totals[best])}</b><span>{claim}</span></p>',
        '  <figure class="gh-years">',
        '    <figcaption>Contributions by year</figcaption>',
        f'    <div class="gh-plot" style="--top: {top}" aria-hidden="true">{ticks}',
        '      <ol>',
        *(f"        {bar}" for bar in bars),
        '      </ol>',
        '    </div>',
        f'    <table class="sr-only"><caption>Contributions by year</caption><thead><tr><th scope="col">Year</th><th scope="col">Contributions</th></tr></thead><tbody>{rows}</tbody></table>',
        '  </figure>',
        '</div>',
    ]


def heat_html(calendar):
    weeks = calendar["weeks"]
    days = [d for week in weeks for d in week["contributionDays"]]
    first, last = (dt.date.fromisoformat(days[i]["date"]) for i in (0, -1))
    busiest = max(days, key=lambda d: d["contributionCount"])
    summary = (f'{num(calendar["totalContributions"])} contributions from {first:%b} {first.day}, {first.year} '
               f'to {last:%b} {last.day}, {last.year}. The busiest day was {day(dt.date.fromisoformat(busiest["date"]))}, '
               f'with {num(busiest["contributionCount"])}.')

    # A month's name sits over the first week that starts in it, if there is room before the next one.
    starts = []
    for col, week in enumerate(weeks, start=1):
        month = dt.date.fromisoformat(week["contributionDays"][0]["date"]).replace(day=1)
        if not starts or starts[-1][1] != month:
            starts.append((col, month))
    months = []
    for i, (col, month) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(weeks) + 1
        if end - col >= 3:
            months.append(f'<span style="grid-column: {col} / {end}">{month:%b}</span>')

    cells = ['<i class="pad"></i>'] * weeks[0]["contributionDays"][0]["weekday"]
    for d in days:
        when = day(dt.date.fromisoformat(d["date"]))
        cells.append(f'<i class="c{LEVELS[d["contributionLevel"]]}" data-tip="{count(d["contributionCount"])} on {when}"></i>')

    return [
        '<figure class="gh-cal">',
        f'  <figcaption><span>{num(calendar["totalContributions"])} contributions in the last 12 months</span>'
        '<span class="gh-key" aria-hidden="true">Less<i class="c0"></i><i class="c1"></i><i class="c2"></i><i class="c3"></i><i class="c4"></i>More</span></figcaption>',
        '  <div class="gh-scroll">',
        f'    <div class="gh-grid" style="--weeks: {len(weeks)}">',
        f'      <div class="gh-months" aria-hidden="true">{"".join(months)}</div>',
        f'      <div class="gh-days" role="img" aria-label="{html.escape(summary)}">',
        *(f"        {''.join(cells[i:i + 7])}" for i in range(0, len(cells), 7)),
        '      </div>',
        '    </div>',
        '  </div>',
        '</figure>',
    ]


def main():
    today = dt.date.today()
    totals, calendar = year_totals(), last_year()
    block = years_html(totals) + heat_html(calendar)
    block.append(f'<p class="gh-note">Counts from GitHub for this account, as of {today:%b} {today.day}, {today.year}.</p>')

    page = PAGE.read_text(encoding="utf-8")
    head, rest = page.split(START, 1)
    _, tail = rest.split(END, 1)
    indent = head[head.rfind("\n") + 1:]
    body = "\n".join(indent + line for line in block)
    PAGE.write_text(f"{head}{START}\n{body}\n{indent}{END}{tail}", encoding="utf-8")
    print(f"Drew {len(totals)} years and {num(calendar['totalContributions'])} contributions in the last 12 months.")


if __name__ == "__main__":
    main()
