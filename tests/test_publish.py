"""Run with: python -m pytest tests"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from publish import NONE, REFUSED, WORKS, merge, table, verdict

KNOWN = [{"library": "a", "home": [8, 8, "2026-12-23"], "page": "a", "package": "a-s"}, {"library": "b", "page": "b", "package": "b-s"}]


def row(library, *answers):
    return {"library": library, "language": "Node", "version": "1.0", "kind": "file", "answers": dict(zip(["v1", "v2"], answers))}


def test_a_library_that_brings_one_video_works_and_one_that_brings_none_does_not():
    assert (verdict(24, 24, 0), verdict(3, 24, 0), verdict(0, 24, 0)) == (WORKS, REFUSED, NONE)
    assert verdict(0, 24, 3) == REFUSED  # it brought some in the week before: today's machines got nothing at all


def test_machines_are_added_up_and_one_not_reached_keeps_its_row():
    first = merge("2026-12-25", [[row("a", "arrived", "Error: v2 not a bot"), row("b", "x", "x")], [row("a", "arrived", "Error: v2 not a bot")]], KNOWN, {}, [])
    a, b = first["libraries"]
    assert (a["arrived"], a["of"], a["verdict"], a["said"]) == (2, 4, REFUSED, "Error: ... not a bot")
    assert (b["arrived"], b["verdict"], b["home"]) == (0, NONE, None)
    assert first["only_video"] == "v1"
    second = merge("2026-12-26", [[row("a", "arrived", "arrived")]], KNOWN, first, [])
    assert [(r["library"], r["checked"]) for r in second["libraries"]] == [("a", "2026-12-26"), ("b", "2026-12-25")]
    assert "2 of 2 | 8 of 8 | It works, also on a server" in table(second) and "(on 25 December 2026)" in table(second)
