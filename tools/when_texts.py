"""Writes each language's when_source.json – how people say "when Sofie comes
home" and "nobody is home", for rules said to ovos-skill-when.

    python tools/when_texts.py

English and Danish are the source; the rest are machine translated (see
emkay-voice/design's languages guide). {name} is a followed person's name.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "ovos_skill_network_scanner" / "locale"


def t(arrived, left, anyone, home, away, anyone_home, nobody_home):
    return {"triggers": {"arrived": arrived, "left": left, "anyone_arrived": anyone},
            "conditions": {"home": home, "away": away, "anyone_home": anyone_home, "nobody_home": nobody_home}}


TEXTS = {
    "en-US": t(["{name} comes home", "{name} gets home", "{name} arrives home", "{name} is back"],
               ["{name} leaves", "{name} leaves home", "{name} goes out"],
               ["someone comes home", "anyone comes home", "somebody comes home"],
               ["{name} is home", "{name} is at home"],
               ["{name} is not home", "{name} isn't home", "{name} is away", "{name} is out"],
               ["someone is home", "anyone is home", "somebody is home"],
               ["nobody is home", "no one is home", "nobody's home"]),
    "da-DK": t(["{name} kommer hjem", "{name} er kommet hjem"],
               ["{name} går", "{name} går hjemmefra", "{name} tager af sted", "{name} forlader huset"],
               ["nogen kommer hjem"],
               ["{name} er hjemme"],
               ["{name} ikke er hjemme", "{name} er ikke hjemme", "{name} er ude"],
               ["nogen er hjemme", "der er nogen hjemme"],
               ["ingen er hjemme", "der ikke er nogen hjemme", "der er ingen hjemme"]),
    "sv-SE": t(["{name} kommer hem"], ["{name} går", "{name} går hemifrån", "{name} åker iväg"],
               ["någon kommer hem"], ["{name} är hemma"], ["{name} inte är hemma", "{name} är inte hemma"],
               ["någon är hemma"], ["ingen är hemma"]),
    "nb-NO": t(["{name} kommer hjem"], ["{name} går", "{name} går hjemmefra", "{name} drar"],
               ["noen kommer hjem"], ["{name} er hjemme"], ["{name} ikke er hjemme", "{name} er ikke hjemme"],
               ["noen er hjemme"], ["ingen er hjemme"]),
    "de-DE": t(["{name} nach hause kommt", "{name} kommt nach hause"], ["{name} geht", "{name} das haus verlässt"],
               ["jemand nach hause kommt"], ["{name} zu hause ist", "{name} ist zu hause"],
               ["{name} nicht zu hause ist", "{name} ist nicht zu hause"],
               ["jemand zu hause ist"], ["niemand zu hause ist", "keiner zu hause ist"]),
    "nl-NL": t(["{name} thuiskomt", "{name} komt thuis"], ["{name} weggaat", "{name} gaat weg"],
               ["iemand thuiskomt"], ["{name} thuis is", "{name} is thuis"],
               ["{name} niet thuis is", "{name} is niet thuis"], ["iemand thuis is"], ["niemand thuis is"]),
    "fr-FR": t(["{name} rentre", "{name} rentre à la maison", "{name} arrive à la maison"],
               ["{name} part", "{name} sort", "{name} quitte la maison"], ["quelqu'un rentre"],
               ["{name} est à la maison"], ["{name} n'est pas à la maison", "{name} est absent", "{name} est absente"],
               ["quelqu'un est à la maison"], ["personne n'est à la maison"]),
    "es-ES": t(["{name} llega a casa", "{name} vuelve a casa"], ["{name} se va", "{name} sale de casa"],
               ["alguien llega a casa"], ["{name} está en casa"], ["{name} no está en casa"],
               ["alguien está en casa", "hay alguien en casa"], ["no hay nadie en casa", "nadie está en casa"]),
    "it-IT": t(["{name} torna a casa", "{name} arriva a casa"], ["{name} esce", "{name} esce di casa", "{name} se ne va"],
               ["qualcuno torna a casa"], ["{name} è a casa"], ["{name} non è a casa"],
               ["qualcuno è a casa", "c'è qualcuno a casa"], ["non c'è nessuno a casa", "nessuno è a casa"]),
    "pt-PT": t(["{name} chega a casa", "{name} volta para casa"], ["{name} sai", "{name} sai de casa"],
               ["alguém chega a casa"], ["{name} está em casa"], ["{name} não está em casa"],
               ["alguém está em casa", "há alguém em casa"], ["não está ninguém em casa", "ninguém está em casa"]),
    "pt-BR": t(["{name} chega em casa", "{name} volta para casa"], ["{name} sai", "{name} sai de casa"],
               ["alguém chega em casa"], ["{name} está em casa"], ["{name} não está em casa"],
               ["alguém está em casa", "tem alguém em casa"], ["não tem ninguém em casa", "ninguém está em casa"]),
    "ca-ES": t(["{name} arriba a casa", "{name} torna a casa"], ["{name} se'n va", "{name} surt de casa"],
               ["algú arriba a casa"], ["{name} és a casa"], ["{name} no és a casa"],
               ["algú és a casa", "hi ha algú a casa"], ["no hi ha ningú a casa", "ningú és a casa"]),
    "gl-ES": t(["{name} chega a casa", "{name} volve a casa"], ["{name} vaise", "{name} sae de casa"],
               ["alguén chega a casa"], ["{name} está na casa"], ["{name} non está na casa"],
               ["alguén está na casa", "hai alguén na casa"], ["non hai ninguén na casa", "ninguén está na casa"]),
    "eu-ES": t(["{name} etxera iristen denean", "{name} etxera dator"], ["{name} joaten denean", "{name} badoa"],
               ["norbait etxera iristen denean"], ["{name} etxean dago"], ["{name} ez dago etxean"],
               ["norbait etxean dago"], ["ez dago inor etxean"]),
}

# what "what can you keep an eye on?" says (ovos.when.sources.describe): the
# first with a followed person's name, the second when nobody has a name
EXAMPLES = {
    "en-US": ["when {name} comes home", "when someone comes home"],
    "da-DK": ["når {name} kommer hjem", "når nogen kommer hjem"],
    "sv-SE": ["när {name} kommer hem", "när någon kommer hem"],
    "nb-NO": ["når {name} kommer hjem", "når noen kommer hjem"],
    "de-DE": ["wenn {name} nach Hause kommt", "wenn jemand nach Hause kommt"],
    "nl-NL": ["als {name} thuiskomt", "als er iemand thuiskomt"],
    "fr-FR": ["quand {name} rentre à la maison", "quand quelqu'un rentre à la maison"],
    "es-ES": ["cuando {name} llegue a casa", "cuando alguien llegue a casa"],
    "ca-ES": ["quan {name} arribi a casa", "quan algú arribi a casa"],
    "gl-ES": ["cando {name} chegue a casa", "cando alguén chegue a casa"],
    "pt-PT": ["quando {name} chegar a casa", "quando alguém chegar a casa"],
    "pt-BR": ["quando {name} chegar em casa", "quando alguém chegar em casa"],
    "it-IT": ["quando {name} torna a casa", "quando qualcuno torna a casa"],
    "eu-ES": ["{name} etxera iristen denean", "norbait etxera iristen denean"],
}
for _lang, _examples in EXAMPLES.items():
    TEXTS[_lang]["examples"] = _examples

if __name__ == "__main__":
    for lang, texts in TEXTS.items():
        folder = ROOT / lang
        if folder.is_dir():
            (folder / "when_source.json").write_text(json.dumps(texts, ensure_ascii=False, indent=1) + "\n",
                                                     encoding="utf-8")
            print(lang)
        else:
            print("no locale folder:", lang)
