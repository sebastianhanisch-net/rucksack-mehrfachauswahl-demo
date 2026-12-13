"""Konstanten: Regler-Grenzen, Namen, Farben, Voreinstellungen. Die Hilfetexte der Voreinstellungen stehen unten und sind in tests/test_presets.py nachgerechnet."""

K_MIN, K_MAX, DEFAULT_K = 3, 30, 10
PHI_MIN, PHI_MAX, DEFAULT_PHI = 10, 90, 50          # Budget als Prozent der Summe der größten Aufwände (Schritte von 10)
DW_OPTIONEN = (5, 20, 100)
DEFAULT_DW = 20
SEED_MAX, DEFAULT_SEED = 99999, 1                     # Zufalls-Seeds der Oberfläche liegen unter 100000, die Mess-Seeds darüber
BUDGET_MIN, BUDGET_MAX, DEFAULT_BUDGET = 0, 9, 5      # Schieber des Experiments 4 (Mini-Haus)
EIGENER_START_MAX = 10 ** 7

FAMILIEN_NAMEN = {
    "konkav": "Konkav (abnehmender Grenznutzen)",
    "konkav_einheit": "Konkav, jeder Schritt Aufwand 1",
    "konkav_rausch": "Konkav mit Rauschen (±5 % Wirkung)",
    "s_foermig": "S-förmig (erst steigender, dann fallender Grenznutzen)",
    "gestuft": "Schwellen (Wirkung kommt sprunghaft)",
    "gemischt": "Gemischt (konkav, S-förmig, Schwellen)",
}
DEFAULT_FAMILIE = "s_foermig"

SCHRITT_NAMEN = {
    "einheit": "alle Schritte Aufwand 1",
    "gleich_2": "alle Schritte Aufwand 2",
    "gleich_5": "alle Schritte Aufwand 5",
    "klassenweise": "je Maßnahme eine Schrittweite 1 bis 3",
    "zufall_1_3": "jeder Schritt zufällig 1 bis 3",
    "zufall_1_20": "jeder Schritt zufällig 1 bis 20",
}
GLEICHE_SCHRITTWEITE = ("einheit", "gleich_2", "gleich_5")
DEFAULT_SCHRITT = "zufall_1_3"

INST3_MINI = "mini"
INST3_SATZ = "satz"
INST3_NAMEN = {INST3_SATZ: "Instanz 1 des Satzes aus Experiment 1", INST3_MINI: "Mini-Haus (Handbeispiel, Budget 5)"}

STARTWERT_NAMEN = ["0", "Hälfte von z*", "90 % von z*", "Greedy abgerundet", "Greedy mit Weiterfüllen", "Hüllen-DP", "Optimum z*", "eigene Eingabe"]
DEFAULT_START = "Greedy mit Weiterfüllen"

COLOR_BEHALTEN = "#2F6B65"
COLOR_BEHERRSCHT = "#B5651D"
COLOR_LP_BEHERRSCHT = "#4C78A8"
COLOR_SCHRANKE = "#9C2F2F"
COLOR_HUELLE = "rgba(47,107,101,0.45)"
COLOR_OPTIMUM = "#2F6B65"
COLOR_HUELLEN_OPT = "#B5651D"

STATUS_FARBEN = {
    "behalten": COLOR_BEHALTEN,
    "beherrscht": COLOR_BEHERRSCHT,
    "LP-beherrscht": COLOR_LP_BEHERRSCHT,
    "von der Schranke gestrichen": COLOR_SCHRANKE,
}

PRESET_STANDARD = "S-förmig, 10 Maßnahmen"
_BASIS = dict(fam=DEFAULT_FAMILIE, k=DEFAULT_K, phi=DEFAULT_PHI, dw=DEFAULT_DW, seed=DEFAULT_SEED, sw=DEFAULT_SCHRITT, inst3=INST3_SATZ,
              start=DEFAULT_START, eigen=0, budget=DEFAULT_BUDGET)
PRESETS = {
    PRESET_STANDARD: dict(_BASIS),
    "Schwellen (gestuft), 10 Maßnahmen": dict(_BASIS, fam="gestuft"),
    "Konkav mit Rauschen, 10 Maßnahmen": dict(_BASIS, fam="konkav_rausch"),
    "Alle konkav (Gegenfall)": dict(_BASIS, fam="konkav"),
    "Mini-Haus (Handbeispiel)": dict(_BASIS, inst3=INST3_MINI, start="eigene Eingabe", eigen=13),
    "Greedy: gleiche Schrittweite": dict(_BASIS, sw="gleich_5"),
    "Greedy: verschiedene Schrittweiten": dict(_BASIS, sw="klassenweise"),
}

# Messläufe der Voreinstellungen (tools/rma_make_tables.py, Teil presets): Experiment 1 („streichen“) und 2 („greedy“); soll = die Kategorie, die der Titel behauptet.
MESS_PRESETS = {
    "S-förmig, 10 Maßnahmen": dict(art="streichen", fam="s_foermig", k=10, phi10=5, dwmax=20, soll="HUELLE_VERLIERT"),
    "Schwellen (gestuft), 10 Maßnahmen": dict(art="streichen", fam="gestuft", k=10, phi10=5, dwmax=20, soll="HUELLE_VERLIERT"),
    "Konkav mit Rauschen, 10 Maßnahmen": dict(art="streichen", fam="konkav_rausch", k=10, phi10=5, dwmax=20, soll="HUELLE_VERLIERT"),
    "Alle konkav (Gegenfall)": dict(art="streichen", fam="konkav", k=10, phi10=5, dwmax=20, soll="NICHTS_GESTRICHEN"),
    "Zeigefall: S-förmig, 30 Maßnahmen": dict(art="streichen", fam="s_foermig", k=30, phi10=5, dwmax=20, soll=None),
    "Greedy: alle Schritte 1": dict(art="greedy", schrittweite="einheit", k=10, phi10=5, soll="ALLE_EXAKT"),
    "Greedy: gleiche Schrittweite": dict(art="greedy", schrittweite="gleich_5", k=10, phi10=5, soll="ALLE_EXAKT"),
    "Greedy: verschiedene Schrittweiten": dict(art="greedy", schrittweite="klassenweise", k=10, phi10=5, soll="ABWEICHUNG"),
    "Greedy: Schritt zufällig 1 bis 20": dict(art="greedy", schrittweite="zufall_1_20", k=10, phi10=5, soll="ABWEICHUNG"),
}

PRESET_HELP = {
    "S-förmig, 10 Maßnahmen": "Erfundene S-förmige Kurven, 10 Maßnahmen, Budget 50 %. Zufalls-Seed 1: Die Hülle ändert das Optimum in 11 von 30 Instanzen. "
                              "Über die Zufalls-Seeds 1 bis 100 lautet das Verdikt in 99 von 100 „ändert das Optimum“.",
    "Schwellen (gestuft), 10 Maßnahmen": "Kurven mit Schwellen, 10 Maßnahmen, Budget 50 %. Zufalls-Seed 1: Die Hülle ändert das Optimum in 5 von 30 Instanzen. "
                                         "Über die Zufalls-Seeds 1 bis 100: 94 von 100 „ändert das Optimum“, 5 „kein klarer Unterschied“, 1 „in dieser Stichprobe kein Effekt“.",
    "Konkav mit Rauschen, 10 Maßnahmen": "Konkave Kurven mit ±5 % Rauschen, 10 Maßnahmen, Budget 50 %. Zufalls-Seed 1: Die Hülle ändert das Optimum in 6 von 30 Instanzen. "
                                         "Über die Zufalls-Seeds 1 bis 100: 99 von 100 „ändert das Optimum“, 1 „kein klarer Unterschied“.",
    "Alle konkav (Gegenfall)": "Gegenfall: Alle Kurven streng konkav (Steigung je Stufe streng fallend), 10 Maßnahmen, Budget 50 %. Weder Dominanz noch Hülle streichen eine Stufe, bei allen Zufalls-Seeds 1 bis 100 (100 von 100).",
    "Mini-Haus (Handbeispiel)": "Experiment 3 am Mini-Haus (3 Maßnahmen, 11 Stufen, Budget 5) mit Startwert 13: Dominanz und Schranke streichen zusammen 6 von 11 Stufen, "
                                "mit Startwert 0 sind es 2 von 11. Das Optimum ist 14.",
    "Greedy: gleiche Schrittweite": "Experiment 2 mit streng konkaven Kurven, alle Schritte Aufwand 5, 10 Maßnahmen: Greedy trifft das Optimum in 30 von 30 Instanzen "
                                    "(bei allen Zufalls-Seeds 1 bis 100; bei gleicher Schrittweite ein Satz).",
    "Greedy: verschiedene Schrittweiten": "Experiment 2 mit streng konkaven Kurven, je Maßnahme eine Schrittweite 1 bis 3, 10 Maßnahmen. Zufalls-Seed 1: Greedy abgerundet trifft das Optimum "
                                          "in 19 von 30 Instanzen, mit Weiterfüllen in 22 von 30. Bei allen Zufalls-Seeds 1 bis 100 lautet das Verdikt „weicht ab“.",
}
