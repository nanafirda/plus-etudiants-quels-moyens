"""Vue d’ensemble interactive en quatre panneaux pour L’université sous pression."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import vues
from app import (
    TEACHING_CHAPTER, europe_dashboard, finance_dashboard, introduction, replay_intro,
    side_by_side, university_buildings_chart,
)
from donnees import RECENT, european, panel, totals
from graphiques import (
    CONTRACTUELS, FINANCES, GRAY, INSEE, INSCRIPTIONS, PALE, SOURCES,
    TITULAIRES, VIOLET, axis_range, cite, figure, show,
)


def short_bars(values, unit, highlight, key, *, decimals=1, suffix=""):
    """Garder la même échelle pour toutes les barres d’un panneau."""
    colors = [VIOLET if name == highlight else PALE for name in values.index]
    labels = [vues.fr(value, decimals) + suffix for value in values]
    chart = figure(go.Bar(
        x=values, y=list(values.index), orientation="h", marker_color=colors,
        text=labels, textposition="outside", cliponaxis=False,
        hovertemplate="%{y} · %{text}<extra></extra>",
    ), x=unit)
    lower, upper = axis_range(values, zero=True)
    chart.update_layout(height=168, margin=dict(t=6, r=62, b=38, l=12))
    chart.update_xaxes(range=[min(lower, 0) if values.min() < 0 else 0, upper],
                       fixedrange=True, nticks=5, showgrid=True)
    chart.update_yaxes(categoryorder="array", categoryarray=list(reversed(values.index)), showgrid=False)
    show(chart, key)


def europe_card():
    countries = european().dropna(subset=["depenses"])
    complete = countries.groupby("annee").pays.nunique()
    latest = int(complete[complete.eq(8)].index.max())
    values = countries.loc[countries.annee.eq(latest)].set_index("pays").depenses
    comparison = pd.Series({"France": values.France, "Moyenne des 8 pays": values.mean()})
    st.subheader("Europe · Dépenses publiques par étudiant")
    short_bars(comparison, f"Standard de pouvoir d’achat · {latest}", "France",
               "vue_europe", decimals=0)


def demand_card(frame, end):
    values = frame.loc[:end, "inscrits"].div(1000)
    chart = figure(go.Scatter(
        x=values.index, y=values, mode="lines+markers",
        line=dict(color=VIOLET, width=3), marker=dict(size=6),
        hovertemplate="Rentrée %{x} · %{y:,.1f} milliers d’inscrits<extra></extra>",
    ), y="En milliers")
    chart.update_layout(height=168, margin=dict(t=6, r=14, b=38, l=12))
    chart.update_xaxes(tickvals=sorted({values.index[0], 2020, end}))
    chart.update_yaxes(range=axis_range(frame.inscrits.div(1000)), nticks=4)
    st.subheader("Demande · Nombre d’inscrits")
    show(chart, "vue_demande")


def finance_card(frame, end):
    start = RECENT[0]
    amounts = frame[["recettes", "recettes_reelles"]].div(frame.inscrits, axis=0)
    change = amounts.loc[end].div(amounts.loc[start]).sub(1).mul(100)
    values = pd.Series({"Euros courants": change.recettes, "Après inflation": change.recettes_reelles})
    st.subheader("Finances · Recettes par étudiant")
    short_bars(values, f"Variation {start}–{end} (%)", "Après inflation", "vue_finances", suffix=" %")


def staff_card(frame, end):
    changes = frame[["inscrits", "enseignants"]].pct_change().loc[end].mul(100)
    values = pd.Series({"Inscrits": changes.inscrits, "Enseignants recensés": changes.enseignants})
    st.subheader("Moyens humains · Inscrits et enseignants")
    short_bars(values, f"Variation {end - 1}–{end} (%)", "Inscrits", "vue_personnel", suffix=" %")


def overview(data, controls):
    end = controls.select_slider("Rentrée de fin du panel", options=RECENT[1:], value=RECENT[-1])
    frame = totals(data)
    with st.container(key="grille_themes"):
        top_left, top_right = st.columns(2, gap="medium")
        with top_left.container(border=True):
            europe_card()
        with top_right.container(border=True):
            demand_card(frame, end)
        bottom_left, bottom_right = st.columns(2, gap="medium")
        with bottom_left.container(border=True):
            finance_card(frame, end)
        with bottom_right.container(border=True):
            staff_card(frame, end)
    with st.expander("Périmètre et sources"):
        st.caption("40 universités pour les inscriptions, les finances et les enseignants. "
                   "La comparaison Europe porte sur huit pays à la dernière année complète.")
        cite(*SOURCES["europe_bars"], INSCRIPTIONS, FINANCES, INSEE, TITULAIRES, CONTRACTUELS)


def exploration(data):
    section = st.segmented_control("Chapitre", ["Europe", "Demande", "Finances", TEACHING_CHAPTER],
                                   default="Demande", required=True)
    if section == "Europe":
        europe_dashboard()
    elif section == "Demande":
        view = st.radio("Vue des inscriptions", ["Facteurs de la hausse", "Bac et poursuite d’études"],
                        horizontal=True)
        side_by_side(vues.inscriptions,
                     vues.contributions_demande if view == "Facteurs de la hausse" else vues.mecanismes,
                     data)
    elif section == "Finances":
        finance_dashboard(data)
    else:
        university_buildings_chart()


def run():
    st.set_page_config(page_title="L’université sous pression ? · Vue d’ensemble",
                       layout="wide", initial_sidebar_state="collapsed")
    st.session_state.setdefault("intro", False)
    st.session_state["mode_diapos"] = True  # Le module commun utilise ce réglage pour la hauteur des figures.
    data = panel()
    if st.session_state.intro:
        introduction(data)
        return
    st.html("""
        <style>
        [data-testid="stMainBlockContainer"] {max-width: 1330px; padding-top: 2rem; padding-bottom: 1.5rem;}
        [data-testid="stHeading"] h1 {font-size: clamp(1.7rem, 3.2vw, 2.45rem);}
        .st-key-grille_themes h3 {font-size: 1.1rem; line-height: 1.22; padding: 0;}
        .st-key-grille_themes [data-testid="stVerticalBlockBorderWrapper"] {border-color: #e6deed;}
        </style>
    """)
    st.title("L’université sous pression ?")
    left, right = st.columns([1.25, 1], gap="medium")
    page = left.segmented_control("Navigation", ["Vue d’ensemble", "Explorer les graphiques"],
                                  default="Vue d’ensemble", required=True, label_visibility="collapsed")
    with st.sidebar:
        st.button("Revoir l’introduction", on_click=replay_intro)
        pdf = Path(__file__).with_name("sources-donnees.pdf")
        if pdf.is_file():
            st.download_button("Télécharger la fiche des sources", pdf.read_bytes(),
                               file_name=pdf.name, mime="application/pdf")
    if page == "Vue d’ensemble":
        overview(data, right)
    else:
        exploration(data)


if __name__ == "__main__":
    run()
