"""Permalink (Begrenzen), Voreinstellungen und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Jeder Regler der Seitenleiste steht in SETTING_SPECS; ein Preset legt **jeden** Regler fest (fehlt ein Eintrag, gilt der Standardwert)."""

import random
from dataclasses import dataclass

import streamlit as st

import rma_constants as C
import rma_instanzen as G


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    optionen: tuple | None = None


SETTING_SPECS = {
    "fam_select": SettingSpec("fam", str, C.DEFAULT_FAMILIE, optionen=tuple(C.FAMILIEN_NAMEN)),
    "k_slider": SettingSpec("k", int, C.DEFAULT_K, C.K_MIN, C.K_MAX),
    "phi_slider": SettingSpec("phi", int, C.DEFAULT_PHI, C.PHI_MIN, C.PHI_MAX),
    "dw_slider": SettingSpec("dw", int, C.DEFAULT_DW, optionen=tuple(C.DW_OPTIONEN)),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "sw_select": SettingSpec("sw", str, C.DEFAULT_SCHRITT, optionen=tuple(G.SCHRITTWEITEN)),
    "inst3_select": SettingSpec("inst3", str, C.INST3_SATZ, optionen=(C.INST3_SATZ, C.INST3_MINI)),
    "start_select": SettingSpec("start", str, C.DEFAULT_START, optionen=tuple(C.STARTWERT_NAMEN)),
    "eigen_input": SettingSpec("eigen", int, 0, 0, C.EIGENER_START_MAX),
    "budget_slider": SettingSpec("budget", int, C.DEFAULT_BUDGET, C.BUDGET_MIN, C.BUDGET_MAX),
}
PRESET_KEYS = {"fam": "fam_select", "k": "k_slider", "phi": "phi_slider", "dw": "dw_slider", "seed": "seed_input", "sw": "sw_select",
               "inst3": "inst3_select", "start": "start_select", "eigen": "eigen_input", "budget": "budget_slider"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def begrenzen(spec, value):
    """Wert auf die Grenzen bzw. Optionen des Reglers begrenzen; None, wenn er nicht zu retten ist (Permalink mit Unsinn)."""
    if spec.optionen is not None:
        return value if value in spec.optionen else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            value = begrenzen(spec, value)
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler, auch den, zu dem das Preset nichts sagt (Standardwert)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
