"""Auswertung und Verdikte der vier Experimente. Alle Verdikte sind reine Funktionen von Zählwerten (tests/test_verdicts.py prüft jeden Fall).

Zähleinheiten (immer mitgenannt):
* **Instanzen**: „k von m“ (m = 30 in der Oberfläche).
* **Stufen**: Anteile entfernter Stufen = entfernte ÷ alle Stufen; „Schranke allein“ = von der Schranke gestrichene ÷ nach der Dominanz übrige Stufen.
* **DP-Zellen**: (Zahl der Stufen) · (c + 1); die Zellen der Schranken-LPs sind nicht mitgezählt.
* **Verlust der Hülle** = (z* − z_Hülle) ÷ z* (nicht definiert bei z* = 0).
"""
from dataclasses import dataclass, field

import numpy as np

import rma_dominanz as D
import rma_dp
import rma_instanzen as G
import rma_lp as LP
import rma_schranken as S
from rma_scenario import MINI_BUDGET, MINI_KLASSEN

ANZAHL = 30           # Instanzen je Satz der Oberfläche
RAUSCH = 3            # unter 3 von 30 gilt als Rauschen (Rauschregel, README)
KENNUNG_SATZ = 7      # Experiment 1 und 3: Instanz i des Satzes hat den Seed mix_seed(Zufalls-Seed, 7, i)
KENNUNG_GREEDY = 8    # Experiment 2

STARTWERTE = ["0", "Hälfte von z*", "90 % von z*", "Greedy abgerundet", "Greedy mit Weiterfüllen", "Hüllen-DP", "Optimum z*"]
EIGENE_EINGABE = "eigene Eingabe"


def pct(x, stellen=1):
    """Anteil 0..1 als Prozentzahl mit Dezimalkomma, z. B. 0,0712 -> „7,1 %“."""
    return f"{100 * x:.{stellen}f}".replace(".", ",") + " %"


# ------------------------------------------------------------------------------------------------ eine Instanz
@dataclass
class Analyse:
    klassen: list
    c: int
    und: list
    hul: list
    N: int
    Nu: int
    Nh: int
    z: int
    z_und: int
    z_hull: int
    zellen_voll: int
    zellen_und: int
    zellen_hull: int
    lsg: list
    lp: float
    g0: int
    g1: int
    st: list = field(repr=False, default_factory=list)

    @property
    def verlust(self):
        """Relativer Verlust der Hülle; 0 bei z* = 0 (dort ist er nicht definiert, siehe verdikt_budget)."""
        return (self.z - self.z_hull) / self.z if self.z > 0 else 0.0


def analysiere(klassen, c):
    und, hul = D.reduziere(klassen)
    und_cl, hul_cl = D.teilklassen(klassen, und), D.teilklassen(klassen, hul)
    z, lsg, zv = rma_dp.loese(klassen, c)
    zu, _, zellen_u = rma_dp.loese(und_cl, c)
    zh, _, zellen_h = rma_dp.loese(hul_cl, c)
    st = LP.schritte(hul_cl)
    return Analyse(klassen=klassen, c=c, und=und, hul=hul, N=sum(len(ws) for ws, _ in klassen), Nu=sum(len(x) for x in und),
                   Nh=sum(len(x) for x in hul), z=z, z_und=zu, z_hull=zh, zellen_voll=zv, zellen_und=zellen_u, zellen_hull=zellen_h,
                   lsg=lsg, lp=LP.lp_wert(st, c), g0=LP.greedy_ganzzahlig(st, c, False), g1=LP.greedy_ganzzahlig(st, c, True), st=st)


def stufenstatus(a, ci, startwert=None):
    """Status jeder Stufe der Klasse ci: „behalten“ (Hüllenpunkt), „beherrscht“, „LP-beherrscht“ und, wenn ein Startwert gegeben ist,
    „von der Schranke gestrichen“ (nur Stufen, die die Dominanz übrig lässt; ob eine Hüllenstufe fällt, sagt die Schranke)."""
    ws, ps = a.klassen[ci]
    sch = None
    if startwert is not None:
        sch = LP.Schranke(a.st, a.c)
    out = []
    for i in range(len(ws)):
        if i not in a.und[ci]:
            s = "beherrscht"
        elif i not in a.hul[ci]:
            s = "LP-beherrscht"
        else:
            s = "behalten"
        if startwert is not None and i in a.und[ci] and (ws[i] > a.c or sch.floor_ub(ci, ws[i], ps[i]) <= startwert):
            s = "von der Schranke gestrichen"
        out.append(s)
    return out


def startwerte(a):
    """Die benannten Startwerte des Experiments 3 für die Instanz a (alle höchstens z*, also erreichbar im Sinne des Satzes)."""
    return {"0": 0, "Hälfte von z*": a.z // 2, "90 % von z*": (9 * a.z) // 10, "Greedy abgerundet": a.g0, "Greedy mit Weiterfüllen": a.g1,
            "Hüllen-DP": a.z_hull, "Optimum z*": a.z}


def schranke_auswerten(a, z_start):
    """Experiment 3 für eine Instanz: Schrankentest mit dem Startwert; ein Startwert über dem Optimum oder unter 0 wirft UnzulaessigerStartwert."""
    r = S.zielwert_nach_schranke(a.klassen, a.und, a.st, a.c, z_start, z_opt=a.z)
    r["start"] = z_start
    r["z"] = a.z
    r["alle_fallen"] = r["gestrichen"] == r["uebrig"]
    r["anteil_schranke"] = r["gestrichen"] / r["uebrig"] if r["uebrig"] else 0.0
    r["N"] = a.N
    r["dom_gestrichen"] = a.N - a.Nu
    r["zellen_voll"] = a.zellen_voll
    return r


# ------------------------------------------------------------------------------------------------ Sätze der Oberfläche (live)
def instanz_satz(fam, k, phi10, dwmax, zufalls_seed, i):
    rng = G.instanz_des_satzes(zufalls_seed, KENNUNG_SATZ, i)
    return G.gen_instanz(fam, k, phi10, rng, dwmax)


def satz_streichen(fam, k, phi10, dwmax, zufalls_seed, anzahl=ANZAHL):
    """Experiment 1: `anzahl` Instanzen, Zählwerte für das Verdikt. Alles mit der DP als Wahrheit."""
    dom_aktiv = hull_plus = geaendert = dom_geaendert = 0
    verluste = []
    zeilen = []
    for i in range(anzahl):
        klassen, c = instanz_satz(fam, k, phi10, dwmax, zufalls_seed, i)
        a = analysiere(klassen, c)
        zeilen.append(dict(nr=i + 1, N=a.N, Nu=a.Nu, Nh=a.Nh, c=a.c, z=a.z, z_hull=a.z_hull, verlust=a.verlust))
        dom_aktiv += int(a.Nu < a.N)
        hull_plus += int(a.Nh < a.Nu)
        dom_geaendert += int(a.z_und != a.z)
        geaendert += int(a.z_hull < a.z)
        verluste.append(a.verlust)
    return dict(m=anzahl, dom_aktiv=dom_aktiv, hull_plus=hull_plus, geaendert=geaendert, dom_geaendert=dom_geaendert,
                verlust_mittel=float(np.mean(verluste)), verlust_max=float(max(verluste)), zeilen=zeilen)


def satz_greedy(schrittweite, k, phi10, zufalls_seed, anzahl=ANZAHL):
    """Experiment 2: Greedy auf der Hülle bei exakt konkaven Instanzen mit der gewählten Schrittweite: (exakt abgerundet, exakt mit Weiterfüllen, m)."""
    ea = ew = 0
    zeilen = []
    for i in range(anzahl):
        rng = G.instanz_des_satzes(zufalls_seed, KENNUNG_GREEDY, i)
        klassen, c = G.instanz_schritt(schrittweite, k, phi10, rng)
        a = analysiere(klassen, c)
        ea += int(a.g0 == a.z)
        ew += int(a.g1 == a.z)
        zeilen.append(dict(nr=i + 1, c=a.c, z=a.z, g0=a.g0, g1=a.g1, lp=int(a.lp + 1e-7)))
    return dict(m=anzahl, exakt_ab=ea, exakt_wf=ew, zeilen=zeilen)


def mini_analyse(budget=MINI_BUDGET):
    return analysiere([(list(ws), list(ps)) for ws, ps in MINI_KLASSEN], budget)


def lp_fakten(a):
    """LP-Wert als Bruch und gebrochen genommene Schritte [(Klasse, Schritt, Anteil)] der Eckpunktlösung über die Hülle."""
    return LP.lp_exakt(a.st, a.c)


def budget_zeilen(bmax):
    """Experiment 4: je Budget 0..bmax Optimum und Hüllen-Optimum des Mini-Hauses."""
    return [(b, mini_analyse(b).z, mini_analyse(b).z_hull) for b in range(bmax + 1)]


# ------------------------------------------------------------------------------------------------ Verdikte: Kategorien
def kategorie_streichen(m, dom_aktiv, hull_plus, geaendert, dom_geaendert):
    """Experiment 1. dom_aktiv: Instanzen, in denen die Dominanz mindestens eine Stufe streicht; hull_plus: Instanzen, in denen die Hülle über die Dominanz
    hinaus streicht; geaendert: Instanzen mit Hüllen-Optimum unter dem Optimum; dom_geaendert: Instanzen, in denen die Dominanz das Optimum ändert (muss 0 sein)."""
    if dom_geaendert > 0:
        return "FEHLER_DOMINANZ"
    if hull_plus == 0:
        return "NICHTS_GESTRICHEN" if dom_aktiv == 0 else "NUR_DOMINANZ"
    if geaendert == 0:
        return "HUELLE_OHNE_VERLUST"
    if m > 1 and geaendert < RAUSCH:
        return "RAUSCHEN"
    return "HUELLE_VERLIERT"


def kategorie_greedy(m, exakt_ab, exakt_wf):
    """Experiment 2. exakt_ab / exakt_wf: Instanzen, in denen Greedy abgerundet bzw. mit Weiterfüllen das Optimum trifft."""
    if exakt_ab == m:
        return "ALLE_EXAKT"
    if exakt_wf == exakt_ab:
        return "GLEICHSTAND_ABWEICHUNG" if exakt_ab > 0 else "NIE_EXAKT"
    if abs(exakt_wf - exakt_ab) < RAUSCH:
        return "RAUSCHEN"
    return "ABWEICHUNG"


def kategorie_schranke(z_start, z_opt, n_gestrichen, n_stufen):
    """Experiment 3. n_gestrichen: von der Schranke gestrichene Stufen von n_stufen (nach der Dominanz übrig)."""
    if z_start < 0 or z_start > z_opt:
        return "UNZULAESSIG"
    if n_stufen > 0 and n_gestrichen == n_stufen:
        return "ALLE_FALLEN"
    if n_gestrichen == 0:
        return "NICHTS"
    return "STREICHT"


def kategorie_budget(z_opt, z_hull):
    """Experiment 4 (Schieber über das Budget)."""
    if z_opt == 0:
        return "OPTIMUM_NULL"
    if z_hull == z_opt:
        return "KEIN_VERLUST"
    return "VERLUST"


# ------------------------------------------------------------------------------------------------ Verdikte: Texte (kind, text)
def verdikt_streichen(r):
    m, k = r["m"], kategorie_streichen(r["m"], r["dom_aktiv"], r["hull_plus"], r["geaendert"], r["dom_geaendert"])
    if k == "FEHLER_DOMINANZ":
        return "error", f"Programmfehler: Die Dominanz hat das Optimum in {r['dom_geaendert']} von {m} Instanzen verändert. Das darf nie passieren."
    if k == "NICHTS_GESTRICHEN":
        return "info", f"In diesen {m} Instanzen streicht weder die Dominanz noch die Hülle eine Stufe: Es gibt nichts zu verlieren, das Optimum bleibt gleich."
    if k == "NUR_DOMINANZ":
        return "info", (f"Die Dominanz streicht in {r['dom_aktiv']} von {m} Instanzen Stufen, die Hülle darüber hinaus in keiner. "
                        "Das Optimum bleibt gleich: Die Dominanz ändert es nie.")
    if k == "HUELLE_OHNE_VERLUST":
        return "info", (f"Die Hülle streicht in {r['hull_plus']} von {m} Instanzen zusätzliche Stufen, aber das Optimum bleibt in allen {m} gleich: "
                        "in dieser Stichprobe kein Effekt.")
    if k == "RAUSCHEN":
        return "info", (f"Die Hülle streicht in {r['hull_plus']} von {m} Instanzen zusätzliche Stufen, und das Optimum ändert sich in {r['geaendert']} von {m}. "
                        f"Bei weniger als {RAUSCH} von {m} gilt das als kein klarer Unterschied bei {m} Instanzen.")
    return "warning", (f"Streicht man auch die Stufen unter der Hülle, ändert sich das Optimum in {r['geaendert']} von {m} Instanzen, "
                       f"im Mittel über alle {m} um {pct(r['verlust_mittel'])} (Instanzen ohne Änderung zählen mit 0), in der ungünstigsten Instanz um "
                       f"{pct(r['verlust_max'])}. Die Dominanz allein ändert das Optimum in keiner.")


def verdikt_greedy(r, gleiche_schrittweite=False):
    m, ab, wf = r["m"], r["exakt_ab"], r["exakt_wf"]
    k = kategorie_greedy(m, ab, wf)
    zahlen = f"abgerundet in {ab} von {m} Instanzen, mit Weiterfüllen in {wf} von {m}"
    if k == "ALLE_EXAKT":
        zusatz = (" Bei gleicher Schrittweite in allen Maßnahmen folgt das aus dem Aufbau (Skalierung auf die Einheitsaufgabe)."
                  if gleiche_schrittweite else " Bei dieser Schrittweite ist das keine Regel, nur das Ergebnis dieser Stichprobe.")
        return "success", f"Greedy auf der Hülle trifft das Optimum {zahlen}.{zusatz}"
    if k == "NIE_EXAKT":
        return "warning", f"Greedy trifft das Optimum in keiner der {m} Instanzen (weder abgerundet noch mit Weiterfüllen)."
    if k == "GLEICHSTAND_ABWEICHUNG":
        return "warning", f"Greedy trifft das Optimum nicht immer: {zahlen}; beide Fassungen sind gleich gut."
    if k == "RAUSCHEN":
        return "info", f"Greedy trifft das Optimum {zahlen}. Der Unterschied der beiden Fassungen liegt unter {RAUSCH}: kein klarer Unterschied bei {m} Instanzen."
    return "warning", f"Greedy weicht vom Optimum ab: {zahlen}."


def verdikt_schranke(r):
    k = kategorie_schranke(r["start"], r["z"], r["gestrichen"], r["uebrig"])
    if k == "UNZULAESSIG":
        return "error", (f"Der Startwert {r['start']} ist keine erreichbare Lösung: Er liegt außerhalb von 0 bis zum Optimum {r['z']}. "
                         "Dann wäre max(Startwert, Rest) kein Optimum; der Test wird nicht ausgeführt.")
    n, s = r["uebrig"], r["gestrichen"]
    schwer = f" (davon {r['zu_schwer']} allein schwerer als das Budget)" if r["zu_schwer"] else ""
    if k == "ALLE_FALLEN":
        return "success", f"Alle {n} Stufen fallen{schwer}: Der Startwert {r['start']} ist damit als optimal bewiesen. Der Zielwert bleibt {r['ziel']}."
    if k == "NICHTS":
        return "info", f"Die Schranke streicht keine der {n} Stufen, die nach der Dominanz übrig sind. Der Zielwert bleibt {r['ziel']}."
    auch = (" Der Startwert ist hier schon der Wert des Optimums; deshalb dürfen auch Stufen der optimalen Lösung fallen, der Zielwert bleibt trotzdem."
            if r["start"] == r["z"] else "")
    return "info", f"Die Schranke streicht {s} von {n} Stufen{schwer}. Der Zielwert bleibt {r['ziel']}.{auch}"


def verdikt_budget(budget, z_opt, z_hull):
    k = kategorie_budget(z_opt, z_hull)
    if k == "OPTIMUM_NULL":
        return "info", f"Budget {budget}: Das Optimum ist 0, es gibt keinen Verlust im Sinne eines Quotienten (0 von 0)."
    if k == "KEIN_VERLUST":
        return "info", f"Budget {budget}: Optimum {z_opt}, Hüllen-Optimum {z_hull}. Die Hülle verliert hier nichts."
    return "warning", (f"Budget {budget}: Optimum {z_opt}, Hüllen-Optimum {z_hull}. Die Hülle verliert {pct((z_opt - z_hull) / z_opt)} "
                       f"des Optimums ({z_opt - z_hull} von {z_opt}).")
