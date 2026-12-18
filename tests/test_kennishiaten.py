#!/usr/bin/env python3
"""Test voor het afvinken van kennishiaten in vault-status.py.

Aanleiding: op 17 december 2026 verscheen een nieuw, openstaand kennishiaat als
afgevinkt op het dashboard. De oorzaak was een substring-controle — het hiaat
bevatte het woord "uitgesloten", en daar zit "gesloten" in. Een hiaat dat
onterecht als gesloten wordt getoond is erger dan een hiaat dat ontbreekt: het
dashboard beweert dan dat er niets meer te doen is.

Draai met: python3 tests/test_kennishiaten.py   (of tests/run-tests.sh)
"""
import importlib.util
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HIER, "..", "scripts", "vault-status.py")

mislukt = []


def check(voorwaarde, beschrijving):
    if voorwaarde:
        print(f"ok  {beschrijving}")
    else:
        print(f"FOUT {beschrijving}")
        mislukt.append(beschrijving)


def afgevinkt(regel):
    """Dezelfde logica als in vault-status.py, hier los getoetst."""
    return (regel.strip().startswith("~~")
            or regel.lower().startswith("✓")
            or re.search(r"\bgesloten\b", regel.lower()) is not None)


OPEN = [
    "De zes systemen zijn uitgesloten op haalbaarheid, niet op risico.",
    "Het dossier is afgesloten noch heropend",          # bevat 'afgesloten'
    "De kabels liggen ingesloten in een mantelbuis.",
    "Geen bronnen over implementatie-ervaringen voor CE-CT.",
    "Er is besloten dit later te bekijken.",
]
DICHT = [
    "~~PI Metrics series 2/6 t/m 6/6~~ — gesloten (juli 2026)",
    "✓ afgehandeld in november",
    "Dit hiaat is gesloten met de ingest van 3 december.",
    "GESLOTEN: de normtekst is binnen.",
]


def main():
    for r in OPEN:
        check(not afgevinkt(r), f"blijft open: {r[:48]}")
    for r in DICHT:
        check(afgevinkt(r), f"telt als gesloten: {r[:48]}")

    # het script zelf moet de woordgrens gebruiken, niet de losse substring
    bron = open(SCRIPT, encoding="utf-8").read()
    check(r'\bgesloten\b' in bron,
          "vault-status.py gebruikt de woordgrens-variant")
    check('"gesloten" in g.lower()' not in bron,
          "de oude substring-controle is weg")

    print()
    if mislukt:
        print(f"=== {len(mislukt)} check(s) gefaald ===")
        return 1
    print("=== kennishiaten: alles geslaagd ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
