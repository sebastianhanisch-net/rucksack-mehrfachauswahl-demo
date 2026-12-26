# Mehrfachauswahl-Rucksack: Dominanz ist verlustfrei, die LP-Hülle nicht – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-rucksack-mehrfachauswahl-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Repo: `github.com/sebastianhanisch-net/rucksack-mehrfachauswahl-demo`. Stück 3 der Rucksack-Familie (die anderen Stücke heißen `rucksack-core-demo`, `rucksack-mehrdimensional-demo`, `rucksack-quadratisch-demo`, `teilsumme-gitter-demo`). Alle Instanzen sind erfunden.

## Warum dieses Problem

Aus jeder von mehreren Maßnahmen (Dämmung, Fenster, Heizung …) wird genau eine Stufe gewählt, jede Stufe hat einen Aufwand und eine Wirkung, und der Gesamtaufwand ist durch ein Budget begrenzt. Das ist der Mehrfachauswahl-Rucksack (Multiple-Choice-Rucksack, MCKP). Kernfrage: **Welche Stufen darf man vor dem Rechnen streichen, ohne das Optimum zu verändern, und welche nur für die lineare Relaxation (LP)?** Das Streichen beherrschter Stufen (Dominanz) ist verlustfrei; das Streichen aller Stufen unter der oberen Hülle ist es nur für das LP, für die ganzzahlige Aufgabe nicht.

## Modell

Klassen = Maßnahmen, Stufen = Gegenstände, je Klasse eine Nullstufe (Aufwand 0, Wirkung 0), genau eine Stufe je Klasse, Summe der Aufwände höchstens c, Summe der Wirkungen maximal, Wirkungen ganzzahlig. Das Budget ist c = ⌊φ · Summe der größten Aufwände⌋. Der MCKP ist schwach NP-schwer: Er verallgemeinert den 0/1-Rucksack und ist mit Dynamischer Programmierung pseudopolynomiell lösbar (siehe Literatur, Pawlewicz). Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.

* **Beherrscht (IP-Dominanz):** Stufe i wird von j derselben Maßnahme beherrscht, wenn j nicht mehr Aufwand und nicht weniger Wirkung hat (bei identischen Stufen bleibt die erste).
* **LP-beherrscht:** Von den unbeherrschten Stufen liegt i auf oder unter einer Strecke zwischen einer leichteren und einer schwereren Stufe; übrig bleiben die Ecken der oberen **Hülle**.
* **Schrankentest (Variablenfixierung):** Für Stufe i gilt die Schranke p_i + LP(übrige Maßnahmen, c − w_i). Ist ihr abgerundeter Wert höchstens der Wert einer **erreichbaren** Startlösung, fällt die Stufe. Der Zielwert bleibt, die optimale Lösung selbst kann mit herausfallen; ein Startwert über dem Optimum wird abgelehnt.
* **Zähleinheiten:** Instanzen („k von m“), Anteile von Stufen, DP-Zellen (Stufen × (c + 1), ohne Abkürzung, die Schranken-LPs sind nicht mitgezählt). Verlust der Hülle = (z* − z_Hülle) ÷ z*.
* **Erfundene Familien von Kurven:** konkav (hier streng konkav: Steigung je Stufe ganzzahlig und streng fallend), konkav mit Einheitsschritten, konkav mit ±5 % Rauschen, S-förmig, gestuft (Schwellen), gemischt; 3 bis 8 Stufen über der Nullstufe, Aufwandszuwachs je Stufe zufällig von 1 bis dwmax mit dwmax = 5, 20 oder 100; φ = 0,2; 0,5; 0,8. Ein anderer Erzeuger gäbe andere Anteile.

## Methodik

Vier Experimente, alle im Browser einstellbar: (1) Dominanz und Hülle streichen, Optimum mit und ohne gestrichene Stufen; (2) Greedy auf der Hülle gegen das Optimum, mit der Schrittweite als Regler; (3) Schrankentest je nach Startwert (Mini-Haus als Handbeispiel mit Stufen von Hand); (4) Mini-Haus mit Budgetregler, LP gegen ganzzahliges Optimum. Die Optima rechnet eine Dynamische Programmierung über das Budget. Gegenproben: Aufzählung aller Kombinationen, die Definitionen von Dominanz und Hülle als eigene Prüfer, HiGHS (MILP und LP) und `scipy.optimize.linprog`. Die Zufalls-Seeds der Oberfläche liegen unter 100 000, die Mess-Seeds der eingefrorenen Reihen darüber (A 100001, B 100002; Zufallsgenerator SplitMix64).

## Befunde (gemessen, keine Behauptungen)

Zwei Reihen A und B zu je 8 640 Instanzen (6 Familien × 4 Maßnahmenzahlen k = 5, 10, 20, 30 × 3 φ × 3 Aufwandszuwächse × 40), zusammen 17 280; Prüfzähler des Erzeugungslaufs: 103 680 Prüfungen, 0 Fehler (die Neurechnung mit `--check` zählt nach einem anderen Schema). Die Datei `rma_eingefroren.json` hält alle Zähler; `tests/test_claims.py` rechnet jede Zahl dieser Tabelle aus ihr nach, `tests/test_daten.py` rechnet Stichproben neu.

| Frage | Befund (Voraussetzung: erfundene Instanzen, 3 bis 8 Stufen je Maßnahme über der Nullstufe, ganzzahlige Wirkung) | Test |
|---|---|---|
| Ändert die Dominanz das Optimum? | In 0 von 17 280 Instanzen; sie entfernt in 8 223 von 17 280 überhaupt eine Stufe | `test_claims`, `test_oracle_mehrfachauswahl` |
| Streicht die Hülle bei streng konkaven Kurven etwas? | In 0 von 5 760 Instanzen (konkav und konkav mit Einheitsschritten, Steigung je Stufe streng fallend); Folge des Aufbaus. Bei gleichen Steigungen benachbarter Stufen würde die Hülle die mittlere Stufe streichen | `test_claims`, `test_oracle_mehrfachauswahl` |
| Ändert die Hülle das Optimum (nur für das LP verlustfrei)? | S-förmig in 711 von 2 880 (24,7 %), gestuft in 433 von 2 880 (15,0 %), konkav mit Rauschen in 542 von 2 880 (18,8 %), gemischt in 279 von 2 880 (9,7 %) | `test_claims` |
| Wie groß ist der Verlust? | Im Mittel über alle Instanzen S-förmig 0,44 %, gestuft 0,29 %, gemischt 0,13 %, konkav mit Rauschen 0,07 %; größter Einzelfall S-förmig 35,5 %, gestuft 32,3 %, gemischt 29,6 %, konkav mit Rauschen 5,0 % | `test_claims` |
| Wie hängt das von k ab? | S-förmig 37,5 % (k = 5), 27,1 % (10), 17,8 % (20), 16,4 % (30); gestuft 16,1 %, 16,5 %, 11,7 %, 15,8 % (nicht monoton); Verlust im Mittel S-förmig 1,48 % (k = 5) bis 0,015 % (k = 30) | `test_claims` |
| Was streicht die Schranke je nach Startwert? (720 Instanzen, Aufwandszuwachs 20) | Anteil der von der Schranke gestrichenen unter den nach der Dominanz übrigen Stufen: Startwert 0 1,2 %, Hälfte des Optimums 1,4 %, 90 % des Optimums 10,9 %, Greedy abgerundet 58,0 %, Greedy mit Weiterfüllen 72,9 %, Hüllen-DP 78,7 %, Optimum 79,5 %. Der Zielwert ging nie verloren | `test_claims` |
| Wie oft fallen alle Stufen? | Von 720 Instanzen: 0 (Startwert 0, Hälfte, 90 %), 171 (Greedy abgerundet), 172 (mit Weiterfüllen), 173 (Hüllen-DP und Optimum) | `test_claims` |
| Was spart das an DP-Zellen? | Zellen ÷ volle DP: Startwert 0 87,2 %, Greedy mit Weiterfüllen 22,8 %, Optimum als Startwert 16,8 % (ohne die Schranken-LPs) | `test_claims` |
| Wie sieht das in den 17 280 Reihen-Instanzen aus? | Zellen ÷ volle DP: Dominanz 85,9 %, Hülle 68,9 %, Greedy-Start 24,7 %, Hüllen-DP-Start 19,3 %; die Schranke allein streicht mit Greedy-Start 77,5 %, mit Hüllen-DP-Start 82,7 % der übrigen Stufen | `test_claims` |
| Ist Greedy auf der Hülle exakt (konkav, je 360 Instanzen)? | Bei gleicher Schrittweite in allen Maßnahmen (Schritt 1, 2 oder 5): 360 von 360, abgerundet und mit Weiterfüllen. Je Maßnahme eine Schrittweite 1 bis 3: 176 (48,9 %) abgerundet, 275 (76,4 %) mit Weiterfüllen; je Schritt zufällig 1 bis 3: 188 (52,2 %) und 259 (71,9 %); zufällig 1 bis 20: 53 (14,7 %) und 129 (35,8 %) | `test_claims`, `test_oracle_mehrfachauswahl` |
| Wie groß war die größte Instanz? | 1 826 880 DP-Zellen (220 Stufen, c = 8 303) in Reihe A, 1 726 560 (220 Stufen, c = 7 847) in Reihe B | `test_claims` |
| MILP und LP (Teilmenge: je 5 Instanzen je Zelle, 1 080 je Reihe) | HiGHS optimal und gleich der DP in 1 080 von 1 080 je Reihe; der LP-Wert der Hülle gleich dem LP-Wert des vollen Modells in 1 080 von 1 080; Knoten im Median 1 in allen 24 Zellen je Reihe; die Simplex-Basislösung des LP hat 0 oder 2 gebrochene Variablen (A 271 und 809, B 268 und 812), bei zwei immer in einer Klasse | `test_claims`, `test_daten` |
| Voreinstellungen (Zufalls-Seeds 1 bis 100) | S-förmig „ändert das Optimum“ in 99 von 100 Seeds, Schwellen 94, konkav mit Rauschen 99, Gegenfall alle konkav „nichts gestrichen“ in 100 von 100; Greedy bei gleicher Schrittweite „alle exakt“ in 100 von 100, bei verschiedenen Schrittweiten „weicht ab“ in 100 von 100 | `test_presets`, `test_claims` |

Zahlen aus dem Mini-Haus (Handbeispiel von Hand gerechnet, `tests/test_handbeispiel.py`): Budget 5, Optimum 14; ohne die Stufen unter der Hülle nur 13. Mit Startwert 13 fallen 5 von 10 Stufen durch die Schranke, mit Startwert 0 eine.

## Befunde und Korrekturen gegenüber dem Plan

Der Plan nannte Erwartungen aus den Messungen der Planer (andere Mess-Seeds 30001 und 30002); alles wurde neu gemessen (Seeds 100001 und 100002). Die Kernbotschaft hält, die Zahlen weichen ab:

* Hülle ändert das Optimum: S-förmig 24,7 % (Plan 26 bis 27 %), gestuft 15,0 % (Plan 15 bis 17 %), konkav mit Rauschen 18,8 % (Plan 17 bis 20 %), gemischt 9,7 % (Reihe A 10,7 %, Reihe B 8,7 %; Plan: um 10 %). Die vorab gesetzte Regel (mindestens 10 % in zwei der drei reinen Familien) ist erfüllt.
* Verlust im Mittel: gestuft 0,29 % liegt knapp unter der im Plan genannten Spanne 0,3 bis 0,5 %; der größte Einzelfall ist 35,5 % (Plan: 33 bis 48 %).
* Je k: der Anteil sinkt bei S-förmigen Kurven (37,5 % auf 16,4 %), bei gestuften **nicht** (16,1 %, 16,5 %, 11,7 %, 15,8 %). Der Satz „der Anteil sinkt mit k“ gilt hier nur für S-förmig, konkav mit Rauschen und gemischt; der mittlere Verlust sinkt in allen vier Familien.
* Dominanz entfernt etwas in 8 223 (Plan: 8 226). Greedy-Start: alle Stufen fallen in 171 von 720 Instanzen (Plan: 160), Startwert 0 streicht 1,2 % (Plan: 1,1 %).
* Greedy ohne gleiche Schrittweite (abgerundet): 48,9 % (je Maßnahme 1 bis 3), 52,2 % (je Schritt 1 bis 3), 14,7 % (1 bis 20); Plan 55, 51 und 11 %. „Einheitsschritte nötig“ ist widerlegt, „gleiche Schrittweite in allen Maßnahmen“ genügt; ob sie nötig ist, ist nicht gemessen.
* Größte Instanz 1 826 880 Zellen (Plan 1 778 328). Knoten im Maximum 39 (A) und 13 (B) statt 63 und 47; das MILP wurde nur an einer Teilmenge (1 080 je Reihe) gerechnet, nicht an allen 8 640.
* Voreinstellungen bei Zufalls-Seed 1: S-förmig 11 von 30 verändert (Plan: 7), Schwellen 5 (Plan: 3), konkav mit Rauschen 6 (Plan: 9). Der „Zeigefall“ S-förmig mit k = 30 liegt bei 79 von 100 Seeds im Verdikt „ändert das Optimum“ (Plan: 72) und ist als Effekt-Voreinstellung nicht tauglich; er steht nur in der Messung.

## Ehrliche Grenzen

* Alle Instanzen sind erfunden, ein Erzeuger, ganzzahlige Wirkungen; echte Daten könnten andere Anteile geben. Keine Aussage über Instanzen mit sehr großen Maßnahmen.
* Der Verlust der Hülle ist im Mittel klein (unter 0,5 %); die Anteile von 9,7 bis 24,7 % beschreiben, wie oft sich das Optimum ändert, nicht wie stark.
* „Hülle streicht bei streng konkaven Kurven nichts“ folgt aus dem Aufbau (Satz), es ist kein Befund; bei nur schwach konkaven Kurven (gleiche Steigungen) gilt es nicht. Ebenso die Skalierung bei gleicher Schrittweite (Einheitsaufgabe mit Kapazität ⌊c ÷ w⌋).
* Die Schranke streicht nur so viel, wie der Startwert hergibt; Schranken, die stärker sind als die LP-Hülle, sind nicht untersucht. „Höchstens zwei gebrochene Variablen“ ist ein Satz für Eckpunktlösungen; die Zählung bestätigt hier nur den Code.
* Die DP-Zellen zählen weder die Schranken-LPs noch die Kosten einer Hüllen-DP als Startwert.
* Nicht geprüft: Aussehen im Browser (Kopf, Plotly-Auswahl), Rechenzeiten in der Streamlit-Cloud (lokal ist ein Satz aus 30 Instanzen in Sekundenbruchteilen berechnet), Lauf in Docker. Die Tests laufen in der CI unter Linux.

## Verifikation

Die Suite hat 268 Tests.

* **Orakel gegen die Definition:** Aufzählung aller Kombinationen auf 216 kleinen Erzeuger-Instanzen (3 bis 5 Maßnahmen): Optimum, Dominanz und Hülle nach den Definitionen, „eine gestrichene Stufe kommt in keiner Lösung über dem Startwert vor“, Greedy ≤ DP ≤ ⌊LP⌋, MILP gegen DP, LP gegen `linprog`. Der Test zählt, dass die Regeln in diesen Proben tatsächlich streichen (sonst wären „0 Abweichungen“ ein Test ohne Streichung).
* **Handbeispiel:** Mini-Haus von Hand gerechnet (`tests/test_handbeispiel.py`).
* **Einheiten und Randfälle:** Dominanz, Hülle, DP, LP (exakt als Bruch), Schranke, Erzeuger (Klasse nur mit Nullstufe, alle Stufen schwerer als das Budget, identische und kollineare Stufen, Budget 0).
* **Verdikte:** jede Kategorie und ihre Ränder, jeder Satz an den Reglerrändern wahr.
* **Voreinstellungen:** jede Hilfe nachgerechnet gegen die eingefrorenen Seeds 1 bis 100.
* **Eingefrorene Daten:** Stichproben-Zellen und die Teile Startwerte und Schrittweiten werden neu gerechnet; `python tools/rma_make_tables.py --check` rechnet alles neu (einige Minuten, nicht Teil der Suite).
* **Oberfläche:** AppTest für Standard, jedes Preset, jede Auswahl, Reglerränder, Permalink; Layout und Footer.
* **Kopien:** `rma_rng.py` ist byte-gleich zur Vorlage der Rucksack-Familie, `rma_dp01.py` (0/1-Dynamische Programmierung) dient nur als Kreuztest.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit vier Experimenten |
| `requirements-dev.txt` | Laufzeit plus pytest und scipy (Gegenproben) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `rma_constants.py` | Regler-Grenzen, Familien, Farben, Presets mit Hilfetexten |
| `rma_daten.py`, `rma_eingefroren.json` | Zugriff auf die eingefrorenen Messreihen |
| `rma_dominanz.py` | Dominanz, Hülle, Teilklassen |
| `rma_dp.py`, `rma_dp01.py` | DP über das Budget (MCKP); 0/1-DP nur für Tests |
| `rma_evaluation.py` | Analyse einer Instanz, Sätze von Instanzen, Verdikte |
| `rma_instanzen.py`, `rma_scenario.py` | Erzeuger der Familien; Mini-Haus |
| `rma_layout.py` | Fester Kopf (Stylesheet) |
| `rma_lp.py` | LP-Wert über die Hülle, Greedy, exakte Ganzzahl-Schranke |
| `rma_presets.py` | Permalink, Voreinstellungen, Zufalls-Seed-Knopf |
| `rma_pruefer.py` | Prüfer und Aufzählung nach den Definitionen |
| `rma_rng.py` | SplitMix64 (Kopie der Vorlage) |
| `rma_schranken.py` | Schrankentest mit Startwert |
| `rma_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `tools/rma_make_tables.py` | Erzeugt und prüft `rma_eingefroren.json` |
| `tools/rma_zeige_daten.py`, `tools/rma_zeit.py` | Kennzahlen ausgeben, Rechenzeit je Klick messen |
| `tests/` | Orakel, Einheiten, Verdikte, Voreinstellungen, Daten, Claims, AppTest, Layout, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* Kein Branch-and-Bound und kein Kern-Algorithmus: die Optima kommen aus der DP, das MILP ist nur Gegenprobe.
* Keine Schranken stärker als die LP-Hülle, keine Instanzen mit sehr großen Maßnahmen, keine echten Daten.
* Kein PDF-Export.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

## Urheberschaft

Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; die Prüfung ist automatisiert (Tests, Orakel, Gegenproben) und durch Stichproben des Autors ergänzt.

## Literatur

* Jakub Pawlewicz: *Multiple-Choice Knapsack with Small Items*, [arXiv:2611.15780](https://arxiv.org/abs/2611.15780) (Vorabdruck, 2026): der MCKP als Verallgemeinerung des NP-schweren 0/1-Rucksacks, das Entfernen beherrschter Stufen, die obere Hülle je Maßnahme mit einem Stapel, Greedy nach fallender Steigung und die DP über das Budget in O(nc) als pseudopolynomielles Verfahren. Stufe: Einleitung, Problemmodell und die Abschnitte zu Hülle und Greedy gelesen.
* Zi Yuan Eric Shao: *A Certifying MCKP Framework for Γ-Robust Discrete Pricing*, [arXiv:2603.18653](https://arxiv.org/abs/2603.18653) (Vorabdruck, 2026), Abschnitte 2 und 4: Für das LP genügen die Ecken der oberen Hülle, und es gibt eine optimale LP-Lösung, die höchstens in einer Maßnahme zwei Stufen mischt (dort als bekannt bezeichnet, mit Verweis unter anderem auf Dyer 1984). Stufe: die genannten Stellen gelesen.
* Barak, Berlin, Porat, Reuven Cohen, Eden, Talgam-Cohen: *Pandora’s Knapsack via Simple Policies*, [arXiv:2509.05956](https://arxiv.org/abs/2509.05956), Anhang, Lemma C.1: In einer zulässigen Basislösung des LP mischt höchstens eine Maßnahme zwei Stufen. Stufe: die genannte Stelle gelesen.
* Ältere Originalarbeiten, **nicht selbst gelesen**, hier nur nach den genannten Arbeiten: Sinha, Zoltners, *The multiple-choice knapsack problem*, Operations Research 27(3), 1979 (nach Shao eine frühe Arbeit zu LP-Relaxation und Reduktion); Dyer, *Mathematical Programming* 29, 1984 (nach arXiv:2509.05956: das LP des MCKP ist in linearer Zeit lösbar).

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
