#!/usr/bin/env python3
"""Tests voor de negeerlijst van de ingest-achterstand in vault-status.py.

Aanleiding: op 16 december 2026 kwam er een leeg presentatiesjabloon in
ClaudeVault/raw/ te staan. Dat is geen kennisbron en krijgt dus nooit een
bronpagina, maar het dashboard rekende het wel als ingest-achterstand — en een
statusregel die permanent rood staat, wordt niet meer gelezen.

Deze tests bewaken dat de negeerlijst werkt én dat hij niet te veel negeert:
een echt onverwerkt bestand hoort gewoon in de achterstand te blijven staan.

Draai met: python3 tests/test_raw_ignore.py   (of tests/run-tests.sh)
"""
import importlib.util
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
TOOLKIT = os.path.dirname(HIER)
SCRIPT = os.path.join(TOOLKIT, "scripts", "vault-status.py")

sys.path.insert(0, HIER)
import fixture_vault  # noqa: E402

fails = []


def check(naam, kreeg, wilde):
    if kreeg != wilde:
        fails.append(f"{naam}\n   kreeg: {kreeg!r}\n   wilde: {wilde!r}")
        print(f"FAIL {naam}")
    else:
        print(f"ok   {naam}")


def laad(root):
    """Laad vault-status.py opnieuw met $VAULT_ROOT op de fixture.

    Het script bepaalt ROOT/RAW/RAW_IGNORE op importtijd, dus voor elke
    variant van de negeerlijst is een verse import nodig.
    """
    os.environ["VAULT_ROOT"] = root
    spec = importlib.util.spec_from_file_location("vstatus_" + str(id(root)), SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def schrijf(pad, tekst):
    os.makedirs(os.path.dirname(pad), exist_ok=True)
    with open(pad, "w", encoding="utf-8") as fh:
        fh.write(tekst)


root = fixture_vault.bouw()
try:
    # een onverwerkt bestand en een sjabloon, beide zonder bronpagina
    schrijf(os.path.join(root, "raw", "Nieuw rapport.pdf"), "")
    schrijf(os.path.join(root, "raw", "Presentatie leeg.pptx"), "")

    # 1. zonder negeerlijst staan ze allebei in de achterstand
    m = laad(root)
    backlog, genegeerd = m.ingest_backlog()
    check("zonder lijst: beide in achterstand",
          backlog, ["Nieuw rapport.pdf", "Presentatie leeg.pptx"])
    check("zonder lijst: niets genegeerd", genegeerd, [])

    # 2. met de exacte bestandsnaam op de lijst
    schrijf(os.path.join(root, "scripts", "raw-ignore.txt"),
            "# commentaarregel\n\nPresentatie leeg.pptx\n")
    m = laad(root)
    backlog, genegeerd = m.ingest_backlog()
    check("exacte naam: sjabloon weg uit achterstand", backlog, ["Nieuw rapport.pdf"])
    check("exacte naam: sjabloon als genegeerd gemeld",
          genegeerd, ["Presentatie leeg.pptx"])

    # 3. commentaar en lege regels tellen niet mee als patroon
    check("commentaar is geen patroon",
          m.raw_ignore_patterns(), ["Presentatie leeg.pptx"])

    # 4. een glob werkt ook
    schrijf(os.path.join(root, "scripts", "raw-ignore.txt"), "*.pptx\n")
    m = laad(root)
    backlog, genegeerd = m.ingest_backlog()
    check("glob: alle pptx genegeerd", backlog, ["Nieuw rapport.pdf"])

    # 5. een bestand DAT een bronpagina heeft blijft buiten beide lijsten
    check("verwerkt bestand niet gemeld",
          fixture_vault.SOURCE_RAW in backlog + genegeerd, False)

    # 6. een lege lijst negeert niets (regressie: een leeg bestand mocht geen
    #    leeg patroon opleveren dat op alles matcht)
    schrijf(os.path.join(root, "scripts", "raw-ignore.txt"), "\n#  \n\n")
    m = laad(root)
    backlog, genegeerd = m.ingest_backlog()
    check("lege lijst: niets genegeerd", genegeerd, [])
    check("lege lijst: achterstand compleet",
          backlog, ["Nieuw rapport.pdf", "Presentatie leeg.pptx"])
finally:
    fixture_vault.ruim_op(root)

print()
if fails:
    print("=== GEFAALD ===")
    for f in fails:
        print(f)
    sys.exit(1)
print("=== alles geslaagd ===")
