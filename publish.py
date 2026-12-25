"""Puts what the machines found into status.json, history.csv and the README:

    python publish.py 2026-12-25 found/*.json"""

from __future__ import annotations

import csv
import json
import re
import sys
import urllib.request
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
START, END = "<!-- results -->", "<!-- /results -->"
PAGES, TAG = "https://suprsonic.ai/youtube-library-status", "utm_source=youtube-library-status&utm_medium=readme"
WORKS, REFUSED, NONE = "works", "refused on servers", "no video arrives"
MEANS = {
    WORKS: "It works, also on a server",
    REFUSED: "It works, but YouTube refuses it on a server",
    NONE: "It gets nothing",
}


def day_said(day: str) -> str:
    found = date.fromisoformat(day)
    return f"{found.day} {found:%B %Y}"


def reason(answers: list[str], videos: list[str]) -> str:
    """What the library says most often in a video's place, without the video's own id."""
    said = Counter(re.sub("|".join(map(re.escape, videos)), "...", answer) for answer in answers if answer != "arrived")
    return said.most_common(1)[0][0][:220] if said else ""


def released(language: str, library: str, version: str) -> str | None:
    """The day this version came out, from its own registry; None when that does not answer."""
    addresses = {
        "Python": (f"https://pypi.org/pypi/{library}/{version}/json", lambda found: found["urls"][0]["upload_time"]),
        "Node": (f"https://registry.npmjs.org/{library.replace('/', '%2F')}", lambda found: found["time"][version]),
        "PHP": (f"https://repo.packagist.org/p2/{library}.json",
                lambda found: next(one["time"] for one in found["packages"][library] if one["version"].lstrip("v") == version.lstrip("v"))),
        "Go": (f"https://proxy.golang.org/github.com/{library}/v2/@v/v{version}.info", lambda found: found["Time"]),
        ".NET": (f"https://api.nuget.org/v3/registration5-semver1/{library.lower()}/{version}.json", lambda found: found["published"]),
    }
    address, day = addresses[language]
    try:
        with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "youtube-library-status"}), timeout=20) as answer:
            return day(json.load(answer))[:10]
    except Exception as error:  # the row stands without it
        print("no release day for", library, version, error)
        return None


def verdict(arrived: int, of: int, lately: int) -> str:
    """A library that brings one video works: what is missing then is refused by YouTube, by the address it is asked from. One that
    brings nothing today and brought something in the week before met machines whose address got nothing at all."""
    if arrived >= of * 0.9:
        return WORKS
    return REFUSED if arrived or lately else NONE


def merge(day: str, found: list[list[dict]], known: list[dict], before: dict, history: list[dict]) -> dict:
    """The day's rows, in the order of libraries.json. A library that was not reached today keeps the row it had, with its own date."""
    measured: dict[str, list[dict]] = {}
    for machine in found:
        for row in machine:
            measured.setdefault(row["library"], []).append(row)
    old = {row["library"]: row for row in before.get("libraries", [])}
    week = (date.fromisoformat(day) - timedelta(days=7)).isoformat()
    rows = []
    for one in known:
        name = one["library"]
        if name not in measured:
            if name in old:
                rows.append(old[name])
            continue
        machines = measured[name]
        answers = [answer for machine in machines for answer in machine["answers"].values()]
        arrived = answers.count("arrived")
        lately = sum(int(past["arrived"]) for past in history if past["library"] == name and past["date"] >= week)
        rows.append({
            "library": name, "language": machines[0]["language"], "kind": machines[0]["kind"], "version": machines[0]["version"],
            "arrived": arrived, "of": len(answers), "verdict": verdict(arrived, len(answers), lately),
            "said": reason(answers, list(machines[0]["answers"])), "home": one.get("home"), "checked": day,
            "days": [{"date": past["date"], "version": past["version"], "arrived": int(past["arrived"]), "of": int(past["of"])}
                     for past in history if past["library"] == name and past["date"] != day][-29:]
            + [{"date": day, "version": machines[0]["version"], "arrived": arrived, "of": len(answers)}],
            **{field: one[field] for field in ("slug", "update", "note", "page", "package") if field in one},
        })
    came = Counter(video for name in measured for machine in measured[name] for video, answer in machine["answers"].items() if answer == "arrived")
    return {"checked": day, "videos": len(json.loads((HERE / "videos.json").read_text())), "only_video": next(iter(came)) if len(came) == 1 else None,
            "libraries": rows}


def table(status: dict) -> str:
    lines = [f"**Checked on {day_said(status['checked'])}.** " + (
        f"Every file and transcript that arrived was of one video, https://www.youtube.com/watch?v={status['only_video']}, which has more than a "
        "billion views. A library tried with that video alone seems to work on a server when it does not." if status["only_video"] else ""), ""]
    for language in dict.fromkeys(row["language"] for row in status["libraries"]):
        lines += [f"### {language}", "", "| Library | On cloud servers | At home | What that means |", "|---|---|---|---|"]
        for row in status["libraries"]:
            if row["language"] == language:
                home = f"{row['home'][0]} of {row['home'][1]}" if row["home"] else "not tried"
                late = "" if row["checked"] == status["checked"] else f" (on {day_said(row['checked'])})"
                what = " transcripts" if row["kind"] == "transcript" else ""
                name = f"[`{row['library']}`]({PAGES}/{row['slug']}?{TAG})" if "slug" in row else f"`{row['library']}`"
                lines.append(f"| {name} {row['version']} | {row['arrived']} of {row['of']}{what}{late} | {home} | {MEANS[row['verdict']]} |")
        lines.append("")
    return "\n".join(lines)


def main(day: str, files: list[str]) -> None:
    known = json.loads((HERE / "libraries.json").read_text())
    kept = HERE / "status.json"
    past = HERE / "history.csv"
    history = list(csv.DictReader(past.open(encoding="utf-8"))) if past.exists() else []
    found = [json.loads(Path(file).read_text(encoding="utf-8")) for file in files]
    if not found:
        raise SystemExit("no machine answered")
    before = json.loads(kept.read_text()) if kept.exists() else {}
    status = merge(day, found, known, before, history)
    days = {(row["library"], row["version"]): row.get("released") for row in before.get("libraries", [])}
    for row in status["libraries"]:
        row["released"] = days.get((row["library"], row["version"])) or released(row["language"], row["library"], row["version"])
    kept.write_text(json.dumps(status, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with past.open("w", newline="", encoding="utf-8") as file:
        rows = csv.DictWriter(file, ["date", "library", "version", "arrived", "of"], lineterminator="\n")
        rows.writeheader()
        rows.writerows([row for row in history if row["date"] != day])
        rows.writerows([{"date": day, **{name: row[name] for name in ("library", "version", "arrived", "of")}} for row in status["libraries"] if row["checked"] == day])
    readme = HERE / "README.md"
    text = readme.read_text(encoding="utf-8")
    top, _, rest = text.partition(START)
    readme.write_text(f"{top}{START}\n\n{table(status)}\n{END}{rest.partition(END)[2]}", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
