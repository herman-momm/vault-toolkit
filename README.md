# vault-toolkit

Gedeelde automatiseringsscripts voor de LLM Wiki-vaults (ClaudeVault, HistVault,
GroeneVault, …). Deze scripts bevatten geen vaultspecifieke content — alleen
generieke logica voor boeksamenvattingen, PDF-export, publicatie en
statusrapportage.

## Gebruik

Draai elk script **vanuit de root van de vault die je verwerkt**:

```bash
cd /pad/naar/<vault>                 # ClaudeVault, HistVault, GroeneVault
python3 scripts/vault-status.py --sync-sources
python3 scripts/wp-publish-draft.py exports/<bestand>.md --type knowledgebase ...
```

Dat `scripts/<naam>.py` in de vault is een **shim**: een bestand van twintig
regels zonder logica dat de implementatie hier opzoekt en aanroept. Zo is er
één implementatie, terwijl elke vault (en elke CLAUDE.md) het korte, vertrouwde
pad blijft gebruiken. De shim zoekt de toolkit in deze volgorde:

1. `$VAULT_TOOLKIT`
2. een checkout naast de vault (`<werkruimte>/vault-toolkit`)
3. `/tmp/vault-toolkit` — waar een cloud-sessie hem kloont
4. het iCloud-pad in de LLM-Workspace

In een cloud-sessie werkt hetzelfde commando dus ook, zolang stap 1 van de
dagelijkse taak de toolkit kloont:

```bash
git clone --depth 1 https://github.com/herman-momm/vault-toolkit /tmp/vault-toolkit
```

**TLS.** Alle https-aanroepen lopen via `vaultenv.tls_context()`: één plek die
een context mét certificaatcontrole oplevert en daarvoor een CA-bundel opzoekt
(`$SSL_CERT_FILE` → de standaardpaden → `certifi` → de systeembundel van macOS).
Dat is nodig omdat de python.org-build op deze Mac naar een CA-bundel wijst die
niet bestaat; de scripts zetten de controle daarom eerder uit, waardoor bij elke
aanroep een bearer-token zonder certificaatcontrole de deur uit ging. Zet
desnoods `SSL_CERT_FILE`, maar schakel de controle niet uit — `tests/test_tls.sh`
weigert code die dat doet.

**Vaultresolutie.** De scripts werken relatief aan de vault die ze verwerken,
bepaald via `--vault` (waar ondersteund), anders `$VAULT_ROOT` — die de shim
zelf zet op zijn eigen vault — anders de werkmap, anders de map boven het
script. Een verkeerde werkmap levert dus geen stille lege scan meer op, en de
shim werkt ook als je hem van buiten de vault aanroept.

## Scripts

| Script | Doel |
|---|---|
| `vaultenv.py` | Gedeelde vault- en credentialresolutie; door de andere scripts geïmporteerd |
| `vault-status.py` | Genereert `wiki/status.md` (ingest-achterstand, linkhygiëne, drift) |
| `vault-find.py` | Zoekt door de wiki-pagina's van een vault |
| `sync-blob-inbox.py` | Haalt uploads uit de Vercel Blob-inbox naar `raw/` |
| `html2md.py` | Zet een opgehaalde HTML-pagina om naar schone Markdown |
| `pdf-outline.py` | Print de outline/structuur van een PDF |
| `epub-cover.py` | Cover-afbeelding uit een EPUB halen → `exports/covers/` |
| `book-cover.py` | Omslag voor élk boekformaat: delegeert voor EPUB, rendert pagina 1 voor PDF |
| `md2pdf.py` | Export-markdown naar huisstijl-PDF (A4, tabellen, callouts, inline afbeeldingen) |
| `md2docx.py` | Dezelfde markdown-subset naar huisstijl-Word (.docx), accentkleur `#1F3864`; koppen krijgen Word-kopstijlen met outline-niveau, dus navigatiedeelvenster en automatische inhoudsopgave werken |
| `daily-book-fallback.py` | Deel A van de dagelijkse boekpijplijn als de Claude CLI aan zijn limiet zit: samenvatting (Gemini), PDF en vault-paginas, daarna een handoff zodat Claude in deel B publiceert |
| `gemini-fallback.py` | Kale Gemini API-caller voor losse vault-taken |
| `capacities-push.py` | Capacities API: Boek-objecten, pagina's, daily note |
| `capacities-check.py` | Controleert de Capacities-credentials vóór/na een rotatie: herkomst, of de sleutel werkt, en of hij nergens in de vijf repo's lekt |
| `fill-capacities-photos.py` | Zoekt en koppelt foto's bij Capacities-persoonobjecten |
| `wp-publish-draft.py` | Publiceert een export als WordPress-**concept** (Knowledge Base e.d.) |
| `wp-book-showcase.py` | Publiceert een boek naar de Book Showcase-plugin — **direct openbaar**, zo bedoeld |
| `wp-upload-cover.py` | Upload een cover naar de WP-mediabibliotheek, print de publieke URL |
| `daily-book-orchestrator.sh` | Kiest één vault per dag (round-robin) en start diens boekwrapper — launchd 06:00 |
| `daily-github-sync.sh` | Haalt de upload-inbox van elke vault leeg (stap 0), commit ongecommit werk en synchroniseert alle repo's met GitHub — launchd 03:00 |

De twee `.sh`-scripts worden door launchd aangeroepen via een wrapper van drie
regels in `~/.config/histvault/`, omdat launchd slecht omgaat met spaties in het
iCloud-pad. De logica staat hier, in git; de wrapper geeft alleen door.

## Geplande taken (`launchd/`)

De plists die het schema bepalen (03:00 sync, 06:00 boek, 07:15 sitecheck) en de
drie wrappers die ze aanroepen, staan in `launchd/`. Dat was tot november 2026
het enige deel van deze opzet dat alleen op het systeem bestond en in geen enkele
repo.

```bash
launchd/install.sh            # vergelijkt het systeem met git
launchd/install.sh --install  # zet alles neer en herlaadt het in launchd
launchd/install.sh --adopt    # neemt een handmatige systeemwijziging over in git
```

Zie `launchd/README.md` voor de drie lagen (plist → wrapper → logica), het
terugzetten na een schijfcrash en de twee valkuilen die het al eens misgingen:
een logpad in iCloud (stille `EX_CONFIG 78`) en de letterlijke `/Users/herman`
in de plists.

## Tests

```bash
tests/run-tests.sh        # 358 checks over 9 suites
tests/run-tests.sh -v     # met alle checks erbij
```

Regressietests voor de scripts die ongevraagd en zonder toezicht draaien: de
link-sanitizer en duplicaatwacht van `daily-book-fallback.py`, de auto-commit en
secret-rem van `daily-github-sync.sh`, de store-ID-controle van
`sync-blob-inbox.py`, de verouderingscheck op de geplande taken, het schema en
de wrappers in `launchd/`, het verbod op code die certificaatcontrole omzeilt, en
de kopstijlen van `md2docx.py` (stijl en outline-niveau erbij, directe opmaak
ongemoeid, zodat het uiterlijk van bestaande exports niet verschuift).
Op die laatste twee na werkt alles met synthetische fixtures in `/tmp` — geen
credentials, geen echte vault, en op één onschuldige mislukte API-aanroep na
geen netwerk. Zie `tests/README.md` voor de details en voor het toevoegen van
een suite.

Draai ze na elke wijziging in `scripts/`. Deze code beheert drie vaults en
commit zelfstandig, dus een stille regressie is duur: de suite is ontstaan nadat
een geautomatiseerde boekenrun 52 kapotte links achterliet.

## Credentials

`vaultenv.py` bepaalt waar een credentialbestand (`wp.env`, `capacities.env`,
`claude.env`) staat. Eerste bestand dat bestaat wint:

1. `$VAULT_<NAAM>_ENV` — bijv. `$VAULT_WP_ENV` voor `wp.env`
2. `~/.config/<vaultnaam>/<naam>.env` — per-vault override
3. `~/.config/vaults/<naam>.env` — expliciet gedeeld
4. `~/.config/histvault/<naam>.env` — historisch gedeelde locatie; hier staat
   vandaag alles, ook voor ClaudeVault en GroeneVault

Een gezette environment variable gaat altijd vóór het bestand, zodat een
cloud-sessie zonder credentialbestand gewoon werkt.

**Een Capacities-sleutel roteren.** De sleutel leeft op precies één plek,
`~/.config/histvault/capacities.env` (`CAPACITIES_TOKEN`); alle consumenten —
`capacities-push.py`, `fill-capacities-photos.py`, `daily-book-fallback.py` via
de eerste, en de twee scripts in `ClaudeVault/scripts/experiments/` — lezen hem
daar via `vaultenv.py`. De MCP-connector van Capacities staat los: die is in
`~/.claude.json` als `type: http` naar `api.capacities.io/mcp` geconfigureerd,
zonder token, en wordt door een rotatie dus niet geraakt. Na het bijwerken van
het bestand:

```bash
python3 scripts/capacities-check.py      # --no-api om de netwerkcheck te slaan
```

Die controleert de herkomst (en waarschuwt als een `CAPACITIES_TOKEN` in de
omgeving het bestand overrult), of de sleutel door de API wordt geaccepteerd, of
de geconfigureerde space ermee bereikbaar is, en of er in geen van de vijf
repo's — werkmap én volledige historie over alle refs — nog iets in de
sleutelvorm staat. Hij doet alleen GET-aanroepen en schrijft dus nooit in de
space. Dit script heeft **geen shim** in de vaults, anders dan de andere: het
bepaalt zelf welke paden het nakijkt en heeft geen vaultcontext nodig.

Voor de Vercel Blob-tokens geldt daarnaast een **vault-specifieke** naam, zodat
drie vaults in één omgeving elkaars store niet raken:
`BLOB_READ_WRITE_TOKEN_HIST` (HistVault), `..._GREEN` (GroeneVault), de
generieke naam (ClaudeVault). `sync-blob-inbox.py` valt als laatste terug op
`web/.env.local` van de vault zelf en meldt altijd welke bron het gebruikte.

## Versiebeheer tussen vaults

Eén implementatie hier, shims in de vaults — een wijziging in dit repo geldt
dus meteen voor alle vaults zonder nasynchroniseren. Dat is bewust zo gemaakt
nadat drie vaults op uiteengelopen kopieën bleken te draaien (twee met een
oudere WordPress-publicatie, één met een NFC-fix die de andere misten).

Een cloud-sessie kloont dit repo vers bij elke run naar `/tmp/vault-toolkit`;
lokaal gebruiken de shims de checkout naast de vaults, die de nachtelijke
GitHub-sync (03:00) bijwerkt.
