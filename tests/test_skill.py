"""Checks that run without OpenVoiceOS running: `pytest`.

The skill talks to ovos-PHAL-plugin-network-scanner; here both are on one fake
bus, and the plugin looks at a fake house network - no real network is touched.
"""
import json
import re
import sys
from pathlib import Path

import pytest
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

ROOT = Path(__file__).parent.parent
PACKAGE = ROOT / "ovos_skill_network_scanner"
sys.path.insert(0, str(ROOT))
import ovos_skill_network_scanner as pkg  # noqa: E402
from ovos_skill_network_scanner import find_device, find_person, spoken_name  # noqa: E402

SKILL_ID = "ovos-skill-network-scanner.emkay-voice"
#: Emkay's languages (emkay-voice/design's languages.json) have every text. Other
#: languages come one file at a time from OVOS Localize, so they may be partial.
LANGS = ["ca-ES", "da-DK", "de-DE", "en-US", "es-ES", "eu-ES", "fr-FR", "gl-ES", "it-IT", "nb-NO", "nl-NL",
         "pt-BR", "pt-PT", "sv-SE"]
MUM = "AA:BB:CC:00:00:01"


# ---- finding ------------------------------------------------------------------------------

def test_a_device_found_by_any_of_its_names():
    devices = [{"ip": "1", "label": "Stuen", "names": ["Stuen", "Stuen TV"]},
               {"ip": "2", "label": "HP Color LaserJet", "vendor": "Hewlett Packard"},
               {"ip": "3", "label": "printer", "hostname": "printer.lan"}]
    assert find_device(devices, "tv")["ip"] == "1"
    assert find_device(devices, "hewlett")["ip"] == "2"
    assert find_device(devices, "printer")["ip"] == "3"
    assert find_device(devices, "toaster") is None and find_device(devices, " ") is None


def test_the_printer_found_by_what_it_is():
    devices = [{"ip": "1", "label": "Stuen", "names": ["Stuen"], "kinds": ["speaker", "tv"]},
               {"ip": "2", "label": "HP Color LaserJet Pro M252n (A3FCC5)", "kinds": ["printer"]},
               {"ip": "3", "label": "Køkkenet", "names": ["Køkkenet"], "kinds": ["speaker"]}]
    words = {"printer": ["printer", "printeren"], "speaker": ["højttaler", "højttaleren"], "tv": ["tv"]}
    assert find_device(devices, "printeren", words)["ip"] == "2"
    assert find_device(devices, "the printer", {"printer": ["printer"]})["ip"] == "2"
    assert find_device(devices, "højttaleren i køkkenet", words)["ip"] == "3"
    assert find_device(devices, "højttaleren", words)["ip"] == "1"
    assert find_device(devices, "fjernsynet", words) is None


def test_names_made_fit_to_say():
    assert spoken_name("m5stack-atom-echo-a01f64") == "m5stack atom echo"
    assert spoken_name("HP Color LaserJet Pro M252n (A3FCC5)") == "HP Color LaserJet Pro M252n"
    assert spoken_name("home-assistant-voice-0a2172") == "home assistant voice"
    assert spoken_name("shelly1-98CDAC13070C") == "shelly1"
    assert spoken_name("Stuen TV") == "Stuen TV" and spoken_name("cafe-babe") == "cafe babe"


def test_a_person_found_by_name():
    people = [{"name": "Mors telefon"}, {"name": "Far"}, {"name": "Mor"}]
    assert find_person(people, "mor")["name"] == "Mor"            # exact beats "starts with"
    assert find_person(people, "far")["name"] == "Far"
    assert find_person(people, "telefon")["name"] == "Mors telefon"
    assert find_person(people, "sonia") is None


# ---- languages -----------------------------------------------------------------------------

def test_every_language_has_the_same_files_and_fields():
    first = sorted(f.name for f in (PACKAGE / "locale" / LANGS[0]).iterdir())
    fields = lambda p: sorted(set(re.findall(r"\{(\w+)\}", p.read_text())))
    for lang in LANGS[1:]:
        files = sorted(f.name for f in (PACKAGE / "locale" / lang).iterdir())
        assert files == first, lang
        for name in files:
            if name.endswith((".dialog", ".intent")):
                assert fields(PACKAGE / "locale" / lang / name) == fields(PACKAGE / "locale" / LANGS[0] / name), \
                    (lang, name)


def test_every_intent_has_ten_sentences():
    for lang in LANGS:
        for f in (PACKAGE / "locale" / lang).glob("*.intent"):
            assert len([line for line in f.read_text().splitlines() if line.strip()]) >= 10, (lang, f.name)


def test_golden_utterances_are_for_this_skill():
    files = list((ROOT / "test" / "end2end").glob("golden_utterances_*.jsonl"))
    assert len(files) == 14
    for f in files:
        for line in f.read_text().splitlines():
            row = json.loads(line)
            assert row["skill_id"] == SKILL_ID and (PACKAGE / "locale" / row["lang"] / row["intent_label"]).exists()


# ---- the skill with the plugin ---------------------------------------------------------------

class House:
    """The fake network the plugin looks at (see the plugin's own tests)."""

    def __init__(self):
        self.devices = {"192.168.1.30": (MUM, True, ["Mors iPhone"]),
                        "192.168.1.40": ("AA:BB:CC:00:00:40", True, ["HP LaserJet"])}
        self.internet = True

    def local_network(self):
        return {"ip": "192.168.1.2", "prefix": 24, "gateway": "192.168.1.1", "interface": "eth0"}

    def sweep_addresses(self, ip, prefix):
        return list(self.devices)

    def ping_many(self, ips):
        return {ip for ip in ips if self.devices.get(ip, (0, False))[1]}

    def ping(self, ip):
        return True

    def neighbours(self):
        return {ip: (d[0], "REACHABLE" if d[1] else "STALE") for ip, d in self.devices.items()}

    def reachable(self, hosts):
        return self.internet

    def scan(self):
        return {"network": self.local_network(), "at": 0,
                "devices": [{"ip": ip, "mac": d[0], "names": d[2], "label": d[2][0],
                             "kinds": ["printer"] if "LaserJet" in d[2][0] else []}
                            for ip, d in self.devices.items() if d[1]]}


@pytest.fixture
def talk(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))     # the skill's settings.json, not yours
    from ovos_phal_plugin_network_scanner import NetworkScannerPlugin
    bus = FakeBus()
    house = House()
    plugin = NetworkScannerPlugin(bus=bus, config={"data_dir": str(tmp_path)}, network=house, start=False)
    spoken = []
    bus.on("speak", lambda m: spoken.append((Message.deserialize(m) if isinstance(m, str) else m).data))
    skill = pkg.NetworkScannerSkill(bus=bus, skill_id=SKILL_ID)

    def say(handler, utterance="", **data):
        spoken.clear()
        getattr(skill, handler)(Message("intent", dict(data, utterance=utterance, lang="en-US")))
        return [s["meta"]["dialog"] for s in spoken], [s["utterance"] for s in spoken]
    say.bus, say.plugin, say.house, say.skill, say.spoken = bus, plugin, house, skill, spoken
    yield say
    skill.shutdown()
    plugin.shutdown()


def test_scan_and_find(talk):
    dialogs, said = talk("handle_scan", "scan the network")
    assert dialogs == ["scanning", "scan_result"] and "2 devices" in said[1] and "Mors iPhone" in said[1]
    dialogs, said = talk("handle_find", "is the laserjet on the network", device="laserjet")
    assert dialogs == ["found"] and "192.168.1.40" in said[0]
    assert talk("handle_find", "is the toaster on the network", device="toaster")[0] == ["not_found"]
    dialogs, said = talk("handle_find", "is the printer on the network", device="printer")
    assert dialogs == ["found"] and "HP LaserJet" in said[0]


def test_who_is_home(talk):
    assert talk("handle_who_home", "who is home")[0] == ["nobody_followed"]
    talk.plugin.follow(MUM, "Mum", "192.168.1.30")
    talk.plugin.check_presence()
    dialogs, said = talk("handle_who_home", "who is home")
    assert dialogs == ["home_list"] and "Mum" in said[0]
    assert talk("handle_is_home", "is mum home", name="mum")[0] == ["is_home_yes"]
    assert talk("handle_is_home", "is dad home", name="dad")[0] == ["not_followed"]


def test_the_internet(talk):
    assert talk("handle_internet", "is the internet working")[0] == ["internet_ok"]
    talk.house.internet = False
    for _ in range(2):
        talk.plugin.check_internet()
    assert talk("handle_internet", "is the internet down")[0] == ["internet_down_provider"]


def test_said_out_loud_only_when_turned_on(talk):
    talk.skill.settings["say_arrivals"] = "false"           # as settingsmeta keeps it
    talk.spoken.clear()
    talk.bus.emit(Message("ovos.presence.arrived", {"name": "Mum"}))
    assert talk.spoken == []
    talk.skill.settings["say_arrivals"] = True
    talk.bus.emit(Message("ovos.presence.arrived", {"name": "Mum"}))
    talk.bus.emit(Message("ovos.internet.lost", {"cause": "router"}))
    assert [s["meta"]["dialog"] for s in talk.spoken] == ["arrived", "internet_lost_router"]


def test_without_the_plugin_it_says_so(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    bus = FakeBus()
    spoken = []
    bus.on("speak", lambda m: spoken.append((Message.deserialize(m) if isinstance(m, str) else m).data))
    skill = pkg.NetworkScannerSkill(bus=bus, skill_id=SKILL_ID)
    pkg.ASK_TIMEOUT = 0.2
    try:
        skill.handle_who_home(Message("intent", {"lang": "en-US", "utterance": "who is home"}))
        assert spoken[-1]["meta"]["dialog"] == "no_scanner"
    finally:
        pkg.ASK_TIMEOUT = 5
        skill.shutdown()
