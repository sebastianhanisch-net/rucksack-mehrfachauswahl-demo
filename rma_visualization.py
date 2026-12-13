"""Plotly-Figuren der Demo. Alle Achsen fest (fixedrange), damit Touch-Scrollen auf der Seite nicht am Diagramm hängen bleibt."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import rma_constants as C

_LAYOUT = dict(margin=dict(l=40, r=10, t=40, b=40), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))


def _fest(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_stufen(a, klassen_idx, status_je_klasse, namen=None, spalten=3):
    """Die Stufen ausgewählter Maßnahmen als Punkte (Aufwand waagerecht, Wirkung senkrecht), nach Status gefärbt, dazu die obere Hülle als Linie.

    status_je_klasse: {Klassenindex: Liste der Status je Stufe} (rma_evaluation.stufenstatus)."""
    n = len(klassen_idx)
    zeilen = (n + spalten - 1) // spalten
    titel = [(namen[i] if namen else f"Maßnahme {i + 1}") for i in klassen_idx]
    fig = make_subplots(rows=zeilen, cols=min(spalten, n), subplot_titles=titel, horizontal_spacing=0.07, vertical_spacing=0.18 if zeilen > 1 else 0.1)
    gezeigt = set()
    for pos, ci in enumerate(klassen_idx):
        r, c = pos // spalten + 1, pos % spalten + 1
        ws, ps = a.klassen[ci]
        hw = [ws[i] for i in a.hul[ci]]
        hp = [ps[i] for i in a.hul[ci]]
        fig.add_trace(go.Scatter(x=hw, y=hp, mode="lines", line=dict(color=C.COLOR_HUELLE, width=2), name="obere Hülle", legendgroup="huelle",
                                 showlegend="huelle" not in gezeigt, hoverinfo="skip"), row=r, col=c)
        gezeigt.add("huelle")
        for status, farbe in C.STATUS_FARBEN.items():
            idx = [i for i, s in enumerate(status_je_klasse[ci]) if s == status]
            if not idx:
                continue
            fig.add_trace(go.Scatter(x=[ws[i] for i in idx], y=[ps[i] for i in idx], mode="markers", marker=dict(color=farbe, size=11, line=dict(width=1, color="white")),
                                     name=status, legendgroup=status, showlegend=status not in gezeigt,
                                     hovertemplate="Aufwand %{x}, Wirkung %{y}<extra>" + status + "</extra>"), row=r, col=c)
            gezeigt.add(status)
    fig.update_xaxes(title_text="Aufwand", title_standoff=2)
    fig.update_yaxes(title_text="Wirkung", title_standoff=2)
    fig.update_layout(height=300 * zeilen + 60, **_LAYOUT)
    return _fest(fig)


def build_budget(zeilen, gewaehlt):
    """Optimum und Hüllen-Optimum des Mini-Hauses über das Budget; das gewählte Budget ist hervorgehoben."""
    b = [z[0] for z in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=b, y=[z[1] for z in zeilen], mode="lines+markers", name="Optimum (alle Stufen)", line=dict(color=C.COLOR_OPTIMUM, width=3)))
    fig.add_trace(go.Scatter(x=b, y=[z[2] for z in zeilen], mode="lines+markers", name="Optimum auf der Hülle", line=dict(color=C.COLOR_HUELLEN_OPT, width=2, dash="dot"),
                             marker=dict(symbol="diamond", size=9)))
    sel = [z for z in zeilen if z[0] == gewaehlt]
    if sel:
        fig.add_trace(go.Scatter(x=[gewaehlt], y=[sel[0][1]], mode="markers", marker=dict(size=18, color="rgba(0,0,0,0)", line=dict(width=3, color="#444")),
                                 name="gewähltes Budget", hoverinfo="skip"))
    fig.update_xaxes(title_text="Budget (Aufwand)", dtick=1)
    fig.update_yaxes(title_text="Wirkung")
    fig.update_layout(height=340, **_LAYOUT)
    return _fest(fig)


def build_anteile_je_k(daten, familien, namen):
    """Anteil der Instanzen, in denen die Hülle das Optimum ändert, je Maßnahmenzahl k und Familie (beide Reihen gepoolt). daten[fam][k] = (Zähler, Nenner)."""
    fig = go.Figure()
    for fam in familien:
        ks = sorted(daten[fam])
        fig.add_trace(go.Bar(x=[f"k = {k}" for k in ks], y=[100 * daten[fam][k][0] / daten[fam][k][1] for k in ks], name=namen[fam],
                             hovertemplate="%{x}: %{y:.1f} % der Instanzen<extra>" + namen[fam] + "</extra>"))
    fig.update_yaxes(title_text="Hülle ändert das Optimum in … % der Instanzen")
    fig.update_layout(height=340, barmode="group", **_LAYOUT)
    return _fest(fig)


def build_startwerte(tabelle):
    """Anteil der von der Schranke gestrichenen Stufen je Startwert (Mittel über 720 Instanzen)."""
    namen = list(tabelle)
    fig = go.Figure(go.Bar(x=namen, y=[100 * tabelle[n]["schranke_allein"] for n in namen], marker_color=C.COLOR_SCHRANKE,
                           hovertemplate="%{x}: %{y:.1f} % der übrigen Stufen<extra></extra>"))
    fig.update_yaxes(title_text="Schranke streicht … % der übrigen Stufen", range=[0, 100])
    fig.update_xaxes(title_text="Startwert")
    fig.update_layout(height=320, **_LAYOUT)
    return _fest(fig)


def build_greedy(tabelle, namen):
    """Anteil der Instanzen, in denen Greedy auf der Hülle das Optimum trifft, je Schrittweiten-Regel (abgerundet und mit Weiterfüllen)."""
    regeln = list(tabelle)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[namen[r] for r in regeln], y=[100 * tabelle[r][0] / tabelle[r][2] for r in regeln], name="abgerundet", marker_color=C.COLOR_OPTIMUM))
    fig.add_trace(go.Bar(x=[namen[r] for r in regeln], y=[100 * tabelle[r][1] / tabelle[r][2] for r in regeln], name="mit Weiterfüllen", marker_color=C.COLOR_HUELLEN_OPT))
    fig.update_yaxes(title_text="Greedy trifft das Optimum in … % der Instanzen", range=[0, 105])
    fig.update_layout(height=340, barmode="group", **_LAYOUT)
    return _fest(fig)
