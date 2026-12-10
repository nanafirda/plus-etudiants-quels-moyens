import time
from math import isfinite

import plotly.graph_objects as go
import streamlit as st

VIOLET = "#673895"
DARK = "#403831"
GRAY = "#776d64"
PALE = "#c8bfb5"
PAPER = "#ffffff"
GRID = "#e6e5e9"
WARM_GRAY = "#a29689"

# Les styles de trait et de marqueur identifient les séries, même en niveaux de gris.
SERIES_STYLES = {
    "inscrits": ("dot", "circle"),
    "recettes": ("dash", "diamond"),
    "Euros courants": ("dash", "square"),
    "Euros constants de 2020": ("solid", "circle"),
    "charges": ("solid", "square"),
    "titulaires": ("dash", "square"),
    "contractuels": ("solid", "diamond"),
    "enseignants": ("dashdot", "circle-open"),
    "enseignants_chercheurs": ("longdash", "triangle-up"),
    "autres_titulaires": ("longdashdot", "x"),
    "Observé": ("solid", "circle"),
    "Situation actuelle": ("solid", "circle"),
    "Adaptation proportionnelle": ("dot", "square"),
    "Investissement renforcé": ("dash", "diamond"),
}


MESR = "https://data.enseignementsup-recherche.gouv.fr/explore/dataset"
INSCRIPTIONS = (
    "MESR · inscriptions SISE", f"{MESR}/fr-esr-statistiques-sur-les-effectifs-d-etudiants-inscrits-par-etablissement-hcp/",
)
FINANCES = ("MESR · comptes financiers", f"{MESR}/fr-esr-operateurs-indicateurs-financiers/")
TITULAIRES = ("DGRH · titulaires", f"{MESR}/fr-esr-enseignants-titulaires-esr-public/")
CONTRACTUELS = ("DGRH · non-permanents", f"{MESR}/fr-esr-enseignants-nonpermanents-esr-public/")
INSEE = ("Insee · IPC", "https://www.insee.fr/fr/statistiques/serie/001759970")
SOURCES = {
    "europe_bars": (("Eurostat · dépenses d’éducation (CITE 5–8)",
                     "https://ec.europa.eu/eurostat/databrowser/view/educ_uoe_fine09/default/table"),),
    "inscrits_plot": (INSCRIPTIONS,),
    "inscrits_repli": (INSCRIPTIONS, ("SIES · effectifs universitaires à la rentrée 2022",
                                     "https://www.enseignementsup-recherche.gouv.fr/fr/effectifs-universitaires-en-2022-2023-91085")),
    "sies_contrib": (("SIES · note 2025-07",
                     "https://www.enseignementsup-recherche.gouv.fr/fr/projections-des-effectifs-dans-l-enseignement-superieur-pour-les-rentrees-de-2024-2033-99182"),),
    "population": (("Eurostat · population au 1er janvier",
                   "https://ec.europa.eu/eurostat/databrowser/view/demo_pjan/default/table"),),
    "bac_generation": (("DEPP · proportion de bacheliers dans une génération",
                       "https://data.education.gouv.fr/explore/dataset/fr-en-proportion-de-bacheliers-dans-une-generation/"),),
    "poursuite": (("SIES · taux de poursuite par académie",
                  f"{MESR}/fr-esr-taux-poursuite-enseignement-superieur-par-academie/"),),
    "funding_parts": (FINANCES,),
    "inflation_comparison": (INSCRIPTIONS, FINANCES, INSEE),
    "finances_trends": (INSCRIPTIONS, FINANCES),
    "charges_parts": (FINANCES,),
    "charges_detail": (FINANCES,),
    "staff_changes": (TITULAIRES, CONTRACTUELS),
    "staff_per_1000": (INSCRIPTIONS, TITULAIRES, CONTRACTUELS),
    "staff_trajectory": (INSCRIPTIONS, TITULAIRES, CONTRACTUELS),
    "staff_lines": (INSCRIPTIONS, TITULAIRES, CONTRACTUELS),
    "staff_variations": (INSCRIPTIONS, TITULAIRES, CONTRACTUELS),
    "ratio_components": (INSCRIPTIONS, TITULAIRES, CONTRACTUELS),
    "distribution": (INSCRIPTIONS, TITULAIRES, CONTRACTUELS),
    "quadrants": (INSCRIPTIONS, FINANCES, INSEE, TITULAIRES, CONTRACTUELS),
}


def cite(*sources):
    st.caption("Sources · " + " · ".join(f"[{label}]({url})" for label, url in sources))


def figure(*traces, x="", y="", **layout):
    chart = go.Figure(traces)
    chart.update_layout(
        template="plotly_white", height=400, paper_bgcolor=PAPER,
        plot_bgcolor=PAPER, font=dict(family="Arial, sans-serif", color=DARK, size=14),
        margin=dict(l=65, t=40, r=32, b=58), separators=", ",
        xaxis=dict(title=x, showgrid=False, automargin=True, zerolinecolor=PALE),
        yaxis=dict(title=y, gridcolor=GRID, nticks=5, automargin=True, zerolinecolor=GRAY),
        legend=dict(orientation="h", x=0, y=1.07),
        **layout,
    )
    return chart


def show(chart, key):
    if st.session_state.get("mode_diapos"):
        chart.update_layout(height=min(chart.layout.height or 400, 340))
    st.plotly_chart(chart, key=key, width="stretch", theme=None,
                    config={"displaylogo": False, "scrollZoom": False})
    if key in SOURCES:
        cite(*SOURCES[key])


def label_endpoints(chart, endpoints, bounds):
    if not endpoints or bounds is None:
        return
    chart.update_layout(showlegend=False, margin=dict(r=178))
    lower, upper = bounds
    gap = (upper - lower) * .077
    points = sorted(endpoints, key=lambda point: point[0])
    positions = []
    for value, _, _ in points:
        previous = positions[-1] + gap if positions else lower + gap / 2
        positions.append(max(value, previous))
    positions[-1] = min(positions[-1], upper - gap / 2)
    for i in range(len(positions)-2, -1, -1):
        positions[i] = min(positions[i], positions[i+1]-gap)
    for (value, label, active), position in zip(points, positions):
        color = VIOLET if active else DARK
        chart.add_shape(type="line", xref="paper", yref="y", x0=.954, x1=1.014,
                        y0=value, y1=position, line=dict(color=color, width=1))
        chart.add_annotation(xref="paper", x=1.025, y=position, xanchor="left",
                             text=f"<b>{label}</b>" if active else label,
                             showarrow=False, font=dict(color=color, size=12))


def lines(frame, labels, unit, key, *, domain=None, full=None, focus=None, zero=False, point_note=None):
    domain = tuple(frame.index) if domain is None else domain
    whole = frame if full is None else full
    bounds = axis_range(whole.loc[:, list(labels)], zero=zero)
    chart = figure(y=unit, x="Année")
    span = domain[-1] - domain[0]
    chart.update_xaxes(range=[domain[0]-.2, domain[-1]+max(.2, span*.05)], tickvals=domain)
    chart.update_yaxes(range=bounds)
    endpoints = []
    for column, label in labels.items():
        active = column == focus or len(labels) == 1
        color = VIOLET if active else GRAY
        dash, symbol = SERIES_STYLES.get(column, ("solid", "circle"))
        chart.add_scatter(x=frame.index, y=frame[column], name=label, mode="lines+markers",
                          line=dict(color=color, width=3 if active else 1.8, dash=dash),
                          marker=dict(size=8 if active else 6, symbol=symbol))
        last = frame[column].dropna()
        if len(last) and last.index[-1] == domain[-1]:
            endpoints.append((last.iloc[-1], label, active))
    if len(endpoints) == len(labels) and len(labels) > 1:
        label_endpoints(chart, endpoints, bounds)
    elif len(labels) == 1:
        chart.update_layout(showlegend=False)
    if point_note is not None:
        year, value, note = point_note
        chart.add_annotation(x=year, y=value, text=note, ax=-30, ay=-32,
                             arrowcolor=VIOLET, font=dict(color=VIOLET, size=13), bgcolor=PAPER)
    show(chart, key)


def axis_range(values, *, zero=False):
    lo, hi = (values.min().min(), values.max().max()) if values.ndim == 2 else (values.min(), values.max())
    if not isfinite(lo) or not isfinite(hi):
        return None
    if zero:
        lo, hi = min(0, lo), max(0, hi)
    pad = max((hi-lo) * 0.14, abs(hi) * 0.01, 0.01)
    return [lo-pad, hi+pad]


def horizontal(series, key, *, unit, highlights=(), mean=None, decimals=1, extent=None, outside=False):
    colors = [VIOLET if not highlights or x in highlights else PALE for x in series.index]
    trace = go.Bar(x=series, y=series.index, orientation="h", marker_color=colors,
                   texttemplate=f"%{{x:,.{decimals}f}}", textposition="outside" if outside else "auto",
                   textfont=dict(color=[DARK if outside or c != VIOLET else PAPER for c in colors]))
    chart = figure(trace, x=unit)
    chart.update_yaxes(type="category", tickmode="array", tickvals=list(series.index),
                       categoryorder="array", categoryarray=list(series.index), showgrid=False)
    if extent is not None:
        chart.update_xaxes(range=extent)
    elif series.min() >= 0:
        chart.update_xaxes(rangemode="tozero")
    if mean is not None:
        chart.add_vline(x=mean, line_dash="dot", line_color=GRAY, annotation_text="Moyenne des pays",
                        annotation_position="top right")
    show(chart, key)


def player(options, key, draw, *, label="Année", default=None, interval=1.1, show_slider=True,
           autoplay=False, controls_after=False, play_label="▶ Lecture"):
    """Sélection native et lecture temporisée par un fragment Streamlit."""
    value, active, deadline = f"{key}_selection", f"{key}_playing", f"{key}_deadline"
    st.session_state.setdefault(value, options[-1] if default is None else default)
    if st.session_state[value] not in options:
        st.session_state[value] = options[-1]
    st.session_state.setdefault(active, autoplay)
    if st.session_state[active]:
        st.session_state.setdefault(deadline, time.monotonic() + interval)

    def start():
        st.session_state[value] = options[0]
        st.session_state[active] = True
        st.session_state[deadline] = time.monotonic() + interval

    def stop():
        st.session_state[active] = False

    def next_step():
        stop()
        current = st.session_state.get(value, options[0] if default is None else default)
        index = options.index(current) if current in options else 0
        st.session_state[value] = options[(index + 1) % len(options)]

    def controls():
        if len(options) > 1:
            a, b, c = st.columns(3)
            a.button(play_label, key=f"{key}_play", on_click=start, disabled=st.session_state[active])
            b.button("Pause", key=f"{key}_stop", on_click=stop, disabled=not st.session_state[active])
            c.button("Étape suivante →", key=f"{key}_advance", on_click=next_step)

    if not controls_after:
        controls()
    scheduled = st.session_state[active]

    @st.fragment(run_every=interval if scheduled else None)
    def render():
        if scheduled and not st.session_state[active]:
            st.rerun()
        if st.session_state[active] and time.monotonic() >= st.session_state[deadline]:
            index = min(options.index(st.session_state[value]) + 1, len(options)-1)
            st.session_state[value] = options[index]
            st.session_state[deadline] = time.monotonic() + interval
            if index == len(options)-1:
                stop()
                st.rerun()
        selected = st.session_state[value]
        if show_slider and len(options) > 1:
            selected = st.select_slider(label, options=options, key=value, on_change=stop)
        draw(selected)

    render()
    if controls_after:
        controls()
