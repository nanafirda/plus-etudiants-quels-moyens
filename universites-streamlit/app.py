"""Version compacte du tableau de bord. Lancer avec streamlit run app.py."""

from pathlib import Path

import streamlit as st

import vues
from tension import tension_dashboard
from intro_scene import show_scene
from donnees import YEARS, csv, panel, totals
from graphiques import INSCRIPTIONS, PALE, VIOLET, cite, figure, player, show


TEACHING_CHAPTER = "Moyens d’enseignement"
TENSION_CHAPTER = "Universités sous tension"


def side_by_side(left_view, right_view, data):
    for slot, render in zip(st.columns(2, gap="medium"), (left_view, right_view)):
        with slot.container(border=True):
            render(data, False)


def finance_dashboard(data):
    section = st.radio("Vue financière", ["Recettes et inflation", "Recettes et dépenses"], horizontal=True)
    if section == "Recettes et inflation":
        side_by_side(vues.funding, vues.finance_ipc, data)
    else:
        side_by_side(vues.finance_trends, vues.finance_costs, data)


def replay_intro():
    for key in ("amphi_frame_selection", "amphi_frame_playing", "amphi_frame_deadline"):
        st.session_state.pop(key, None)
    st.session_state.intro = True


def introduction(data):
    counts = totals(data).inscrits
    st.html("""
        <style>
        [data-testid="stMain"]:has(.st-key-amphi),
        [data-testid="stApp"]:has(.st-key-amphi) [data-testid="stHeader"] {
            background: #160e20;
        }
        [data-testid="stApp"]:has(.st-key-amphi) [data-testid="stHeader"] button {
            color: #f5eafc;
        }
        [data-testid="stMain"]:has(.st-key-amphi) [data-testid="stMainBlockContainer"] {
            max-width: 100%; padding: 3.6rem 1rem 1.4rem;
        }
        .st-key-amphi iframe { border-radius: 14px; display: block; }
        .st-key-amphi [data-testid="stMarkdownContainer"] p,
        .st-key-amphi [data-testid="stCaptionContainer"] p { color: #e8dcf4; }
        .st-key-amphi a { color: #d3b5f1; }
        .st-key-amphi .scene-title {
            margin: 0; letter-spacing: .075em; font-size: .75rem; text-transform: uppercase;
        }
        .st-key-amphi button {
            color: #f7effc; border-color: #786588; background: #2a1c37;
        }
        .st-key-amphi button:hover:not(:disabled) {
            color: #fff; background: #453158; border-color: #bc9cd4;
        }
        .st-key-amphi button:disabled { color: #c6b8d5; opacity: .58; }
        .st-key-amphi .scene-sr {
            position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
            overflow: hidden; clip-path: inset(50%); white-space: nowrap;
        }
        </style>
    """)
    with st.container(key="amphi"):
        title, skip = st.columns([5, 1.4], vertical_alignment="center")
        title.html('<p class="scene-title" style="color:#e8dcf4">L’université sous pression ? · Panel de 40 universités</p>')
        skip.button("Passer l’intro →", key="skip_intro", width="stretch",
                    on_click=lambda: st.session_state.update(intro=False))

        show_scene(counts)
        st.markdown("**Les moyens ont-ils suivi le nombre d’inscrits dans ces 40 universités ?**")
        st.caption("Inscriptions de 2015 à 2024. Comparaison des recettes et de l’encadrement à partir de 2020.")
        cite(INSCRIPTIONS)


def university_buildings_chart():
    source = (
        "https://data.enseignementsup-recherche.gouv.fr/explore/dataset/"
        "fr-esr-patrimoine-immobilier-des-operateurs-de-l-enseignement-superieur/"
    )
    buildings = csv("patrimoine-immobilier-enseignement-superieur-2024.csv",
                    ["annee", "pays", "sub", "etat_sante"])
    french_buildings = buildings.loc[buildings.annee.eq(2024) & buildings.pays.eq("France")]
    sample = french_buildings.loc[french_buildings["sub"].gt(0)]
    highlight = "État peu ou pas satisfaisant"
    satisfactory = "État satisfaisant ou très satisfaisant"
    unknown = "État non renseigné"
    condition = sample.etat_sante.map({
        "Très satisfaisant": satisfactory,
        "Satisfaisant": satisfactory,
        "Peu satisfaisant": highlight,
        "Pas satisfaisant": highlight,
    }).fillna(unknown)
    surfaces = sample.groupby(condition)["sub"].sum().reindex([unknown, highlight, satisfactory], fill_value=0)
    total = surfaces.sum()
    if not total:
        st.info("Aucune surface renseignée pour les bâtiments situés en France en 2024.")
        return
    ordered = surfaces.div(total).mul(100).sort_values()
    st.subheader(f"En 2024, {vues.fr(ordered.loc[highlight])} % des surfaces sont en état peu ou pas satisfaisant")
    st.caption("Bâtiments des opérateurs de l’enseignement supérieur situés en France")
    chart = figure(x="Part des surfaces (%)")
    chart.add_bar(x=ordered.tolist(), y=ordered.index.tolist(), orientation="h",
                  marker_color=[VIOLET if state == highlight else PALE for state in ordered.index],
                  text=[f"{vues.fr(value)} %" for value in ordered], textposition="outside",
                  hovertemplate="%{y}<br>%{x:.1f} % des surfaces<extra></extra>")
    chart.update_xaxes(range=[0, 100], dtick=20, ticksuffix=" %")
    chart.update_yaxes(tickangle=0, categoryorder="array", categoryarray=list(ordered.index), showgrid=False)
    chart.update_layout(height=315, margin=dict(t=16, r=30, b=55), bargap=.38)
    show(chart, "compact_university_buildings")
    st.markdown(f"Sur **{vues.fr(len(french_buildings), 0)} bâtiments recensés en France**, "
                f"**{vues.fr(len(sample), 0)}** déclarent une surface utile brute positive. "
                f"Ils représentent **{vues.fr(total / 1e6)} millions de m²**.")
    st.caption("Les parts sont calculées en m² à partir des surfaces déclarées par les établissements. "
               "La barre « État non renseigné » correspond aux surfaces dont le champ d’état est vide.")
    cite(("MESR-DGESIP · Patrimoine immobilier des opérateurs de l’enseignement supérieur, export 2024", source))


def run():
    title = "Plus d’étudiants, quels moyens ?"
    st.set_page_config(page_title=title, layout="wide",
                       initial_sidebar_state="collapsed")
    st.session_state.setdefault("intro", True)
    # Le projet utilise ce réglage pour limiter la hauteur des graphiques.
    # Les vues sont appelées en mode interactif sans navigation par diapo.
    st.session_state["mode_diapos"] = True
    data = panel()
    if st.session_state.intro:
        introduction(data)
        return
    st.html("""
        <style>
        [data-testid="stMainBlockContainer"] {max-width: 1440px; padding-top: 2rem;}
        [data-testid="stHeading"] h1 {font-size: clamp(1.7rem, 3.2vw, 2.45rem);}
        [data-testid="stHeading"] h3 {font-size: 1.14rem; line-height: 1.25;}
        </style>
    """)
    st.title(title)
    with st.sidebar:
        st.button("Revoir l’introduction", on_click=replay_intro)
        pdf = Path(__file__).with_name("sources-donnees.pdf")
        if pdf.is_file():
            st.download_button("Télécharger la fiche des sources", pdf.read_bytes(),
                               file_name=pdf.name, mime="application/pdf")
    chapter = st.segmented_control("Chapitre", ["Demande", "Finances", TEACHING_CHAPTER, TENSION_CHAPTER],
                                   default="Demande", required=True, label_visibility="collapsed")
    if chapter == "Demande":
        section = st.radio("Vue des inscriptions", ["Facteurs de la hausse", "Bac et poursuite d’études"],
                           horizontal=True)
        side_by_side(vues.inscriptions,
                     vues.contributions_demande if section == "Facteurs de la hausse" else vues.mecanismes,
                     data)
    elif chapter == "Finances":
        finance_dashboard(data)
    elif chapter == TEACHING_CHAPTER:
        staff_slot, buildings_slot = st.columns(2, gap="medium")
        with staff_slot.container(border=True):
            vues.staff_per_thousand(data, False)
        with buildings_slot.container(border=True):
            university_buildings_chart()
    else:
        tension_dashboard(data)


if __name__ == "__main__":
    run()
