"""LP-Relaxation der Mehrfachauswahl über die Hülle, Greedy und obere Schranken (Dyer/Zemel-Greedy; Quellen: README, Lesestufe dort).

Eingabe sind immer die **Hüllen-Klassen** (Ecken der oberen Hülle je Klasse, die erste Ecke ist die Nullstufe (0, 0)). Ein „Schritt“ ist die
Strecke zwischen zwei aufeinanderfolgenden Ecken einer Klasse: (Steigung, Gewichtszuwachs dw, Gewinnzuwachs dp, Klasse, Nummer).
Der LP-Wert ergibt sich, wenn man die Schritte nach fallender Steigung nimmt, bis das Budget erreicht ist; der letzte Schritt wird anteilig genommen.
"""
from fractions import Fraction

import numpy as np


def schritte(hull_klassen):
    """Alle Schritte, nach fallender Steigung sortiert (Gleichstand: kleinere Klasse, kleinere Nummer)."""
    st = []
    for ci, (ws, ps) in enumerate(hull_klassen):
        if not (ws and ws[0] == 0 and ps[0] == 0):
            raise ValueError("jede Klasse muss mit der Nullstufe (0, 0) beginnen")
        for a in range(len(ws) - 1):
            dw = ws[a + 1] - ws[a]
            dpv = ps[a + 1] - ps[a]
            st.append((dpv / dw, dw, dpv, ci, a))
    st.sort(key=lambda s: (-s[0], s[3], s[4]))
    return st


def lp_wert(st, c):
    """LP-Wert (Gleitkomma) über die Schritte."""
    rest = c
    val = 0.0
    for _, dw, dpv, _, _ in st:
        if dw <= rest:
            rest -= dw
            val += dpv
        else:
            val += dpv * (rest / dw)
            break
    return val


def lp_exakt(st, c):
    """LP-Wert als Bruch und die gebrochen genommenen Schritte [(Klasse, Nummer, Anteil)] (höchstens einer: der Schritt, der nicht mehr passt)."""
    rest = Fraction(c)
    val = Fraction(0)
    gebrochen = []
    for _, dw, dpv, ci, a in st:
        if dw <= rest:
            rest -= dw
            val += dpv
        else:
            if rest > 0:
                gebrochen.append((ci, a, rest / dw))
                val += dpv * rest / dw
            break
    return val, gebrochen


def greedy_ganzzahlig(st, c, weiterfuellen):
    """Ganzzahliger Greedy auf der Hülle. Ohne Weiterfüllen („abgerundet“): beim ersten Schritt, der nicht mehr passt, Schluss (abgerundete
    LP-Lösung). Mit Weiterfüllen: später folgende Schritte nehmen, die noch passen und deren Vorgängerschritt in der Klasse genommen ist."""
    rest = c
    val = 0
    pos = {}
    for _, dw, dpv, ci, a in st:
        if pos.get(ci, 0) != a:
            continue
        if dw <= rest:
            rest -= dw
            val += dpv
            pos[ci] = a + 1
        elif not weiterfuellen:
            break
    return val


class Schranke:
    """Obere LP-Schranken „Klasse ci hat die Stufe (w, p)“ mit exakter Ganzzahlrechnung (abgerundet).

    Je Klasse werden einmal die kumulierten Gewichte und Gewinne der Schritte aller **anderen** Klassen berechnet; danach kostet jede Stufe
    eine Binärsuche. `floor_ub(ci, w, p)` = p + ⌊LP-Wert der übrigen Klassen bei Budget c − w⌋ (alle Summanden ganzzahlig bis auf den letzten Bruch)."""

    def __init__(self, st, c):
        self.c = c
        self._st = st
        self._je_klasse = {}

    def _kumuliert(self, ci):
        if ci not in self._je_klasse:
            dw = np.array([s[1] for s in self._st if s[3] != ci], dtype=np.int64)
            dp = np.array([s[2] for s in self._st if s[3] != ci], dtype=np.int64)
            self._je_klasse[ci] = (np.cumsum(dw), np.cumsum(dp), dw, dp)
        return self._je_klasse[ci]

    def floor_ub(self, ci, w, p):
        rest = self.c - w
        if rest < 0:
            return None
        cw, cp, dw, dp = self._kumuliert(ci)
        j = int(np.searchsorted(cw, rest, side="right"))   # j Schritte passen ganz
        val = int(cp[j - 1]) if j > 0 else 0
        genutzt = int(cw[j - 1]) if j > 0 else 0
        if j < len(dw):
            val += (int(dp[j]) * (rest - genutzt)) // int(dw[j])
        return p + val
