#!/usr/bin/env python3
"""Tests voor scripts/md2docx.py — met nadruk op de kopstijlen.

De kopstijlen zijn toegevoegd nadat bleek dat het navigatiedeelvenster van Word
en een automatische inhoudsopgave leeg bleven: de koppen hadden alleen directe
opmaak. De eis bij die wijziging was dat het uiterlijk niet verandert, en dat is
precies wat hier wordt vastgepind — stijl plus outline-niveau erbij, directe
opmaak (vet, accentkleur, puntgrootte) ongemoeid, en het font expliciet op de
runs omdat de ingebouwde kopstijlen anders Calibri Light meebrengen.

Gebruik: python3 tests/test_md2docx.py
"""

import importlib.util
import io
import os
import re
import sys
import tempfile
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HIER, "..", "scripts", "md2docx.py")

mislukt = []


def ok(beschrijving):
    print(f"ok  {beschrijving}")


def check(voorwaarde, beschrijving):
    if voorwaarde:
        ok(beschrijving)
    else:
        print(f"FOUT {beschrijving}")
        mislukt.append(beschrijving)


def laad_module():
    spec = importlib.util.spec_from_file_location("md2docx", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FIXTURE = """# Documenttitel

Een alinea met **vet** en *cursief*.

## Eerste sectie

Tekst onder de eerste sectie.

### Subsectie met `code` erin

- eerste punt
- tweede punt

1. eerste stap
2. tweede stap

| Kolom A | Kolom B |
|---|---|
| een | twee |

#### Diepe kop

## Tweede sectie

Slotalinea.
"""


def alineas(xml):
    return re.findall(r"<w:p>.*?</w:p>|<w:p [^>]*>.*?</w:p>", xml, re.S)


def main():
    mod = laad_module()

    with tempfile.TemporaryDirectory() as tmp:
        md_pad = os.path.join(tmp, "proef.md")
        with open(md_pad, "w", encoding="utf-8") as f:
            f.write(FIXTURE)
        docx_pad = mod.build(md_pad)

        check(os.path.exists(docx_pad), "build levert een .docx op")
        xml = zipfile.ZipFile(docx_pad).read("word/document.xml").decode("utf-8")
        tekst = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", xml))

        # --- inhoud blijft compleet
        check("Documenttitel" in tekst, "de documenttitel staat in het document")
        check("Diepe kop" in tekst, "een kop van vier niveaus diep gaat mee")
        check("twee" in tekst and xml.count("<w:tbl>") == 1, "de tabel is gebouwd")
        check('w:pStyle w:val="ListBullet"' in xml, "opsomming met streepjes houdt zijn stijl")
        check('w:pStyle w:val="ListNumber"' in xml, "genummerde opsomming houdt zijn stijl")

        # --- documenteigenschappen: titel = bestandsnaam, auteur = de vaulteigenaar.
        # Zonder dit erfde een .docx "python-docx" als auteur en bleef de titel leeg.
        kern = zipfile.ZipFile(docx_pad).read("docProps/core.xml").decode("utf-8")
        check("<dc:title>proef</dc:title>" in kern,
              "de titel is de bestandsnaam zonder extensie")
        check("<dc:creator>" + mod.AUTEUR + "</dc:creator>" in kern,
              "de auteur is de vaulteigenaar")
        check("python-docx" not in kern,
              "geen spoor van de bibliotheek in de eigenschappen")

        # --- kopstijlen en outline-niveaus
        stijlen = re.findall(r'w:pStyle w:val="(Title|Heading\d)"', xml)
        check(stijlen.count("Title") == 1, "de ene '#' wordt Title")
        check(stijlen.count("Heading1") == 2, "elke '##' wordt Heading 1")
        check(stijlen.count("Heading2") == 1, "elke '###' wordt Heading 2")
        check(stijlen.count("Heading3") == 1, "'####' en dieper worden Heading 3")

        kop_alineas = [p for p in alineas(xml)
                       if re.search(r'w:pStyle w:val="(Title|Heading\d)"', p)]
        check(len(kop_alineas) == 5, "alle vijf koppen zijn gestijld")

        def kop(stijl, tekstdeel):
            for p in kop_alineas:
                if f'w:val="{stijl}"' in p and tekstdeel in re.sub(r"<[^>]+>", "", p):
                    return p
            return ""

        titel = kop("Title", "Documenttitel")
        h1 = kop("Heading1", "Eerste sectie")
        h2 = kop("Heading2", "Subsectie")
        h3 = kop("Heading3", "Diepe kop")

        check('w:outlineLvl w:val="0"' in h1, "Heading 1 krijgt outline-niveau 0")
        check('w:outlineLvl w:val="1"' in h2, "Heading 2 krijgt outline-niveau 1")
        check('w:outlineLvl w:val="2"' in h3, "Heading 3 krijgt outline-niveau 2")
        check("w:outlineLvl" not in titel,
              "de titel krijgt geen outline-niveau (niet in de inhoudsopgave)")

        # --- directe opmaak blijft leidend: het uiterlijk mag niet veranderen
        check("<w:b/>" in h1 and 'w:color w:val="1F3864"' in h1 and 'w:sz w:val="28"' in h1,
              "een '##'-kop houdt vet, accentkleur en 14 pt")
        check('w:color w:val="2F4F7F"' in h2 and 'w:sz w:val="23"' in h2,
              "een '###'-kop houdt zijn eigen kleur en puntgrootte")
        check('w:sz w:val="40"' in titel, "de titel houdt 20 pt")

        # --- fonts: expliciet op de runs, behalve waar de run een eigen font heeft
        check(all("w:rFonts" in p for p in kop_alineas),
              "elke kop zet het font expliciet (geen Calibri Light uit de stijl)")
        check('w:ascii="Courier New"' in h2,
              "inline `code` in een kop houdt zijn codefont")
        check(mod.BODY_FONT in h1, "het kopfont is hetzelfde als het bodyfont")

    # --- terugval: een template zonder kopstijlen mag niet crashen
    class GeenStijlen(dict):
        def __getitem__(self, naam):
            raise KeyError(naam)

    class NepDoc:
        styles = GeenStijlen()

    class NepRun:
        class font:
            name = None

    class NepAlinea:
        runs = [NepRun()]

        def __init__(self):
            self.style = None

    alinea = NepAlinea()
    stil = io.StringIO()
    echte_stderr, sys.stderr = sys.stderr, stil  # de waarschuwing hoort hier
    try:
        mod.apply_heading_style(NepDoc(), alinea, 2)
        sys.stderr = echte_stderr
        check(alinea.style is None,
              "een template zonder kopstijlen valt terug op directe opmaak zonder fout")
    except Exception as e:  # noqa: BLE001
        sys.stderr = echte_stderr
        check(False, f"terugval zonder kopstijlen werpt {type(e).__name__}")
    check("ontbreekt in het template" in stil.getvalue(),
          "de terugval waarschuwt wel op stderr")

    print()
    if mislukt:
        print(f"=== {len(mislukt)} check(s) gefaald ===")
        return 1
    print("=== md2docx: alles geslaagd ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
