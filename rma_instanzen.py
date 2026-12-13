"""Erzeuger erfundener Instanzen der Mehrfachauswahl (kein Pisinger-Erzeuger: die Kurvenform ist hier der Befund).

Eine Instanz besteht aus k Klassen (Maßnahmen) mit je 3 bis 8 Stufen über der Nullstufe (0, 0). Der Gewichtszuwachs je Stufe (Aufwand) liegt in
1..dwmax; das Budget ist c = ⌊φ · Summe der größten Gewichte⌋ mit φ = phi10 / 10. Die Kurvenform (Gewinn über Aufwand) gibt die Familie vor:

* **konkav**: Steigung je Stufe streng fallend (abnehmender Grenznutzen). **konkav_einheit**: konkav, jeder Schritt Gewicht 1 (wie ein Regalplatz je Schritt).
* **konkav_rausch**: konkav, jeder Gewinn mit ±5 % Rauschen (danach nicht mehr exakt konkav, auch nicht mehr monoton).
* **s_foermig**: Steigungen steigen bis zu einer Stufe und fallen danach (erst konvex, dann konkav). **gestuft**: 2 bis 4 Schwellen, ab denen jeweils Wirkung hinzukommt.
* **gemischt**: je Klasse zufällig konkav, s_foermig oder gestuft.

Für Experiment 2 gibt `instanz_schritt` exakt konkave Instanzen mit wählbarer Schrittweite (Gewichtszuwachs je Stufe).
"""
from rma_rng import SplitMix64, mix_seed

FAMILIEN = ["konkav", "konkav_einheit", "konkav_rausch", "s_foermig", "gestuft", "gemischt"]
REIN = ["konkav", "s_foermig", "gestuft"]
SCHRITTWEITEN = ["einheit", "gleich_2", "gleich_5", "klassenweise", "zufall_1_3", "zufall_1_20"]


def _rint(rng: SplitMix64, lo: int, hi: int) -> int:
    return lo + rng.below(hi - lo + 1)


def _konkav(rng, dw):
    """Exakt konkave Gewinne für die Gewichtszuwächse dw: Steigung je Stufe ganzzahlig und streng fallend."""
    s = _rint(rng, 200, 400)
    steigungen = []
    for _ in dw:
        steigungen.append(s)
        u = 0.6 + 0.3 * rng.random()
        s = max(1, min(s - 1, int(s * u)))
    ps = [0]
    for j, d in enumerate(dw):
        ps.append(ps[-1] + steigungen[j] * d)
    return ps


def gen_klasse(fam, rng, dwmax=20):
    """Eine Klasse (Maßnahme): (ws, ps); Stufe 0 ist (0, 0)."""
    L = _rint(rng, 3, 8)
    dw = [1] * L if fam == "konkav_einheit" else [_rint(rng, 1, dwmax) for _ in range(L)]
    ws = [0]
    for d in dw:
        ws.append(ws[-1] + d)
    W = ws[-1]
    if fam == "gemischt":
        fam = REIN[rng.below(3)]
    if fam in ("konkav", "konkav_einheit", "konkav_rausch"):
        ps = _konkav(rng, dw)
        if fam == "konkav_rausch":
            ps = [0] + [int(round(p * (0.95 + 0.10 * rng.random()))) for p in ps[1:]]
    elif fam == "s_foermig":
        j0 = _rint(rng, 2, max(2, L - 1))
        S = _rint(rng, 150, 400)
        ps = [0]
        for j in range(1, L + 1):
            sl = S * j // j0 if j <= j0 else S * (L + 1 - j) // (L + 1 - j0)
            ps.append(ps[-1] + sl * dw[j - 1])
    elif fam == "gestuft":
        T = _rint(rng, 2, 4)
        th = sorted(_rint(rng, 1, W) for _ in range(T))
        hh = [_rint(rng, 300, 1000) for _ in range(T)]
        ps = [sum(h for t, h in zip(th, hh) if t <= w) for w in ws]
    else:
        raise ValueError(fam)
    return ws, ps


def budget(klassen, phi10):
    """c = ⌊φ · Summe der größten Gewichte⌋ mit φ = phi10 / 10."""
    return (sum(ws[-1] for ws, _ in klassen) * phi10) // 10


def gen_instanz(fam, k, phi10, rng, dwmax=20):
    klassen = [gen_klasse(fam, rng, dwmax) for _ in range(k)]
    return klassen, budget(klassen, phi10)


def instanz_schritt(fam, k, phi10, rng):
    """Exakt konkave Instanz mit Schrittweiten-Regel `fam` (SCHRITTWEITEN): einheit (alle 1), gleich_2, gleich_5, klassenweise (je Klasse 1 bis 3, innerhalb
    der Klasse gleich), zufall_1_3 und zufall_1_20 (jeder Schritt zufällig)."""
    klassen = []
    for _ in range(k):
        L = _rint(rng, 3, 8)
        if fam == "einheit":
            dw = [1] * L
        elif fam == "gleich_2":
            dw = [2] * L
        elif fam == "gleich_5":
            dw = [5] * L
        elif fam == "klassenweise":
            dw = [_rint(rng, 1, 3)] * L
        elif fam == "zufall_1_3":
            dw = [_rint(rng, 1, 3) for _ in range(L)]
        elif fam == "zufall_1_20":
            dw = [_rint(rng, 1, 20) for _ in range(L)]
        else:
            raise ValueError(fam)
        ws = [0]
        for d in dw:
            ws.append(ws[-1] + d)
        klassen.append((ws, _konkav(rng, dw)))
    return klassen, budget(klassen, phi10)


def instanz_des_satzes(zufalls_seed, kennung, i):
    """Zufallsquelle der i-ten Instanz eines Satzes der Oberfläche: Zufalls-Seed der Oberfläche, Kennung des Experiments, Nummer."""
    return SplitMix64(mix_seed(zufalls_seed, kennung, i))
