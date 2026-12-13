"""Rucksack-DP als Prüfer der Rucksack-Familie (0/1-Rucksack, ganze Zahlen, Tabelle über die Kapazität).

Besitzer ist `rucksack-core-demo` (Stück 1); die Stücke 3 und 5 (und 4 für `knap01`) kopieren diese Datei als `<präfix>_dp.py`, sonst gleich.
Zähleinheit: DP-Zellen n · (c + 1); sie hängt nur an Anzahl und Kapazität, nicht an den Gewinnen.
Grenze: Summe der Gewinne unter 2^62 (int64); sonst ValueError. Gegenstände mit Gewicht über c oder Gewinn <= 0 ändern das Optimum nie und werden übersprungen.
"""

from __future__ import annotations

import numpy as np

_INT64_GRENZE = 1 << 62


def _pruefe_eingabe(w, p, c: int) -> None:
    if len(w) != len(p):
        raise ValueError("Gewichte und Gewinne verschieden lang")
    if c < 0:
        raise ValueError("Kapazität darf nicht negativ sein")
    if any(int(x) < 0 for x in w):
        raise ValueError("Gewichte dürfen nicht negativ sein")
    if sum(max(0, int(x)) for x in p) >= _INT64_GRENZE:
        raise ValueError("Summe der Gewinne zu groß für int64")


def zellen(n: int, c: int) -> int:
    """DP-Zellen n · (c + 1)."""
    return n * (c + 1)


def knap01(values, weights, cap: int) -> int:
    """Bester Wert eines 0/1-Rucksacks (ganze Zahlen), DP über die Kapazität. cap = 0 erlaubt Gegenstände mit Gewicht 0."""
    _pruefe_eingabe(weights, values, cap)
    dp = np.zeros(cap + 1, dtype=np.int64)
    for v, wt in zip(values, weights):
        wt = int(wt)
        v = int(v)
        if wt > cap or v <= 0:
            continue
        dp[wt:] = np.maximum(dp[wt:], dp[: cap + 1 - wt] + v)
    return int(dp[cap])


def dp_knapsack(w, p, c: int) -> tuple[int, int]:
    """Rückgabe (Optimalwert, Zellen n · (c + 1))."""
    return knap01(p, w, c), zellen(len(w), c)


def dp_wert(w, p, c: int) -> int:
    return knap01(p, w, c)


def dp_loesung(w, p, c: int, max_zellen: int = 20_000_000) -> tuple[int, list[int]]:
    """Optimalwert und EIN optimaler Vektor x (0/1) per Rückverfolgung der vollen Tabelle (Speicher n · (c + 1) Zellen, begrenzt durch `max_zellen`).

    Gleichstandsregel: Gegenstand i wird nur genommen, wenn es den Wert strikt verbessert (bei Gleichstand wird er weggelassen, gehend vom letzten
    Gegenstand zum ersten); bei mehreren Optima ist das genau eine feste Wahl."""
    _pruefe_eingabe(w, p, c)
    n = len(w)
    if n * (c + 1) > max_zellen:
        raise ValueError("Tabelle zu groß für die Rückverfolgung")
    tab = np.zeros((n + 1, c + 1), dtype=np.int64)
    for i in range(n):
        wi, pi = int(w[i]), int(p[i])
        tab[i + 1] = tab[i]
        if wi <= c and pi > 0:
            tab[i + 1, wi:] = np.maximum(tab[i, wi:], tab[i, : c + 1 - wi] + pi)
    x = [0] * n
    cap = c
    for i in range(n - 1, -1, -1):
        if tab[i + 1, cap] != tab[i, cap]:
            x[i] = 1
            cap -= int(w[i])
    return int(tab[n, c]), x
