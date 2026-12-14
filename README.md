# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-network-scanner/main/icon.png' card_color='#2F6F4F' width='50' height='50' style='vertical-align:bottom'/> Network scanner


What is on your network, who is home and whether the internet works – by
voice, and said out loud when it happens. Everything stays on your own network.
Made for [Emkay](https://emkay.ai), works on any OpenVoiceOS.

## Examples

- *"Scan the network"* – *"I found 34 devices, among them the printer, the living room TV …"*
- *"Is the printer on the network?"*
- *"Who is home?"* – *"Is Mum home?"*
- *"Is the internet down?"* – and when it is, whether it is the router or the provider

## How it works

The skill only asks and speaks. The looking is done by
[ovos-PHAL-plugin-network-scanner](https://github.com/emkay-voice/ovos-PHAL-plugin-network-scanner),
which must run on a device on your network – Emkay Home, a Raspberry Pi, a PC
with OpenVoiceOS:

```
pip install ovos-skill-network-scanner ovos-PHAL-plugin-network-scanner
```

A browser can't look at the network, so Emkay in a browser can't answer these
on its own: an Emkay that shares with Emkay Home borrows them from the house
([peers](https://github.com/emkay-voice/ovos-PHAL-plugin-peers) –
`ovos.netscan`, and someone coming home or leaving). Without the plugin
anywhere, the skill says so.

**Who is home** works from devices you choose to follow. Open **On the network**
in the control panel, scan, press **Follow** on the phones and watches that go
with a person, and give each the name you use ("Mum", "Sonia"). Nothing is
followed until you do.

The plugin also tells the bus when someone comes home or leaves and when the
internet goes and comes back – so [Emkay Blocks](https://blocks.emkay.ai) can
start from it: *when Mum comes home, say welcome and turn on the light*.

## Rules about who is home

With [ovos-skill-when](https://github.com/emkay-voice/ovos-skill-when), who is home can start things: *"when Sofie comes home, remind her to take the dog out"*, *"next time Mum leaves, turn off the lights"*, *"when the front door opens and nobody is home, …"*. This skill reads that part of the sentence – a person the scanner follows, or anyone – watches it, and tells ovos-skill-when when it happens (`ovos.when.*`, see its README). The phrasings are each language's `when_source.json`.

## Settings

In the control panel, under the skill's settings:

| Setting | Default | |
| --- | --- | --- |
| Say when someone comes home or leaves | off | For the devices you follow. |
| Say when the internet goes and comes back | on | And whether it is the router or the provider. |

How long before someone counts as gone, the internet check and whether to be
told about new devices are the plugin's settings, on its page **On the network**.

## Languages

Catalan, Danish, Dutch, English, French, Galician, German, Italian, Norwegian
Bokmål, Portuguese (Brazil and Portugal), Spanish, Swedish and Basque. Swedish
and Norwegian are machine translated and only loosely read through by a native
Dane – corrections are welcome through
[OVOS Localize](https://openvoiceos.github.io/ovos-localize/).

## Category
**Information**

## Tags
#network #presence #internet #homeautomation #emkay

## Questions and ideas

Ask, share an idea or show what you made in [Smart home](https://github.com/orgs/emkay-voice/discussions/categories/smart-home) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-network-scanner/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
