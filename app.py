"""Mehrfachauswahl-Rucksack: Dominanz ist verlustfrei, die LP-Hülle nicht - interaktive Demo
Sebastian Hanisch - Operations Research und Machine Learning

Aus jeder Maßnahme wird genau eine Stufe gewählt (Mehrfachauswahl-Rucksack, Multiple-Choice Knapsack). Vier Experimente: was streicht was und kostet es das Optimum,
wann ist Greedy auf der Hülle exakt, was leistet der Schrankentest in Abhängigkeit vom Startwert, und das Handbeispiel Schritt für Schritt.
Alle Instanzen sind erfunden. Lauffähig mit: streamlit run app.py
"""

from fractions import Fraction

import streamlit as st

import rma_constants as C
import rma_daten as DA
import rma_evaluation as E
import rma_instanzen as G
import rma_visualization as V
from rma_layout import dunkles_design, kopf_css
from rma_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from rma_scenario import MINI_BUDGET, MINI_KLASSEN, MINI_NAMEN
from rma_schranken import UnzulaessigerStartwert

st.set_page_config(page_title="Mehrfachauswahl-Rucksack – Sebastian Hanisch", layout="wide")


def tsd(n):
    """Ganze Zahl mit Tausenderpunkt (nur die Zahl umformatieren, nie den ganzen Satz)."""
    return f"{n:,}".replace(",", ".")


def dez(x, stellen=1):
    return f"{x:.{stellen}f}".replace(".", ",")


@st.cache_data(show_spinner=False)
def _satz_streichen(fam, k, phi10, dwmax, seed):
    return E.satz_streichen(fam, k, phi10, dwmax, seed)


@st.cache_data(show_spinner=False)
def _satz_greedy(sw, k, phi10, seed):
    return E.satz_greedy(sw, k, phi10, seed)


@st.cache_resource(show_spinner=False)
def _analyse_instanz(fam, k, phi10, dwmax, seed, i):
    klassen, c = E.instanz_satz(fam, k, phi10, dwmax, seed, i)
    return E.analysiere(klassen, c)


@st.cache_resource(show_spinner=False)
def _mini(budget):
    return E.mini_analyse(budget)


# --- Zahlen der eingefrorenen Messreihen (rma_eingefroren.json); jede steht mit Zähler und Nenner in der README und ist in tests/test_claims.py nachgerechnet ---
ALLE = DA.summen()
S_FOE, GEST, KONK, GEM = DA.summen(fam="s_foermig"), DA.summen(fam="gestuft"), DA.summen(fam="konkav"), DA.summen(fam="gemischt")
STARTS = DA.startwert_tabelle()
SCHRITT = DA.schrittweiten_tabelle()

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in rma_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎒 Mehrfachauswahl-Rucksack: Dominanz ist verlustfrei, die LP-Hülle nicht")
st.markdown(
    f"""
Beim **Mehrfachauswahl-Rucksack** (englisch Multiple-Choice Knapsack) gibt es mehrere **Maßnahmen** mit je mehreren **Stufen** (Aufwand und Wirkung); aus jeder Maßnahme wird **genau eine Stufe**
gewählt, auch „nicht durchführen“ (Stufe 0). Der Gesamtaufwand darf das **Budget** nicht übersteigen, die Gesamtwirkung soll möglichst groß sein. **Alle Maßnahmen und Zahlen sind erfunden.**

**Kernaussage, in erfundenen Instanzen gemessen:** Eine Stufe zu streichen, die eine andere derselben Maßnahme übertrifft (**Dominanz**), ändert das Optimum nie
({tsd(ALLE['dom_geaendert'])} Abweichungen in {tsd(ALLE['m'])} Instanzen). Stufen unter der **oberen Hülle** darf man dagegen nur für die LP-Relaxation streichen: Für die ganzzahlige Aufgabe änderte es
das Optimum bei S-förmigen Kurven in {dez(100 * S_FOE['geaendert'] / S_FOE['m'])} % und bei Schwellenkurven in {dez(100 * GEST['geaendert'] / GEST['m'])} % der Instanzen, im Mittel über alle Instanzen aber nur um
{dez(100 * S_FOE['verlust_sum'] / S_FOE['m'], 2)} % bzw. {dez(100 * GEST['verlust_sum'] / GEST['m'], 2)} %. Bei streng konkaven Kurven (Steigung je Stufe streng fallend) streicht die Hülle nichts. Voraussetzungen: 3 bis 8 Stufen je Maßnahme über der Nullstufe, ganzzahlige Wirkung,
ein Erzeuger (siehe Annahmen unten).

Weiter unten: vier Experimente (🔬), die **Kernfrage** mit Verdikt und die Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/stufenwahl-huelle-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Aus jeder Maßnahme, etwa Dämmung, Fenster oder Heizung, wird **genau eine Stufe** gewählt, und das Budget ist begrenzt. Vorab lassen sich Stufen streichen, damit weniger gerechnet werden muss.

Eine Stufe, die eine andere Stufe derselben Maßnahme **übertrifft**, heißt beherrscht. Sie zu streichen ändert das beste Ergebnis nicht.

Stufen **unter der oberen Hülle** der Kurve wären dagegen nur dann überflüssig, wenn man Stufen anteilig wählen dürfte. Wählt man ganze Stufen, kann ihr Streichen das beste Ergebnis kosten. Die Demo misst, wie oft das vorkommt und wie groß der Verlust ist. Die Zahlen gelten für die erfundenen Aufgaben dieser Demo.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/stufenwahl-huelle-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Mehrfachauswahl: Stufen, Dominanz, Hülle, Schranke", expanded=True):
    st.markdown(
        """
* **Stufe** = eine Möglichkeit, eine Maßnahme durchzuführen: (Aufwand, Wirkung). Jede Maßnahme hat die **Nullstufe** (0, 0).
* **Beherrscht (Dominanz):** Stufe A wird von Stufe B derselben Maßnahme beherrscht, wenn B nicht mehr Aufwand kostet und nicht weniger wirkt. Dann kann B in jeder Lösung A ersetzen: Streichen von A ist **verlustfrei**.
* **LP-beherrscht (Hülle):** Eine Stufe liegt auf oder unter der Strecke zwischen einer leichteren und einer schwereren Stufe derselben Maßnahme. Für die **LP-Relaxation** (Stufen dürfen anteilig gewählt werden) ist sie überflüssig,
  weil man die beiden Nachbarn mischen kann. Für die **ganzzahlige** Aufgabe (ganze Stufen) kann sie gebraucht werden. Übrig bleiben die Ecken der **oberen Hülle**.
* **Schrankentest:** Man hält den Wert einer bekannten Lösung (**Startwert**) fest und rechnet für jede Stufe die obere LP-Schranke aller Lösungen, die sie enthalten. Liegt sie (abgerundet) nicht über dem Startwert,
  kann die Stufe keine bessere Lösung liefern und fällt. Der **Zielwert** bleibt erhalten, die optimale Lösung selbst kann mit herausfallen.
* **Greedy auf der Hülle:** Man nimmt die Schritte entlang der Hülle nach fallender Steigung (Wirkung je Aufwand), bis das Budget erreicht ist.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Instanzen (Experimente 1 bis 3)")
    fam = st.selectbox("Kurvenform der Maßnahmen", list(C.FAMILIEN_NAMEN), format_func=C.FAMILIEN_NAMEN.get, key="fam_select",
                       help="Wie die Wirkung mit dem Aufwand wächst. Experiment 1 und 3.")
    k = st.slider("Zahl der Maßnahmen k", *bounds("k_slider"), key="k_slider", help="Experimente 1 bis 3 (und 2: so viele Maßnahmen je Instanz).")
    phi_pct = st.slider("Budget in % der Summe der größten Aufwände", *bounds("phi_slider"), step=10, key="phi_slider",
                        help="Das Budget c ist dieser Anteil der Summe der größten Aufwände aller Maßnahmen, abgerundet. Experimente 1 bis 3.")
    dwmax = st.select_slider("Größter Aufwandszuwachs je Stufe", options=list(C.DW_OPTIONEN), key="dw_slider",
                             help="Jede Stufe kostet 1 bis so viel Aufwand mehr als die vorige. Experimente 1 und 3.")
    seed = st.number_input("Zufalls-Seed der Instanzen", *bounds("seed_input"), key="seed_input", step=1,
                           help="Steuert die 30 Instanzen jedes Satzes (Experimente 1 bis 3). Mess-Seeds der Reihen liegen ab 100.000.")
    st.button("🎲 Neue Instanzen generieren", width="stretch", on_click=randomize_seed)
    st.header("⚙️ Experiment 2: Greedy")
    sw = st.selectbox("Schrittweite der streng konkaven Kurven", list(G.SCHRITTWEITEN), format_func=C.SCHRITT_NAMEN.get, key="sw_select",
                      help="Aufwandszuwachs je Stufe der konkaven Instanzen von Experiment 2.")
    st.header("⚙️ Experiment 3: Schrankentest")
    inst3 = st.selectbox("Instanz", [C.INST3_SATZ, C.INST3_MINI], format_func=C.INST3_NAMEN.get, key="inst3_select",
                         help="Das Mini-Haus (Handbeispiel) oder die erste Instanz des Satzes aus Experiment 1.")
    startwahl = st.selectbox("Startwert", C.STARTWERT_NAMEN, key="start_select",
                             help="Wert einer bekannten Lösung, mit dem die Schranke vergleicht. Höchstens so groß wie das Optimum.")
    eigen = st.number_input("Eigener Startwert", *bounds("eigen_input"), key="eigen_input", step=1, disabled=startwahl != "eigene Eingabe",
                            help="Nur bei „eigene Eingabe“ wirksam.")
    st.header("⚙️ Experiment 4: Mini-Haus")
    budget = st.slider("Budget des Mini-Hauses", *bounds("budget_slider"), key="budget_slider", help="Aufwandsgrenze des Handbeispiels.")

sync_query_params({"fam_select": fam, "k_slider": int(k), "phi_slider": int(phi_pct), "dw_slider": int(dwmax), "seed_input": int(seed), "sw_select": sw,
                   "inst3_select": inst3, "start_select": startwahl, "eigen_input": int(eigen), "budget_slider": int(budget)})
phi10 = int(phi_pct) // 10

# --- Experiment 1 (Hauptansicht) ------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: Was streicht was, und kostet es das Optimum?")
with st.spinner("Rechne 30 Instanzen ..."):
    r1 = _satz_streichen(fam, int(k), phi10, int(dwmax), int(seed))
m1, m2, m3, m4 = st.columns(4)
m1.metric("Dominanz streicht in", f"{r1['dom_aktiv']} von {r1['m']}", help="Instanzen, in denen die Dominanz mindestens eine Stufe streicht.")
m2.metric("Hülle streicht zusätzlich in", f"{r1['hull_plus']} von {r1['m']}", help="Instanzen, in denen die obere Hülle über die Dominanz hinaus mindestens eine Stufe streicht.")
m3.metric("Hülle ändert das Optimum in", f"{r1['geaendert']} von {r1['m']}", help="Instanzen, in denen das Optimum ohne die Stufen unter der Hülle kleiner ist (die Dominanz ändert es nie).")
m4.metric("Verlust: Mittel | größter", f"{dez(100 * r1['verlust_mittel'], 2)} % | {dez(100 * r1['verlust_max'], 2)} %",
          help="Verlust = (Optimum − Hüllen-Optimum) ÷ Optimum je Instanz; das Mittel über alle 30 Instanzen zählt Instanzen ohne Änderung mit 0.")

a1 = _analyse_instanz(fam, int(k), phi10, int(dwmax), int(seed), 0)
zeige = list(range(min(6, len(a1.klassen))))
status = {ci: E.stufenstatus(a1, ci) for ci in zeige}
st.plotly_chart(V.build_stufen(a1, zeige, status), width="stretch", key="chart_stufen_1")
st.caption(
    f"Erste Instanz des Satzes: die ersten {len(zeige)} von {len(a1.klassen)} Maßnahmen. Punkte = Stufen (Aufwand waagerecht, Wirkung senkrecht); Optimum dieser Instanz {a1.z}, Hüllen-Optimum {a1.z_hull}, "
    f"Budget {a1.c}. Die Linie ist die obere Hülle."
)
if fam in ("konkav", "konkav_einheit"):
    st.caption("Bei streng konkaven Kurven (Steigung je Stufe streng fallend) liegt jede Stufe, die die Dominanz übrig lässt, auf der Hülle: Das folgt aus dem Aufbau der Kurven und ist keine Messung. "
               "Bei gleichen Steigungen benachbarter Stufen würde die Hülle die mittlere Stufe streichen.")
with st.expander("Die 30 Instanzen im Einzelnen (erste 10)"):
    st.dataframe(
        [{"Nr.": z["nr"], "Stufen": z["N"], "nach Dominanz": z["Nu"], "Hüllenpunkte": z["Nh"], "Budget": z["c"], "Optimum": z["z"], "Hüllen-Optimum": z["z_hull"],
          "Verlust %": round(100 * z["verlust"], 2)} for z in r1["zeilen"][:10]],
        hide_index=True, width="stretch", column_config={"Verlust %": st.column_config.NumberColumn(format="%.2f %%")},
    )

st.markdown("## ❓ Kernfrage: Darf man diese Stufen streichen, ohne das Optimum zu verlieren?")
kind, text = E.verdikt_streichen(r1)
getattr(st, kind)(text)

with st.expander("Eingefrorene Messreihe: 2 × 8.640 Instanzen, Anteil „Hülle ändert das Optimum“ je Maßnahmenzahl"):
    daten = {f: {kk: (DA.summen(fam=f, k=kk)["geaendert"], DA.summen(fam=f, k=kk)["m"]) for kk in DA.KS} for f in ("s_foermig", "gestuft", "konkav_rausch", "gemischt")}
    st.plotly_chart(V.build_anteile_je_k(daten, list(daten), C.FAMILIEN_NAMEN), width="stretch", key="chart_anteile")
    st.markdown(
        f"Zwei Reihen (Mess-Seeds ab 100.001) zu je {tsd(DA.summen(('A',))['m'])} Instanzen: 6 Kurvenformen × k ∈ {{5, 10, 20, 30}} × Budget ∈ {{20, 50, 80}} % × größter Zuwachs ∈ {{5, 20, 100}} × 40. "
        f"Der Anteil sinkt mit k bei S-förmig, konkav mit Rauschen und gemischt (bei Schwellen nicht monoton); der mittlere Verlust sinkt in allen vier Familien (S-förmig:{dez(100 * DA.summen(fam='s_foermig', k=5)['verlust_sum'] / DA.summen(fam='s_foermig', k=5)['m'], 2)} % bei k = 5, "
        f"{dez(100 * DA.summen(fam='s_foermig', k=30)['verlust_sum'] / DA.summen(fam='s_foermig', k=30)['m'], 3)} % bei k = 30). Streng konkave Kurven: {KONK['geaendert']} von {KONK['m']} verändert."
    )
    tab = []
    for f in G.FAMILIEN:
        sa, sb = DA.summen(("A",), fam=f), DA.summen(("B",), fam=f)
        sab = DA.summen(fam=f)
        tab.append({"Kurvenform": C.FAMILIEN_NAMEN[f], "verändert Reihe A": f"{sa['geaendert']} von {sa['m']}", "verändert Reihe B": f"{sb['geaendert']} von {sb['m']}",
                    "Verlust im Mittel (A+B)": 100 * sab["verlust_sum"] / sab["m"], "größter Verlust (A+B)": 100 * sab["verlust_max"]})
    st.dataframe(tab, hide_index=True, width="stretch", column_config={"Verlust im Mittel (A+B)": st.column_config.NumberColumn(format="%.3f %%"),
                                                                    "größter Verlust (A+B)": st.column_config.NumberColumn(format="%.1f %%")})
    st.caption("Verlust = (Optimum − Hüllen-Optimum) ÷ Optimum; „im Mittel“ über alle Instanzen der Kurvenform, Instanzen ohne Änderung zählen mit 0.")

st.markdown("---")

# --- Experiment 2 ----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Ist Greedy auf der Hülle bei konkaven Kurven exakt?")
st.markdown(
    "Bei streng konkaven Kurven nimmt Greedy die Schritte entlang der Hülle nach fallender Steigung. Das Optimum trifft er nicht immer: Der letzte Schritt, der nicht mehr ins Budget passt, lässt Budget ungenutzt. "
    "**Abgerundet** heißt: beim ersten Schritt, der nicht passt, Schluss. **Mit Weiterfüllen**: später folgende Schritte nehmen, die noch passen. Wählen Sie links die Schrittweite (Aufwandszuwachs je Stufe)."
)
with st.spinner("Rechne 30 konkave Instanzen ..."):
    r2 = _satz_greedy(sw, int(k), phi10, int(seed))
c1, c2 = st.columns(2)
c1.metric("Greedy abgerundet trifft das Optimum in", f"{r2['exakt_ab']} von {r2['m']}")
c2.metric("Greedy mit Weiterfüllen trifft das Optimum in", f"{r2['exakt_wf']} von {r2['m']}")
kind, text = E.verdikt_greedy(r2, gleiche_schrittweite=sw in C.GLEICHE_SCHRITTWEITE)
getattr(st, kind)(text)
with st.expander("Die ersten 10 Instanzen im Einzelnen"):
    st.dataframe([{"Nr.": z["nr"], "Budget": z["c"], "Optimum": z["z"], "Greedy abgerundet": z["g0"], "Greedy mit Weiterfüllen": z["g1"], "LP-Wert (abgerundet)": z["lp"]}
                  for z in r2["zeilen"][:10]], hide_index=True, width="stretch")
st.plotly_chart(V.build_greedy(SCHRITT, C.SCHRITT_NAMEN), width="stretch", key="chart_greedy")
st.caption(
    f"Eingefroren, je Regel {SCHRITT['einheit'][2]} streng konkave Instanzen (k ∈ {{5, 10, 20, 30}} × Budget ∈ {{20, 50, 80}} % × 30; Mess-Seeds ab 100.001). Bei gleicher Schrittweite in allen Maßnahmen ist "
    "die Aufgabe die Einheitsaufgabe mit dem Budget ⌊c ÷ Schrittweite⌋: ein Satz, kein Befund. Ob gleiche Schrittweite auch nötig ist, ist hier nicht gemessen; „genügt“ ist gezeigt."
)

st.markdown("---")

# --- Experiment 3 ----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Schrankentest mit wählbarem Startwert")
st.markdown(
    "Der Schrankentest streicht verlustfrei, aber nur so viel, wie der Startwert hergibt. Wählen Sie links eine Instanz und einen Startwert. Angezeigt wird, wie viele der Stufen, die die Dominanz übrig lässt, "
    "die Schranke streicht („Schranke allein“), wie viele DP-Zellen danach noch zu rechnen wären und ob der Zielwert max(Startwert, Optimum des Rests) das Optimum bleibt."
)
a3 = _mini(MINI_BUDGET) if inst3 == C.INST3_MINI else a1
werte = E.startwerte(a3)
if startwahl == "eigene Eingabe":
    z_start = int(eigen)
else:
    z_start = werte[startwahl]
try:
    r3 = E.schranke_auswerten(a3, z_start)
except UnzulaessigerStartwert:
    r3 = dict(start=z_start, z=a3.z, gestrichen=0, uebrig=a3.Nu, zu_schwer=0, ziel=None)
kind, text = E.verdikt_schranke(r3)
getattr(st, kind)(text)
if r3["ziel"] is not None:
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Schranke streicht", f"{r3['gestrichen']} von {r3['uebrig']}", help="Zähler: von der Schranke gestrichene Stufen; Nenner: Stufen, die die Dominanz übrig lässt.")
    d2.metric("Dominanz streicht", f"{r3['dom_gestrichen']} von {r3['N']}", help="Zähler: von der Dominanz gestrichene Stufen; Nenner: alle Stufen.")
    d3.metric("DP-Zellen des Rests", f"{tsd(r3['zellen'])} von {tsd(r3['zellen_voll'])}", help="Verbleibende Stufen mal (Budget + 1) gegen alle Stufen mal (Budget + 1); die Zellen der Schranken-LPs sind nicht mitgezählt.")
    d4.metric("Zielwert max(Start, Rest)", f"{r3['ziel']}", delta="gleich dem Optimum", delta_color="off")
    zeige3 = list(range(min(6, len(a3.klassen))))
    status3 = {ci: E.stufenstatus(a3, ci, startwert=z_start) for ci in zeige3}
    st.plotly_chart(V.build_stufen(a3, zeige3, status3, namen=MINI_NAMEN if inst3 == C.INST3_MINI else None), width="stretch", key="chart_stufen_3")
    st.caption(f"Instanz: {C.INST3_NAMEN[inst3]}; Budget {a3.c}, Optimum {a3.z}, Hüllen-Optimum {a3.z_hull}. Rot: von der Schranke gestrichen. Eine Stufe, die nur LP-beherrscht ist, bleibt, wenn die Schranke sie nicht streicht.")
    tab3 = []
    for name, wert in werte.items():
        rr = E.schranke_auswerten(a3, wert)
        tab3.append({"Startwert": name, "Wert": wert, "Schranke streicht": f"{rr['gestrichen']} von {rr['uebrig']}", "Anteil %": 100 * rr["anteil_schranke"],
                     "DP-Zellen / volle DP": rr["zellen"] / rr["zellen_voll"]})
    st.dataframe(tab3, hide_index=True, width="stretch", column_config={"Anteil %": st.column_config.NumberColumn(format="%.1f %%"),
                                                                       "DP-Zellen / volle DP": st.column_config.NumberColumn(format="%.2f")})
st.plotly_chart(V.build_startwerte(STARTS), width="stretch", key="chart_startwerte")
st.caption(
    f"Eingefroren, {STARTS['0']['n']} Instanzen (6 Kurvenformen × k ∈ {{5, 10, 20, 30}} × Budget ∈ {{20, 50, 80}} % × 10, größter Zuwachs 20; Mess-Seeds ab 100.001): Mittel von „Schranke allein“ (gestrichene ÷ nach der Dominanz übrige Stufen). "
    f"Startwert 0 streicht nur Stufen, die allein schwerer als das Budget sind ({dez(100 * STARTS['0']['zu_schwer'])} % der übrigen Stufen). Der Zielwert ging in keiner Messung verloren."
)

st.markdown("---")

# --- Experiment 4 ----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Das Mini-Haus Schritt für Schritt")
st.markdown("Drei erfundene Maßnahmen mit Stufen (Aufwand, Wirkung); Stufe 0 heißt „nicht durchführen“. Verschieben Sie links das Budget.")
st.dataframe([{"Maßnahme": n, "Stufen (Aufwand, Wirkung)": "  ".join(f"({w}, {p})" for w, p in zip(ws, ps))} for n, (ws, ps) in zip(MINI_NAMEN, MINI_KLASSEN)],
             hide_index=True, width="stretch")
am = _mini(int(budget))
zeilen4 = E.budget_zeilen(C.BUDGET_MAX)
kind, text = E.verdikt_budget(int(budget), am.z, am.z_hull)
getattr(st, kind)(text)
e1, e2, e3 = st.columns(3)
e1.metric("Optimum (alle Stufen)", am.z)
e2.metric("Optimum auf der Hülle", am.z_hull)
e3.metric("Verlust der Hülle", f"{am.z - am.z_hull}" + (f" ({dez(100 * (am.z - am.z_hull) / am.z)} %)" if am.z else ""), help="Optimum minus Hüllen-Optimum; in Klammern relativ zum Optimum (bei Optimum 0 nicht definiert).")
st.plotly_chart(V.build_budget(zeilen4, int(budget)), width="stretch", key="chart_budget")
with st.expander("LP-Relaxation des Mini-Hauses (Eckpunktlösung)"):
    wert, gebr = E.lp_fakten(am)
    st.markdown(
        f"LP-Wert bei Budget {int(budget)}: **{wert.numerator}/{wert.denominator}** = {dez(float(wert), 2)} (Optimum der ganzzahligen Aufgabe: {am.z}). "
        + ("Die LP-Lösung nimmt " + ", ".join(f"in „{MINI_NAMEN[ci]}“ den Schritt {a + 1} zu {Fraction(x).numerator}/{Fraction(x).denominator}" for ci, a, x in gebr) + " gebrochen: zwei benachbarte Stufen derselben Maßnahme sind anteilig gewählt. "
           "Das gilt für die Eckpunktlösung; „höchstens zwei gebrochene Variablen“ ist ein Satz für Eckpunkte, hier nur bestätigt." if gebr else "Die LP-Lösung ist hier ganzzahlig.")
    )

st.markdown("---")

# --- Expander -------------------------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    mv = DA.lade()["milp"]["reihen"]
    st.markdown(
        f"""
| Verfahren | Was es liefert | Wo es hier läuft |
|---|---|---|
| **Dynamische Programmierung (DP)** über das Budget | exaktes Optimum, Zähleinheit DP-Zellen = Stufen × (Budget + 1) | live (numpy); Wahrheit für alle Zahlen |
| **Dominanz, Hülle** | weniger Stufen; Dominanz verlustfrei, Hülle nicht | live |
| **LP-Relaxation über die Hülle** | obere Schranke des Optimums; Wert per Greedy nach fallender Steigung | live |
| **Greedy auf der Hülle** | ganzzahlige Lösung, nicht immer optimal (Experiment 2) | live |
| **Schrankentest** | verlustfreies Streichen, abhängig vom Startwert (Experiment 3) | live |
| **MILP (HiGHS, scipy)** | exaktes Optimum, hier nur zur Kontrolle | nur beim Erzeugen der Messreihen und in den Tests |

MILP und DP lieferten dasselbe Optimum in {mv['A']['gleich_dp']} von {mv['A']['n']} (Reihe A) und {mv['B']['gleich_dp']} von {mv['B']['n']} Instanzen (Reihe B); je Reihe die ersten {DA.lade()['milp']['je_zelle']} Instanzen jeder Zelle,
HiGHS mit mip_rel_gap = 0 und einem Faden. Verzweigungsknoten im Median je Kurvenform und k: {int(max(mv['A']['knoten_median_je_fam_k'] + mv['B']['knoten_median_je_fam_k']))} (Maximum {max(mv['A']['knoten_max'], mv['B']['knoten_max'])}): Diese Aufgaben sind für einen
MILP-Löser leicht, **für diesen Erzeuger**. Die größte gemessene Instanz hatte {tsd(DA.summen()['max_zellen'])} DP-Zellen ({DA.summen()['max_zellen_N']} Stufen, Budget {tsd(DA.summen()['max_zellen_c'])}).
        """
    )

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(
        """
* Die Zahlen gelten für **diesen Erzeuger**: 3 bis 8 Stufen je Maßnahme über der Nullstufe, Aufwandszuwächse 1 bis 5, 20 oder 100, Wirkung ganzzahlig, die sechs Kurvenformen der Seitenleiste. Ein anderer Erzeuger (andere Gewichte, keine Nullstufe, größere Klassen) gäbe andere Anteile.
* Die Anteile hängen **nicht an der Kurvenform allein**: Schon konkave Kurven mit ±5 % Rauschen ändern das Optimum in einem Teil der Instanzen (18,8 %); wie stark das von der Abweichung abhängt, ist nicht gemessen.
* Der Schrankentest nutzt die LP-Schranke. **Stärkere Schranken** und Instanzen mit sehr großen Klassen sind nicht gemessen.
* Die Rechenzeit der Live-Experimente hängt vom Rechner ab; in der Cloud ist sie länger.
        """
    )

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        f"""
**Annahmen:** erfundene Instanzen und Maßnahmen, keine Beratung. Wirkung und Aufwand sind ganze Zahlen; jede Maßnahme hat die Nullstufe (0, 0). Das Budget ist {C.PHI_MIN} bis {C.PHI_MAX} % der Summe der größten Aufwände (abgerundet).

**Grenzen:** Die Messreihen sind eingefroren und gelten nur für die gemessenen Zellen (Kurvenform, k, Budget, Zuwachs). Aussagen mit „im Mittel“ zählen Instanzen ohne Änderung mit 0. „Das Optimum ist" heißt hier: von der DP mit eigenem Prüfer bewiesen; der MILP-Löser dient nur als Kontrolle.
Die Zahl der DP-Zellen zählt weder die Schranken-LPs noch die Kosten, einen Startwert zu bekommen (etwa eine Hüllen-DP). Gleichstände im Löser und Knotenzahlen von HiGHS sind plattformabhängig und stehen nur als Band in den Tests.

**Bekannte Probleme und Unsicherheiten:** Die Literaturangaben (Sinha/Zoltners, Dyer, Zemel, Pisinger) sind nicht im Volltext gelesen und vor einer Veröffentlichung am Original zu prüfen (README). Die Oberfläche ist mit Streamlits AppTest geprüft, nicht mit echten Mausklicks im Browser.
Ob „gleiche Schrittweite in allen Maßnahmen“ für die Exaktheit von Greedy auch **nötig** ist, ist nicht gemessen.
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/stufenwahl-huelle-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $k$ Maßnahmen. Maßnahme $i$ hat die Stufen $j \in N_i$ mit Aufwand $w_{ij}$ und Wirkung $p_{ij}$ (ganze Zahlen, Stufe 0 ist (0, 0)) und ein Budget $c$. Gesucht ist je Maßnahme genau eine Stufe, sodass der Gesamtaufwand höchstens $c$ ist und die Gesamtwirkung größtmöglich ist.

| Symbol | Bedeutung |
|---|---|
| $i = 1, \dots, k$ | Maßnahme (Klasse) |
| $N_i$ | Stufen der Maßnahme $i$ |
| $w_{ij},\ p_{ij}$ | Aufwand und Wirkung der Stufe $j$ |
| $x_{ij}$ | 1, wenn Stufe $j$ der Maßnahme $i$ gewählt ist |
| $c$ | Budget |
| $l$, $a$, $b$ | weitere Stufen derselben Maßnahme in den Streichregeln |
| $\mathrm{UB}_{ij}$ | obere LP-Schranke aller Lösungen mit Stufe $j$ in Maßnahme $i$ |
| $z^*$ | Optimum (Gesamtwirkung) |
| $z_{\text{start}}$ | Startwert des Schrankentests |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/stufenwahl-huelle-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        """
**Lesehilfe.** *Gegeben:* k Maßnahmen, Maßnahme i hat die Stufen $j \\in N_i$ mit Aufwand $w_{ij}$ und Wirkung $p_{ij}$ (ganze Zahlen, Stufe 0 ist (0, 0)) und ein Budget $c$.
*Gesucht:* je Maßnahme genau eine Stufe, Gesamtaufwand höchstens $c$, Gesamtwirkung größtmöglich.

| Symbol | Bedeutung |
|---|---|
| $i = 1, \\dots, k$ | Maßnahme (Klasse) |
| $N_i$ | Stufen der Maßnahme $i$ |
| $w_{ij},\\ p_{ij}$ | Aufwand und Wirkung der Stufe $j$ |
| $x_{ij}$ | 1, wenn Stufe $j$ der Maßnahme $i$ gewählt ist |
| $c$ | Budget |
| $z^*$ | Optimum (Gesamtwirkung) |
| $z_{\\text{start}}$ | Startwert des Schrankentests |
        """
    )
    st.markdown("**Ganzzahliges Modell (MCKP):**")
    st.latex(r"\max \sum_{i=1}^{k} \sum_{j \in N_i} p_{ij}\, x_{ij}")
    st.latex(r"\sum_{i=1}^{k} \sum_{j \in N_i} w_{ij}\, x_{ij} \le c")
    st.latex(r"\sum_{j \in N_i} x_{ij} = 1 \quad (i = 1, \dots, k), \qquad x_{ij} \in \{0, 1\}")
    st.markdown("**Dominanz** (Stufe $l$ wird von $j$ derselben Maßnahme beherrscht, verlustfrei):")
    st.latex(r"w_{ij} \le w_{il} \ \text{ und } \ p_{ij} \ge p_{il}")
    st.markdown("**LP-Dominanz** (Stufe $j$ liegt auf oder unter der Strecke zwischen einer leichteren Stufe $a$ und einer schwereren Stufe $b$; nur für das LP verlustfrei):")
    st.latex(r"w_{ia} < w_{ij} < w_{ib}, \qquad (p_{ib} - p_{ia})(w_{ij} - w_{ia}) \ge (p_{ij} - p_{ia})(w_{ib} - w_{ia})")
    st.markdown("**Schrankentest** (obere LP-Schranke aller Lösungen mit Stufe $j$ in Maßnahme $i$; die LP-Werte der übrigen Maßnahmen kommen aus Greedy über die Hülle):")
    st.latex(r"\mathrm{UB}_{ij} = p_{ij} + \mathrm{LP}\big(\text{übrige Maßnahmen},\; c - w_{ij}\big), \qquad \lfloor \mathrm{UB}_{ij} \rfloor \le z_{\text{start}} \;\Rightarrow\; \text{Stufe streichen}")
    st.markdown("Der Zielwert ist $\\max(z_{\\text{start}},\\, \\text{Optimum des Rests})$; er ist $z^*$, solange $z_{\\text{start}} \\le z^*$ gilt.")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
