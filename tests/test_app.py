"""End-to-end-Test über Streamlits AppTest: Standard, jedes Preset, jede Auswahl der Seitenleiste, die Reglerränder, jede Ansicht (Experimente 1 bis 4) und die Verdikt-Zeilen.

AppTest löst keine Mausklicks im Browser aus und sieht weder das Kleben des Kopfes noch Plotly-Auswahl; das ist in der README als nicht geprüft genannt."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rma_constants as C
import rma_instanzen as G

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _meldungen(at):
    return {"error": [e.value for e in at.error], "warning": [w.value for w in at.warning], "info": [i.value for i in at.info], "success": [s.value for s in at.success]}


def _alle_text(at):
    return " ".join(m for liste in _meldungen(at).values() for m in liste)


def test_standard_laedt_ohne_fehler_und_zeigt_vier_experimente():
    at = _app()
    unter = [s.value for s in at.subheader]
    assert any("Experiment 2" in u for u in unter) and any("Experiment 3" in u for u in unter) and any("Experiment 4" in u for u in unter)
    assert "Experiment 1" not in " ".join(unter) and any("Ergebnis" in m.value for m in at.markdown)       # Experiment 1 ist die Hauptansicht (## 🎯 Ergebnis)
    assert not _meldungen(at)["error"]
    titel = [e.label for e in at.expander]
    for soll in ("🔧 Wie wir das erreichen – vollständiger Methodenvergleich", "⚠️ Annahmen, Grenzen und bekannte Probleme", "📐 Mathematische Formulierung"):
        assert soll in titel
    assert titel[-1] == "📐 Mathematische Formulierung"
    # Verdikt der Hauptansicht beim Standard-Preset (S-förmig, Zufalls-Seed 1): 11 von 30 verändert
    assert any("11 von 30" in w for w in _meldungen(at)["warning"])


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_zeigt_seine_verdikte(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, (name, [str(e) for e in at.exception])
    assert not _meldungen(at)["error"], name
    text = _alle_text(at)
    erwartet = {
        "S-förmig, 10 Maßnahmen": "ändert sich das Optimum in 11 von 30",
        "Schwellen (gestuft), 10 Maßnahmen": "ändert sich das Optimum in 5 von 30",
        "Konkav mit Rauschen, 10 Maßnahmen": "ändert sich das Optimum in 6 von 30",
        "Alle konkav (Gegenfall)": "streicht weder die Dominanz noch die Hülle eine Stufe",
        "Mini-Haus (Handbeispiel)": "streicht 5 von 10 Stufen",
        "Greedy: gleiche Schrittweite": "folgt das aus dem Aufbau",
        "Greedy: verschiedene Schrittweiten": "abgerundet in 19 von 30 Instanzen, mit Weiterfüllen in 22 von 30",
    }[name]
    assert erwartet in text, (name, text)


@pytest.mark.parametrize("key,optionen", [
    ("fam_select", list(C.FAMILIEN_NAMEN)),
    ("sw_select", list(G.SCHRITTWEITEN)),
    ("inst3_select", [C.INST3_SATZ, C.INST3_MINI]),
    ("start_select", [s for s in C.STARTWERT_NAMEN if s != "eigene Eingabe"]),
])
def test_jede_option_der_auswahlregler_laeuft(key, optionen):
    at = _app()
    for o in optionen:
        at.sidebar.selectbox(key=key).set_value(o).run(timeout=TIMEOUT)
        assert not at.exception, (key, o, [str(e) for e in at.exception])
        assert not _meldungen(at)["error"], (key, o)


def test_dominanz_fehlermeldung_erscheint_nie_in_den_kurvenformen():
    at = _app()
    for fam in C.FAMILIEN_NAMEN:
        at.sidebar.selectbox(key="fam_select").set_value(fam).run(timeout=TIMEOUT)
        assert "Programmfehler" not in _alle_text(at), fam


def test_eigener_startwert_alle_faelle_am_mini_haus():
    at = _app()
    at.sidebar.button(key="preset_Mini-Haus (Handbeispiel)").click().run(timeout=TIMEOUT)
    soll = {0: "streicht 1 von 10", 12: "streicht 2 von 10", 13: "streicht 5 von 10", 14: "Alle 10 Stufen fallen"}
    for wert, text in soll.items():
        at.sidebar.number_input(key="eigen_input").set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception and text in _alle_text(at) and not _meldungen(at)["error"], (wert, _alle_text(at))
    for wert in (15, 10 ** 7):                                               # über dem Optimum: abgelehnt, keine Rechnung, kein Absturz
        at.sidebar.number_input(key="eigen_input").set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception
        assert any("keine erreichbare Lösung" in e for e in _meldungen(at)["error"]), wert


def test_budget_schieber_jede_stellung():
    at = _app()
    erwartet = {0: "Das Optimum ist 0", 1: "verliert hier nichts", 2: "40,0 %", 5: "7,1 %", 9: "verliert hier nichts"}
    for b in range(C.BUDGET_MIN, C.BUDGET_MAX + 1):
        at.sidebar.slider(key="budget_slider").set_value(b).run(timeout=TIMEOUT)
        assert not at.exception, b
        if b in erwartet:
            assert erwartet[b] in _alle_text(at), (b, _alle_text(at))


@pytest.mark.parametrize("key", ["k_slider", "phi_slider", "seed_input"])
def test_regler_raender_laufen(key):
    at = _app()
    for fam in ("s_foermig", "konkav", "gestuft"):
        at.sidebar.selectbox(key="fam_select").set_value(fam).run(timeout=TIMEOUT)
        for edge in ("min", "max"):
            w = at.sidebar.slider(key=key) if key != "seed_input" else at.sidebar.number_input(key=key)
            w.set_value(int(w.min if edge == "min" else w.max)).run(timeout=TIMEOUT)
            assert not at.exception, (key, fam, edge, [str(e) for e in at.exception])
            assert not _meldungen(at)["error"], (key, fam, edge)


def test_aufwandszuwachs_alle_optionen():
    at = _app()
    for dw in C.DW_OPTIONEN:
        at.sidebar.select_slider(key="dw_slider").set_value(dw).run(timeout=TIMEOUT)
        assert not at.exception and not _meldungen(at)["error"], dw


def test_zufalls_knopf_und_permalink():
    at = _app()
    at.sidebar.button[-1].click().run(timeout=TIMEOUT)
    assert not at.exception
    at2 = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at2.query_params["k"] = "999"          # über der Grenze: wird begrenzt
    at2.query_params["fam"] = "unsinn"     # keine Option: wird verworfen
    at2.run(timeout=TIMEOUT)
    assert not at2.exception
    assert at2.sidebar.slider(key="k_slider").value == C.K_MAX and at2.sidebar.selectbox(key="fam_select").value == C.DEFAULT_FAMILIE
