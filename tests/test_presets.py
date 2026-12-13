"""Voreinstellungen: Vollständigkeit, gültige Werte, jede Hilfe am Messlauf nachgerechnet (DEMO-PLAYBOOK §11a Punkt 7).

Regel (vorab, tools/rma_make_tables.py): Eine Voreinstellung ist tauglich, wenn ihr Titel die Kategorie bei Zufalls-Seed 1 und bei mindestens 90 der Zufalls-Seeds 1 bis 100 trifft;
der Gegenfall „alle konkav“ muss bei allen 100 stimmen. Der „Zeigefall“ S-förmig mit 30 Maßnahmen war nicht tauglich und ist deshalb keine Voreinstellung."""
import pytest

import rma_constants as C
import rma_daten as DA
import rma_evaluation as E
import rma_presets as P
import rma_scenario as SC


def test_jedes_preset_hat_eine_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_presetwerte_liegen_in_den_reglergrenzen_und_optionen():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.begrenzen(spec, preset[key]) == preset[key], (name, key)


def test_standard_preset_ist_die_standardeinstellung_und_das_erste():
    assert next(iter(C.PRESETS)) == C.PRESET_STANDARD
    for key, state_key in P.PRESET_KEYS.items():
        assert C.PRESETS[C.PRESET_STANDARD][key] == P.SETTING_SPECS[state_key].default


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_permalink_wird_begrenzt():
    assert P.begrenzen(P.SETTING_SPECS["k_slider"], 999) == C.K_MAX and P.begrenzen(P.SETTING_SPECS["k_slider"], -4) == C.K_MIN
    assert P.begrenzen(P.SETTING_SPECS["fam_select"], "unsinn") is None and P.begrenzen(P.SETTING_SPECS["dw_slider"], 7) is None
    assert P.begrenzen(P.SETTING_SPECS["seed_input"], 10 ** 9) == C.SEED_MAX


def test_mess_seeds_liegen_ueber_den_seeds_der_oberflaeche():
    assert C.SEED_MAX < 100000 <= min(DA.lade()["reihen"][r]["basis"] for r in "AB")


# --------------------------------------------------------------------------- Experiment 1: Voreinstellungen am Messlauf
STREICHEN = [n for n, p in C.MESS_PRESETS.items() if p["art"] == "streichen" and n in C.PRESETS]


@pytest.mark.parametrize("name", STREICHEN)
def test_voreinstellung_streichen_trifft_ihren_titel(name):
    p, preset = C.MESS_PRESETS[name], C.PRESETS[name]
    assert (p["fam"], p["k"], p["phi10"], p["dwmax"]) == (preset["fam"], preset["k"], preset["phi"] // 10, preset["dw"]) and preset["seed"] == 1
    kat1, kats, je_seed = DA.preset_verteilung(name)
    assert kat1 == p["soll"] and kats[p["soll"]] >= 90
    if p["soll"] == "NICHTS_GESTRICHEN":
        assert kats == {"NICHTS_GESTRICHEN": 100}                                # Satz des Aufbaus: bei allen 100 Zufalls-Seeds
    # live bei Zufalls-Seed 1
    r = E.satz_streichen(p["fam"], p["k"], p["phi10"], p["dwmax"], 1)
    assert E.kategorie_streichen(r["m"], r["dom_aktiv"], r["hull_plus"], r["geaendert"], r["dom_geaendert"]) == p["soll"]
    assert r["geaendert"] == je_seed[0]["geaendert"]


def test_zeigefall_30_massnahmen_ist_als_effekt_nicht_tauglich_und_keine_voreinstellung():
    name = "Zeigefall: S-förmig, 30 Maßnahmen"
    assert name not in C.PRESETS
    kat1, kats, _ = DA.preset_verteilung(name)
    assert kats.get("HUELLE_VERLIERT", 0) < 90 and sum(kats.values()) == 100


def test_hilfetexte_experiment_1_stimmen_mit_den_messlaeufen():
    h = C.PRESET_HELP
    assert "11 von 30" in h["S-förmig, 10 Maßnahmen"] and "99 von 100" in h["S-förmig, 10 Maßnahmen"]
    assert "5 von 30" in h["Schwellen (gestuft), 10 Maßnahmen"] and "94 von 100" in h["Schwellen (gestuft), 10 Maßnahmen"]
    assert "6 von 30" in h["Konkav mit Rauschen, 10 Maßnahmen"] and "99 von 100" in h["Konkav mit Rauschen, 10 Maßnahmen"]
    assert "100 von 100" in h["Alle konkav (Gegenfall)"]
    for name, geaendert, verliert in (("S-förmig, 10 Maßnahmen", 11, 99), ("Schwellen (gestuft), 10 Maßnahmen", 5, 94), ("Konkav mit Rauschen, 10 Maßnahmen", 6, 99)):
        _, kats, je_seed = DA.preset_verteilung(name)
        assert je_seed[0]["geaendert"] == geaendert and kats["HUELLE_VERLIERT"] == verliert
    _, kats, _ = DA.preset_verteilung("Schwellen (gestuft), 10 Maßnahmen")
    assert kats["RAUSCHEN"] == 5 and kats["HUELLE_OHNE_VERLUST"] == 1 and "5 „kein klarer Unterschied“" in h["Schwellen (gestuft), 10 Maßnahmen"]


# --------------------------------------------------------------------------- Experiment 2
@pytest.mark.parametrize("name", ["Greedy: gleiche Schrittweite", "Greedy: verschiedene Schrittweiten"])
def test_voreinstellung_greedy_trifft_ihren_titel(name):
    p, preset = C.MESS_PRESETS[name], C.PRESETS[name]
    assert p["schrittweite"] == preset["sw"] and (p["k"], p["phi10"]) == (preset["k"], preset["phi"] // 10)
    kat1, kats, je_seed = DA.preset_verteilung(name)
    assert kat1 == p["soll"] and kats[p["soll"]] == 100
    r = E.satz_greedy(p["schrittweite"], p["k"], p["phi10"], 1)
    assert (r["exakt_ab"], r["exakt_wf"]) == (je_seed[0]["exakt_ab"], je_seed[0]["exakt_wf"])
    assert E.kategorie_greedy(r["m"], r["exakt_ab"], r["exakt_wf"]) == p["soll"]


def test_hilfetexte_experiment_2():
    h = C.PRESET_HELP
    assert "30 von 30" in h["Greedy: gleiche Schrittweite"] and DA.preset_verteilung("Greedy: gleiche Schrittweite")[1] == {"ALLE_EXAKT": 100}
    _, _, je_seed = DA.preset_verteilung("Greedy: verschiedene Schrittweiten")
    assert (je_seed[0]["exakt_ab"], je_seed[0]["exakt_wf"]) == (19, 22)
    assert "19 von 30" in h["Greedy: verschiedene Schrittweiten"] and "22 von 30" in h["Greedy: verschiedene Schrittweiten"]


# --------------------------------------------------------------------------- Experiment 3: Mini-Haus
def test_mini_preset_zeigt_6_von_11_neben_2_von_11():
    preset = C.PRESETS["Mini-Haus (Handbeispiel)"]
    assert preset["inst3"] == C.INST3_MINI and preset["start"] == "eigene Eingabe" and preset["eigen"] == 13
    a = E.mini_analyse()
    n = sum(len(ws) for ws, _ in SC.MINI_KLASSEN)
    assert n == 11
    for start, soll in ((13, 6), (0, 2)):
        r = E.schranke_auswerten(a, start)
        assert (n - r["uebrig"]) + r["gestrichen"] == soll and r["ziel"] == 14
    h = C.PRESET_HELP["Mini-Haus (Handbeispiel)"]
    assert "6 von 11" in h and "2 von 11" in h and "Startwert 13" in h and "Optimum ist 14" in h
