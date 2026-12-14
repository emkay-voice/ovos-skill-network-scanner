"""Who is home, as a source for rules said to ovos-skill-when.

    "when Sofie comes home, remind her to take the dog out"
    "when the front door opens and nobody is home, …"

ovos-skill-when knows no people; this reads its part of the sentence and
watches it (the contract is in ovos-skill-when's README, "Being a source"):

* ``ovos.when.trigger.parse`` – "<name> comes home", "<name> leaves",
  "someone comes home": a followed person, or anyone;
* ``ovos.when.condition.parse`` – "<name> is home", "<name> is not home",
  "nobody is home", "someone is home";
* on ``ovos.when.watch`` it remembers the rule, and on the plugin's
  ``ovos.presence.arrived`` / ``left`` sends ``ovos.when.triggered``;
* ``ovos.when.condition.check`` is answered from ``ovos.netscan.presence.get``.

The phrasings are each language's ``when_source.json``: ``{name}`` stands
for a person's name.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

SOURCE = "network-scanner"
LOCALE = Path(__file__).resolve().parent / "locale"


def phrases(lang: str) -> dict:
    """The language's when_source.json – its own region first, then any of
    the language, then English."""
    code = (lang or "en-US").split("-")[0].lower()
    names = [lang] + sorted(p.name for p in LOCALE.iterdir() if p.name.split("-")[0].lower() == code) + ["en-US"]
    for name in names:
        f = LOCALE / name / "when_source.json"
        if f.is_file():
            return json.loads(f.read_text(encoding="utf-8"))
    return {}


def _pattern(template: str) -> re.Pattern:
    words = [re.escape(w) if w != "{name}" else r"(?P<name>.+?)" for w in template.lower().split()]
    return re.compile(r"^\s*" + r"\s+".join(words) + r"\s*$")


def read(text: str, templates: dict) -> Optional[tuple[str, Optional[str]]]:
    """(what, name) for the first template that fits all of `text`; name is
    None for templates without {name} ("someone comes home")."""
    t = " ".join((text or "").lower().split())
    pairs = [(what, line) for what, lines in templates.items() for line in lines]
    # "someone comes home" before "{name} comes home" – or "someone" is a name –
    # and the longest first: "{name} is not home" before "{name} is home"
    pairs.sort(key=lambda pair: ("{name}" in pair[1], -len(pair[1].split())))
    for what, line in pairs:
        m = _pattern(line).match(t)
        if m:
            return what, (m.group("name").strip() if "{name}" in line else None)
    return None


def holds(condition: dict, people: list[dict]) -> bool:
    """Does the condition hold for the followed people's states right now?"""
    if condition.get("id"):
        person = next((p for p in people if p.get("id") == condition["id"]), None)
        return bool(person) and (person.get("state") == "home") == condition["home"]
    anyone_home = any(p.get("state") == "home" for p in people)
    return anyone_home == condition["home"]     # "someone is home" / "nobody is home"
