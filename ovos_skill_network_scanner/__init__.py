"""What's on the network, who is home and is the internet there - by voice.

"Scan the network", "is the printer on the network?", "who is home?", "is
Mum home?", "is the internet down?". The looking is done by
ovos-PHAL-plugin-network-scanner (``ovos.netscan.*``); this skill only asks
and speaks - OVOS style, so the device part can run where the network is
(Emkay Home, a Raspberry Pi) and another device's plugin can answer the same.

It can also say it out loud when a followed device comes home or leaves, and
when the internet goes and comes back (``ovos.presence.*``,
``ovos.internet.*``) - turned on in the skill's settings.

And it is the source for rules about who is home, said to ovos-skill-when:
"when Sofie comes home, remind her to take the dog out" (when_source.py).
"""
from __future__ import annotations

import re
from typing import Optional

from ovos_bus_client.message import Message
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill

from . import when_source

ASK_TIMEOUT = 5
SCAN_TIMEOUT = 40          # mDNS listens a few seconds, the sweep pings a whole /24
EXAMPLES = 5               # devices named in a spoken scan result


KINDS = ("printer", "tv", "speaker", "computer", "phone")


def spoken_name(label: str) -> str:
    """A device's name made fit to say: 'm5stack-atom-echo-a01f64' -> 'm5stack atom echo',
    'HP Color LaserJet Pro M252n (A3FCC5)' -> 'HP Color LaserJet Pro M252n'."""
    s = re.sub(r"\s*\([^)]*\)", "", label or "")
    s = re.sub(r"[-_ ]+(?=[0-9a-fA-F]*\d)[0-9a-fA-F]{4,}$", "", s)    # a serial number on the end
    s = re.sub(r"[-_]+", " ", s).strip()
    return s or label


def _text_match(devices: list[dict], query: str) -> Optional[dict]:
    for d in devices:
        words = " ".join(filter(None, [*d.get("names", []), d.get("hostname"), d.get("vendor"),
                                       d.get("label")])).lower()
        if query in words or query in spoken_name(words):
            return d
    return None


def find_device(devices: list[dict], query: str, kind_words: Optional[dict] = None) -> Optional[dict]:
    """The device that was asked for: by what it is ("the printer" finds the HP
    LaserJet that announces a printer service), else by its names, router name
    or maker."""
    q = query.lower().strip()
    if not q:
        return None
    tokens = re.findall(r"[\w'’:-]+", q)
    for kind, words in (kind_words or {}).items():
        said = {w.lower() for w in words}
        if any(w in tokens or (" " in w and w in q) for w in said):
            of_kind = [d for d in devices if kind in d.get("kinds", [])]
            if of_kind:
                # "the speaker in the kitchen": the one whose name has the most of the other words
                rest = [t for t in tokens if t not in said and len(t) > 2]
                return max(of_kind, key=lambda d: _hits(d, rest))
    return _text_match(devices, q)


def _hits(device: dict, tokens: list[str]) -> int:
    names = [w for n in device.get("names", []) + [device.get("label", "")] for w in n.lower().split()]
    return sum(1 for t in tokens if any(t in n or (len(n) > 3 and n in t) for n in names))


def find_person(people: list[dict], query: str) -> Optional[dict]:
    """A followed device by its name: "mor" finds "Mor" and "Mors telefon"."""
    q = query.lower().strip()
    if not q:
        return None
    exact = [p for p in people if p["name"].lower() == q]
    if exact:
        return exact[0]
    return next((p for p in people if p["name"].lower().startswith(q) or q in p["name"].lower()), None)


def rank(device: dict) -> int:
    if device.get("names") or device.get("hostname"):
        return 0
    return 1 if device.get("vendor") else 2


class NetworkScannerSkill(OVOSSkill):

    def initialize(self):
        self.add_event("ovos.presence.arrived", self.on_arrived)
        self.add_event("ovos.presence.left", self.on_left)
        self.add_event("ovos.internet.lost", self.on_internet_lost)
        self.add_event("ovos.internet.back", self.on_internet_back)
        self.add_event("ovos.netscan.device.new", self.on_new_device)
        # a source for rules said to ovos-skill-when
        self.watched: dict[str, dict] = {}
        for msg_type, handler in (("trigger.parse", self.handle_when_trigger),
                                  ("condition.parse", self.handle_when_condition),
                                  ("watch", self.handle_when_watch),
                                  ("unwatch", self.handle_when_unwatch),
                                  ("condition.check", self.handle_when_check),
                                  ("sources.describe", self.handle_when_describe)):
            self.add_event("ovos.when." + msg_type, handler)
        self.bus.emit(Message("ovos.when.source.ready", {"source": when_source.SOURCE}))

    # ---- asking the plugin ---------------------------------------------------------------
    def _ask(self, message: Message, what: str, data: Optional[dict] = None,
             timeout: float = ASK_TIMEOUT) -> Optional[dict]:
        """A question to the plugin; None (and said so) when no plugin answers here."""
        msg_type = "ovos.netscan." + what
        reply = self.bus.wait_for_response(message.forward(msg_type, data or {}),
                                           msg_type + ".response", timeout)
        if reply is None:
            self.speak_dialog("no_scanner")
            return None
        return reply.data

    def _and(self) -> str:
        return (self.voc_list("and") or ["and"])[0]

    def _join(self, parts: list[str]) -> str:
        if len(parts) < 2:
            return "".join(parts)
        return ", ".join(parts[:-1]) + f" {self._and()} " + parts[-1]

    # ---- what's on the network --------------------------------------------------------------
    @intent_handler("scan.intent")
    def handle_scan(self, message: Message):
        self.speak_dialog("scanning")
        got = self._ask(message, "scan", timeout=SCAN_TIMEOUT)
        if got is None:
            return
        devices = got.get("devices", [])
        if not devices:
            self.speak_dialog("scan_nothing")
            return
        named = []
        for d in sorted(devices, key=rank):
            name = spoken_name(d["label"])
            if name not in named:           # two of the same speaker are said once
                named.append(name)
            if len(named) == EXAMPLES:
                break
        self.speak_dialog("scan_result", {"count": len(devices), "examples": self._join(named)})

    @intent_handler("find.intent")
    def handle_find(self, message: Message):
        query = (message.data.get("device") or "").strip()
        if not query:
            self.speak_dialog("find_what")
            return
        got = self._ask(message, "devices.get", timeout=SCAN_TIMEOUT)
        if got is None:
            return
        kind_words = {k: self.voc_list(f"kind_{k}") for k in KINDS}
        match = find_device(got.get("devices", []), query, kind_words)
        if match:
            self.speak_dialog("found", {"device": query, "name": spoken_name(match["label"]), "ip": match["ip"]})
        else:
            self.speak_dialog("not_found", {"device": query})

    # ---- who is home --------------------------------------------------------------------------
    def _people(self, message: Message) -> Optional[list]:
        got = self._ask(message, "presence.get")
        if got is None:
            return None
        people = got.get("devices", [])
        if not people:
            self.speak_dialog("nobody_followed")
            return None
        return people

    @intent_handler("who_home.intent")
    def handle_who_home(self, message: Message):
        people = self._people(message)
        if people is None:
            return
        home = [p["name"] for p in people if p["state"] == "home"]
        if home:
            self.speak_dialog("home_list", {"names": self._join(home)})
        elif any(p["state"] == "unknown" for p in people):
            self.speak_dialog("still_looking")
        else:
            self.speak_dialog("nobody_home")

    @intent_handler("is_home.intent")
    def handle_is_home(self, message: Message):
        name = (message.data.get("name") or "").strip()
        people = self._people(message)
        if people is None:
            return
        person = find_person(people, name)
        if person is None:
            self.speak_dialog("not_followed", {"name": name})
            return
        dialog = {"home": "is_home_yes", "away": "is_home_no"}.get(person["state"], "is_home_unknown")
        self.speak_dialog(dialog, {"name": person["name"]})

    # ---- the internet --------------------------------------------------------------------------
    @intent_handler("internet.intent")
    def handle_internet(self, message: Message):
        got = self._ask(message, "internet.get", timeout=15)
        if got is None:
            return
        if not got.get("checking", True):
            self.speak_dialog("internet_not_checked")
        elif got.get("online") is True:
            self.speak_dialog("internet_ok")
        elif got.get("online") is False:
            self.speak_dialog("internet_down_router" if got.get("cause") == "router" else "internet_down_provider")
        else:
            self.speak_dialog("internet_unknown")

    # ---- saying it when it happens -----------------------------------------------------------------
    def _on(self, key: str, default: bool) -> bool:
        """A checkbox setting - settingsmeta keeps them as the text "true"/"false"."""
        value = self.settings.get(key, default)
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes", "on")
        return bool(value)

    def on_arrived(self, message: Message):
        self._triggered("arrived", message.data.get("id"), message.data.get("name"))
        if self._on("say_arrivals", False):
            self.speak_dialog("arrived", {"name": message.data.get("name", "")})

    def on_left(self, message: Message):
        self._triggered("left", message.data.get("id"), message.data.get("name"))
        if self._on("say_arrivals", False):
            self.speak_dialog("left", {"name": message.data.get("name", "")})

    def on_internet_lost(self, message: Message):
        if self._on("say_internet", True):
            router = message.data.get("cause") == "router"
            self.speak_dialog("internet_lost_router" if router else "internet_lost_provider")

    def on_internet_back(self, message: Message):
        if self._on("say_internet", True):
            self.speak_dialog("internet_back")

    def on_new_device(self, message: Message):
        # the plugin only sends this when "tell me about new devices" is turned on there
        self.speak_dialog("new_device", {"name": message.data.get("label", "")})

    # ---- a source for rules (ovos-skill-when) ------------------------------------------------
    def _people_quietly(self, message: Message) -> Optional[list]:
        """The followed people, without saying anything when no plugin answers."""
        reply = self.bus.wait_for_response(message.forward("ovos.netscan.presence.get", {}),
                                           "ovos.netscan.presence.get.response", 1.0)
        return reply.data.get("devices", []) if reply else None

    def handle_when_trigger(self, message: Message):
        """'<name> comes home', '<name> leaves', 'someone comes home'."""
        templates = when_source.phrases(message.data.get("lang") or self.lang).get("triggers", {})
        people = None
        for i, text in enumerate(message.data.get("candidates") or []):
            found = when_source.read(text, templates)
            if not found:
                continue
            what, name = found
            person = None
            if name is not None:
                if people is None:
                    people = self._people_quietly(message) or []
                person = find_person(people, name)
                if person is None:
                    continue            # not someone the scanner follows
            self.bus.emit(message.reply("ovos.when.trigger.parse.response", {
                "token": message.data.get("token"), "source": when_source.SOURCE, "index": i,
                "trigger": {"event": "arrived" if what.endswith("arrived") else "left",
                            "id": person["id"] if person else None},
                "describe": text}))

    def handle_when_condition(self, message: Message):
        """'<name> is home', '<name> is not home', 'nobody is home', 'someone is home'."""
        text = message.data.get("text") or ""
        found = when_source.read(text, when_source.phrases(message.data.get("lang") or self.lang)
                                 .get("conditions", {}))
        if not found:
            return
        what, name = found
        person = None
        if name is not None:
            person = find_person(self._people_quietly(message) or [], name)
            if person is None:
                return
        self.bus.emit(message.reply("ovos.when.condition.parse.response", {
            "token": message.data.get("token"), "text": text, "source": when_source.SOURCE,
            "condition": {"id": person["id"] if person else None, "home": what in ("home", "anyone_home")},
            "describe": text}))

    def handle_when_watch(self, message: Message):
        if message.data.get("source") == when_source.SOURCE and message.data.get("rule_id"):
            self.watched[message.data["rule_id"]] = dict(message.data.get("trigger") or {})

    def handle_when_unwatch(self, message: Message):
        if message.data.get("source") == when_source.SOURCE:
            self.watched.pop(message.data.get("rule_id"), None)

    def handle_when_check(self, message: Message):
        if message.data.get("source") != when_source.SOURCE:
            return
        people = self._people_quietly(message)
        ok = people is not None and when_source.holds(message.data.get("condition") or {}, people)
        self.bus.emit(message.reply("ovos.when.condition.check.response",
                                    {"token": message.data.get("token"), "ok": ok}))

    def handle_when_describe(self, message: Message):
        """'What can you keep an eye on?' – only where the scanner runs, with the
        name of someone it follows."""
        people = self._people_quietly(message)
        if people is None:
            return
        named, nameless = (when_source.phrases(message.data.get("lang") or self.lang).get("examples") or ["", ""])[:2]
        name = next((p.get("name") for p in people if p.get("name")), None)
        examples = [named.format(name=name), nameless] if name else [nameless]
        self.bus.emit(message.reply("ovos.when.sources.describe.response", {
            "token": message.data.get("token"), "source": when_source.SOURCE, "examples": [e for e in examples if e]}))

    def _triggered(self, event: str, person_id: Optional[str], name: Optional[str] = None):
        for rule_id, trigger in list(self.watched.items()):
            if trigger.get("event") == event and trigger.get("id") in (None, person_id):
                # the name, so "remind her" becomes "Sofie – remember …"
                self.bus.emit(Message("ovos.when.triggered", {"rule_id": rule_id, "name": name or ""}))
