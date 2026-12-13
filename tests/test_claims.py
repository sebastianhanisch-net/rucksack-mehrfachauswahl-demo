"""Jede Zahl der README (Tabelle „Befunde“, „Befunde und Korrekturen“, Grenzen) wird aus den eingefrorenen Zählern (`rma_daten`) berechnet und muss im README stehen;
dazu eine Gegenprobe je Absolutaussage (Sätze aus dem Aufbau getrennt von Messungen). Plattformabhängiges (Knotenzahlen, Zeiten) nur als Band."""
import time
from pathlib import Path

import pytest

import rma_constants as C
import rma_daten as DA
import rma_evaluation as E
import rma_instanzen as G

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def n(x):
    return f"{x:,}".replace(",", " ")


def p(x, nd=1):
    return f"{100 * x:.{nd}f}".replace(".", ",") + " %"


def da(x, nd):
    return f"{x:.{nd}f}".replace(".", ",")


def S(**f):
    return DA.summen(**f)


def anteil_geaendert(fam, **f):
    s = S(fam=fam, **f)
    return s["geaendert"], s["m"], s["geaendert"] / s["m"]


def alle_da(*texte):
    for t in texte:
        assert t in README, t


# --------------------------------------------------------------------------- Dominanz
def test_dominanz_aendert_nie_und_entfernt_oft():
    s = S()
    assert (s["m"], s["dom_geaendert"], s["dom_aktiv"]) == (17280, 0, 8223)
    alle_da(f"In 0 von {n(s['m'])} Instanzen; sie entfernt in {n(s['dom_aktiv'])} von {n(s['m'])}", f"Dominanz entfernt etwas in {n(s['dom_aktiv'])}")
    assert S(fam="konkav")["hull_plus"] + S(fam="konkav_einheit")["hull_plus"] == 0 and S(fam="konkav")["dom_aktiv"] + S(fam="konkav_einheit")["dom_aktiv"] == 0
    assert S(fam="konkav")["m"] + S(fam="konkav_einheit")["m"] == 5760
    alle_da("In 0 von 5 760 Instanzen", "streng konkaven Kurven")


# --------------------------------------------------------------------------- Hülle: Anteil und Verlust
@pytest.mark.parametrize("fam,name", [("s_foermig", "S-förmig"), ("gestuft", "gestuft"), ("konkav_rausch", "konkav mit Rauschen"), ("gemischt", "gemischt")])
def test_huelle_anteil_und_verlust(fam, name):
    g, m, a = anteil_geaendert(fam)
    assert m == 2880
    alle_da(f"{name} in {n(g)} von {n(m)} ({p(a)})")


def test_verlust_im_mittel_und_groesster_fall():
    for fam, mittel, gross in (("s_foermig", "0,44 %", "35,5 %"), ("gestuft", "0,29 %", "32,3 %"), ("gemischt", "0,13 %", "29,6 %"), ("konkav_rausch", "0,07 %", "5,0 %")):
        s = S(fam=fam)
        assert p(s["verlust_sum"] / s["m"], 2) == mittel and p(s["verlust_max"]) == gross
    assert "S-förmig 0,44 %, gestuft 0,29 %, gemischt 0,13 %, konkav mit Rauschen 0,07 %" in README
    assert "S-förmig 35,5 %, gestuft 32,3 %, gemischt 29,6 %, konkav mit Rauschen 5,0 %" in README
    for fam in ("konkav", "konkav_einheit"):
        assert S(fam=fam)["geaendert"] == 0 and S(fam=fam)["verlust_max"] == 0                    # Gegenprobe: bei streng konkaven Kurven gibt es keinen Verlust


def test_je_k():
    s = [p(S(fam="s_foermig", k=k)["geaendert"] / S(fam="s_foermig", k=k)["m"]) for k in DA.KS]
    g = [p(S(fam="gestuft", k=k)["geaendert"] / S(fam="gestuft", k=k)["m"]) for k in DA.KS]
    assert s == ["37,5 %", "27,1 %", "17,8 %", "16,4 %"] and g == ["16,1 %", "16,5 %", "11,7 %", "15,8 %"]
    alle_da("S-förmig 37,5 % (k = 5), 27,1 % (10), 17,8 % (20), 16,4 % (30)", "gestuft 16,1 %, 16,5 %, 11,7 %, 15,8 % (nicht monoton)")
    assert not all(a > b for a, b in zip(g, g[1:]))                                               # „nicht monoton“ ist wahr
    assert all(float(a[:-2].replace(",", ".")) > float(b[:-2].replace(",", ".")) for a, b in zip(s, s[1:]))
    v5, v30 = (S(fam="s_foermig", k=k) for k in (5, 30))
    assert (p(v5["verlust_sum"] / v5["m"], 2), p(v30["verlust_sum"] / v30["m"], 3)) == ("1,48 %", "0,015 %")
    alle_da("S-förmig 1,48 % (k = 5) bis 0,015 % (k = 30)", "37,5 % auf 16,4 %")
    for fam in ("konkav_rausch", "gemischt"):                                                        # „sinkt mit k“ gilt für diese beiden
        w = [S(fam=fam, k=k)["geaendert"] / S(fam=fam, k=k)["m"] for k in DA.KS]
        assert all(a > b for a, b in zip(w, w[1:])), fam
    for fam in ("s_foermig", "gestuft", "konkav_rausch", "gemischt"):                                # der mittlere Verlust sinkt in allen vier Familien (README, App)
        v = [S(fam=fam, k=k)["verlust_sum"] / S(fam=fam, k=k)["m"] for k in DA.KS]
        assert all(a > b for a, b in zip(v, v[1:])), fam
    alle_da("der mittlere Verlust sinkt in allen vier Familien")


def test_gemischt_reihen_und_vorab_regel():
    a, b = (S(reihen=(r,), fam="gemischt") for r in "AB")
    assert (p(a["geaendert"] / a["m"]), p(b["geaendert"] / b["m"])) == ("10,7 %", "8,7 %")
    alle_da("Reihe A 10,7 %, Reihe B 8,7 %")
    rein = [S(fam=f)["geaendert"] / S(fam=f)["m"] for f in DA.REIN]
    assert sum(x >= 0.10 for x in rein) >= 2                                                         # vorab gesetzte Regel erfüllt
    assert [p(x) for x in rein][1:] == ["24,7 %", "15,0 %"]
    assert S()["geaendert"] == 1965                                                                    # nur zur Kontrolle der Summe über alle Familien


# --------------------------------------------------------------------------- Schranke
def test_startwerte():
    t = DA.startwert_tabelle()
    namen = {"0": "Startwert 0", "Hälfte von z*": "Hälfte des Optimums", "90 % von z*": "90 % des Optimums", "Greedy abgerundet": "Greedy abgerundet",
             "Greedy mit Weiterfüllen": "Greedy mit Weiterfüllen", "Hüllen-DP": "Hüllen-DP", "Optimum z*": "Optimum"}
    assert set(t) == set(namen) and all(v["n"] == 720 for v in t.values())
    erw = {"0": "1,2 %", "Hälfte von z*": "1,4 %", "90 % von z*": "10,9 %", "Greedy abgerundet": "58,0 %", "Greedy mit Weiterfüllen": "72,9 %", "Hüllen-DP": "78,7 %", "Optimum z*": "79,5 %"}
    for k, v in erw.items():
        assert p(t[k]["schranke_allein"]) == v, k
        assert f"{namen[k]} {v}" in README, k
    assert [t[k]["alle"] for k in ("0", "Hälfte von z*", "90 % von z*", "Greedy abgerundet", "Greedy mit Weiterfüllen", "Hüllen-DP", "Optimum z*")] == [0, 0, 0, 171, 172, 173, 173]
    alle_da("Von 720 Instanzen: 0 (Startwert 0, Hälfte, 90 %), 171 (Greedy abgerundet), 172 (mit Weiterfüllen), 173 (Hüllen-DP und Optimum)")
    assert [p(t[k]["zellen"]) for k in ("0", "Greedy mit Weiterfüllen", "Optimum z*")] == ["87,2 %", "22,8 %", "16,8 %"]
    alle_da("Startwert 0 87,2 %, Greedy mit Weiterfüllen 22,8 %, Optimum als Startwert 16,8 %")
    # Absolutaussage „Der Zielwert ging nie verloren“: im Test der Schranke (test_oracle, test_verdicts) belegt; die Zahl der Läufe ist eingefroren
    assert all(v["schwer_sum"] / v["n"] < 0.02 for v in DA.lade()["start"]["startwerte"].values())
    # „Die Schranke streicht nur so viel, wie der Startwert hergibt“: monoton in der Reihenfolge der Startwerte
    reihe = [t[k]["schranke_allein"] for k in ("0", "Hälfte von z*", "90 % von z*", "Greedy abgerundet", "Greedy mit Weiterfüllen", "Hüllen-DP", "Optimum z*")]
    assert reihe == sorted(reihe)


def test_reihen_zellen_und_schranke():
    s = S()
    assert [p(s[a] / s["zellen_voll"]) for a in ("zellen_und", "zellen_hull", "g_zellen", "h_zellen")] == ["85,9 %", "68,9 %", "24,7 %", "19,3 %"]
    assert (p(s["g_schr"] / s["g_uebrig"]), p(s["h_schr"] / s["h_uebrig"])) == ("77,5 %", "82,7 %")
    alle_da("Dominanz 85,9 %, Hülle 68,9 %, Greedy-Start 24,7 %, Hüllen-DP-Start 19,3 %", "Greedy-Start 77,5 %, mit Hüllen-DP-Start 82,7 %")


def test_groesste_instanz():
    a, b = S(reihen=("A",)), S(reihen=("B",))
    assert (a["max_zellen"], a["max_zellen_N"], a["max_zellen_c"]) == (1826880, 220, 8303)
    assert (b["max_zellen"], b["max_zellen_N"], b["max_zellen_c"]) == (1726560, 220, 7847)
    assert a["max_zellen"] == a["max_zellen_N"] * (a["max_zellen_c"] + 1)                                # Zellen = Stufen × (c + 1)
    alle_da("1 826 880 DP-Zellen (220 Stufen, c = 8 303) in Reihe A, 1 726 560 (220 Stufen, c = 7 847) in Reihe B")


# --------------------------------------------------------------------------- Greedy
def test_greedy_je_schrittweite():
    t = DA.schrittweiten_tabelle()
    for sw in ("einheit", "gleich_2", "gleich_5"):
        assert t[sw][:3] == (360, 360, 360) and t[sw][3] == 0
    assert t["klassenweise"][:2] == (176, 275) and t["zufall_1_3"][:2] == (188, 259) and t["zufall_1_20"][:2] == (53, 129)
    assert all(v[2] == 360 for v in t.values())
    alle_da("176 (48,9 %) abgerundet, 275 (76,4 %) mit Weiterfüllen", "188 (52,2 %) und 259 (71,9 %)", "53 (14,7 %) und 129 (35,8 %)", "360 von 360")
    for ab, wf, m, _ in (t["klassenweise"], t["zufall_1_3"], t["zufall_1_20"]):
        assert ab < wf < m                                                                           # ohne gleiche Schrittweite: nicht immer exakt
    assert (p(176 / 360), p(275 / 360), p(188 / 360), p(259 / 360), p(53 / 360), p(129 / 360)) == ("48,9 %", "76,4 %", "52,2 %", "71,9 %", "14,7 %", "35,8 %")


def test_greedy_satz_skalierung_an_zufallsinstanzen():
    """Gleiche Schrittweite w: dieselbe Wahl wie die Einheitsaufgabe mit Kapazität ⌊c ÷ w⌋ (Satz, kein Befund)."""
    import rma_dp
    import rma_lp as LP
    import rma_dominanz as D
    from rma_rng import SplitMix64, mix_seed
    for j in range(30):
        klassen, c = G.instanz_schritt("gleich_5", 6, 5, SplitMix64(mix_seed(5, j)))
        und, hul = D.reduziere(klassen)
        st = LP.schritte(D.teilklassen(klassen, hul))
        z = rma_dp.loese(klassen, c)[0]
        assert LP.greedy_ganzzahlig(st, c, False) == z


# --------------------------------------------------------------------------- MILP, Prüfmarken, Voreinstellungen
def test_milp_zahlen():
    m = DA.lade()["milp"]["reihen"]
    for r in "AB":
        v = m[r]
        assert v["n"] == v["status0"] == v["gleich_dp"] == v["lp_gleich"] == v["frac_eine_klasse"] == 1080
        assert sorted(set(v["knoten_median_je_fam_k"])) == [1.0] and len(v["knoten_median_je_fam_k"]) == 24
    assert (m["A"]["frac"], m["B"]["frac"]) == ({"0": 271, "1": 0, "2": 809, "mehr": 0}, {"0": 268, "1": 0, "2": 812, "mehr": 0})
    alle_da("1 080 von 1 080 je Reihe", "Knoten im Median 1 in allen 24 Zellen je Reihe", "(A 271 und 809, B 268 und 812)")
    # Knotenzahlen im Maximum sind plattformabhängig: nur als Band (README nennt 39 und 13 als gemessen)
    assert 1 <= m["A"]["knoten_max"] <= 200 and 1 <= m["B"]["knoten_max"] <= 200
    alle_da("Maximum 39 (A) und 13 (B)")
    assert (m["A"]["knoten_max"], m["B"]["knoten_max"]) == (39, 13)


def test_preset_verteilungen_in_der_readme():
    erw = {"S-förmig, 10 Maßnahmen": 99, "Schwellen (gestuft), 10 Maßnahmen": 94, "Konkav mit Rauschen, 10 Maßnahmen": 99}
    for name, soll in erw.items():
        assert DA.preset_verteilung(name)[1]["HUELLE_VERLIERT"] == soll
    assert DA.preset_verteilung("Alle konkav (Gegenfall)")[1] == {"NICHTS_GESTRICHEN": 100}
    assert DA.preset_verteilung("Greedy: gleiche Schrittweite")[1] == {"ALLE_EXAKT": 100} and DA.preset_verteilung("Greedy: verschiedene Schrittweiten")[1] == {"ABWEICHUNG": 100}
    alle_da("S-förmig „ändert das Optimum“ in 99 von 100 Seeds, Schwellen 94, konkav mit Rauschen 99", "in 100 von 100")
    geaendert = [DA.preset_verteilung(k)[2][0]["geaendert"] for k in erw]
    assert geaendert == [11, 5, 6]
    alle_da("S-förmig 11 von 30 verändert (Plan: 7), Schwellen 5 (Plan: 3), konkav mit Rauschen 6 (Plan: 9)")
    kat = DA.preset_verteilung("Zeigefall: S-förmig, 30 Maßnahmen")[1]
    assert kat["HUELLE_VERLIERT"] == 79
    alle_da("79 von 100 Seeds")


def test_pruefmarken():
    d = DA.lade()
    assert d["reihen"]["A"]["je_zelle"] == 40 and len(d["reihen"]["A"]["zellen"]) * 40 == 8640
    alle_da("103 680 Prüfungen, 0 Fehler", "2 Reihen A und B zu je 8 640".replace("2 Reihen", "Zwei Reihen"))


def test_mini_haus_zahlen_der_readme():
    a = E.mini_analyse()
    assert (a.z, a.z_hull) == (14, 13)
    for start, soll in ((13, 5), (0, 1)):
        r = E.schranke_auswerten(a, start)
        assert r["gestrichen"] == soll and r["uebrig"] == 10, start                                 # 10 = Stufen nach der Dominanz
    alle_da("Budget 5, Optimum 14; ohne die Stufen unter der Hülle nur 13", "Mit Startwert 13 fallen 5 von 10 Stufen", "mit Startwert 0 eine")


def test_rechenzeit_je_klick_als_band():
    """Größter Satz der Oberfläche (30 Instanzen, k = 30, φ = 0,9, Aufwandszuwachs 100): höchstens 10 s, das Ziel der Playbooks; lokal Sekundenbruchteile."""
    t0 = time.perf_counter()
    for fam in G.FAMILIEN:
        E.satz_streichen(fam, C.K_MAX, 9, 100, 1)
    assert (time.perf_counter() - t0) / len(G.FAMILIEN) < 10
