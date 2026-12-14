"""Who is home as a source for rules said to ovos-skill-when – the skill and
the plugin on one fake bus, as in test_skill.py."""
import json
import sys
from pathlib import Path

from ovos_bus_client.message import Message

sys.path.insert(0, str(Path(__file__).parent))

from test_skill import MUM, PACKAGE, LANGS, talk  # noqa: F401  (fixture)
from ovos_skill_network_scanner import when_source


def answers(bus, msg_type):
    got = []
    bus.on(msg_type, lambda m: got.append((Message.deserialize(m) if isinstance(m, str) else m).data))
    return got


def follow_mum(talk):
    talk.plugin.follow(MUM, "Mum", "192.168.1.30")
    talk.plugin.check_presence()


def test_every_language_says_it():
    for lang in LANGS:
        texts = json.loads((PACKAGE / "locale" / lang / "when_source.json").read_text(encoding="utf-8"))
        assert set(texts["triggers"]) == {"arrived", "left", "anyone_arrived"}, lang
        assert set(texts["conditions"]) == {"home", "away", "anyone_home", "nobody_home"}, lang


def test_reading():
    en = when_source.phrases("en-US")["triggers"]
    assert when_source.read("Mum comes home", en) == ("arrived", "mum")
    assert when_source.read("someone comes home", en) == ("anyone_arrived", None)
    assert when_source.read("mum comes home remind", en) is None
    da = when_source.phrases("da-DK")["conditions"]
    assert when_source.read("sofie ikke er hjemme", da) == ("away", "sofie")
    assert when_source.read("ingen er hjemme", da) == ("nobody_home", None)


def test_a_followed_person_is_read_and_only_her(talk):
    follow_mum(talk)
    got = answers(talk.bus, "ovos.when.trigger.parse.response")
    talk.bus.emit(Message("ovos.when.trigger.parse", {
        "token": "t", "lang": "en-US",
        "candidates": ["mum comes", "mum comes home", "dad comes home", "mum comes home remind"]}))
    assert [(a["index"], a["trigger"]["event"]) for a in got] == [(1, "arrived")]
    assert got[0]["source"] == "network-scanner" and got[0]["trigger"]["id"]


def test_watched_and_triggered(talk):
    follow_mum(talk)
    got = answers(talk.bus, "ovos.when.trigger.parse.response")
    talk.bus.emit(Message("ovos.when.trigger.parse", {"token": "t", "lang": "en-US", "candidates": ["mum comes home"]}))
    fired = answers(talk.bus, "ovos.when.triggered")
    talk.bus.emit(Message("ovos.when.watch", {"rule_id": "r1", "source": "network-scanner",
                                              "trigger": got[0]["trigger"]}))
    talk.bus.emit(Message("ovos.when.watch", {"rule_id": "r2", "source": "network-scanner",
                                              "trigger": {"event": "arrived", "id": None}}))
    talk.bus.emit(Message("ovos.presence.left", {"id": got[0]["trigger"]["id"], "name": "Mum"}))
    assert fired == []
    talk.bus.emit(Message("ovos.presence.arrived", {"id": got[0]["trigger"]["id"], "name": "Mum"}))
    assert sorted(f["rule_id"] for f in fired) == ["r1", "r2"]
    assert {f["name"] for f in fired} == {"Mum"}
    talk.bus.emit(Message("ovos.when.unwatch", {"rule_id": "r1", "source": "network-scanner"}))
    talk.bus.emit(Message("ovos.presence.arrived", {"id": "someone-else", "name": "Dad"}))
    assert [f["rule_id"] for f in fired][2:] == ["r2"]


def test_conditions_are_read_and_checked(talk):
    follow_mum(talk)
    parsed = answers(talk.bus, "ovos.when.condition.parse.response")
    talk.bus.emit(Message("ovos.when.condition.parse", {"token": "c", "lang": "en-US", "text": "mum is home"}))
    talk.bus.emit(Message("ovos.when.condition.parse", {"token": "c", "lang": "en-US", "text": "nobody is home"}))
    talk.bus.emit(Message("ovos.when.condition.parse", {"token": "c", "lang": "en-US", "text": "the moon is full"}))
    assert [p["condition"]["home"] for p in parsed] == [True, False]
    checked = answers(talk.bus, "ovos.when.condition.check.response")
    for p in parsed:
        talk.bus.emit(Message("ovos.when.condition.check", {"token": "k", "source": "network-scanner",
                                                            "condition": p["condition"]}))
    assert [c["ok"] for c in checked] == [True, False]       # Mum is home, so somebody is


def test_ready_when_started(talk):
    # the skill says so when it starts, so ovos-skill-when tells it again what to watch
    got = answers(talk.bus, "ovos.when.source.ready")
    skill = type(talk.skill)(bus=talk.bus, skill_id="ovos-skill-network-scanner.emkay-voice.2")
    try:
        assert got == [{"source": "network-scanner"}]
    finally:
        skill.shutdown()


def test_it_introduces_itself_with_a_name(talk):
    got = answers(talk.bus, "ovos.when.sources.describe.response")
    talk.bus.emit(Message("ovos.when.sources.describe", {"token": "d", "lang": "en-US"}))
    assert got[-1]["examples"] == ["when someone comes home"]
    follow_mum(talk)
    talk.bus.emit(Message("ovos.when.sources.describe", {"token": "d", "lang": "da-DK"}))
    assert got[-1] == {"token": "d", "source": "network-scanner",
                       "examples": ["når Mum kommer hjem", "når nogen kommer hjem"]}
