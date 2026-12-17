#!/usr/bin/env python3
"""Tests voor de documenteigenschappen van scripts/md2pdf.py.

Aanleiding: op 16 december 2026 bleek dat elk gegenereerd document de
eigenschappen van zijn gereedschap of sjabloon meedroeg. De PDF's uit md2pdf
hadden als titel de bestandsnaam *inclusief* `.pdf` en als auteur niemand; de
decks droegen "PO sync" en de namen van twee mensen uit de organisatie waar het
sjabloon vandaan kwam. Dat soort metadata reist mee als een document gedeeld
wordt, dus het moet kloppen.

Deze test leest de PDF-trailer rechtstreeks — geen extra afhankelijkheid nodig.

Draai met: python3 tests/test_md2pdf_meta.py   (of tests/run-tests.sh)
"""
import importlib.util
import os
import re
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HIER, "..", "scripts", "md2pdf.py")

mislukt = []


def check(voorwaarde, beschrijving):
    if voorwaarde:
        print(f"ok  {beschrijving}")
    else:
        print(f"FOUT {beschrijving}")
        mislukt.append(beschrijving)


def laad():
    spec = importlib.util.spec_from_file_location("md2pdf", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FIXTURE = """# Proefdocument

Een alinea, zodat er iets te zetten valt.

| Kop | Waarde |
|---|---|
| een | twee |
"""


def velden(pdf_pad):
    """Haal /Title en /Author uit de PDF, ongeacht hoe ReportLab ze codeert."""
    ruw = open(pdf_pad, "rb").read()
    uit = {}
    for naam in ("Title", "Author"):
        m = re.search(rb"/" + naam.encode() + rb"\s*\(([^)]*)\)", ruw)
        if m:
            waarde = m.group(1)
            if waarde.startswith(b"\xfe\xff"):          # UTF-16BE met BOM
                uit[naam] = waarde[2:].decode("utf-16-be", "replace")
            else:
                uit[naam] = waarde.decode("latin-1", "replace")
    return uit


def main():
    mod = laad()
    with tempfile.TemporaryDirectory() as tmp:
        md_pad = os.path.join(tmp, "proefdocument.md")
        with open(md_pad, "w", encoding="utf-8") as f:
            f.write(FIXTURE)
        pdf_pad = mod.build(md_pad)

        check(os.path.exists(pdf_pad), "build levert een .pdf op")
        v = velden(pdf_pad)
        check(v.get("Title") == "proefdocument",
              "de titel is de bestandsnaam zonder extensie")
        check(not (v.get("Title") or "").endswith(".pdf"),
              "de extensie staat niet in de titel")
        check(v.get("Author") == mod.AUTEUR,
              "de auteur is de vaulteigenaar")
        check(mod.AUTEUR == os.environ.get("VAULT_AUTEUR", "Herman Mommersteeg"),
              "de auteursnaam is te overschrijven met $VAULT_AUTEUR")

    print()
    if mislukt:
        print(f"=== {len(mislukt)} check(s) gefaald ===")
        return 1
    print("=== md2pdf-eigenschappen: alles geslaagd ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
