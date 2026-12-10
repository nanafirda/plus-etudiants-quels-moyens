"""Conclusion : cartographie des universités sous tension et projection 2030."""

import json
from math import cos, radians

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from donnees import DATA, ID, RECENT, csv, totals
from graphiques import DARK, GRAY, PALE, PAPER, VIOLET, cite, figure, lines, show
from vues import fr, signed

PERIODES = {
    "Dernière rentrée · 2023 → 2024": "annuelle",
    "Sur la période · 2020 → 2024": "periode",
    "Projection · 2024 → 2030": "projection",
}
SCENARIOS = {"Ça va bien": "bien", "Ça reste normal": "normal", "Ça va mal": "mal"}
SIES_PROJECTIONS = (
    "SIES · projections des effectifs jusqu’en 2034 (note 2026-04)",
    "https://www.enseignementsup-recherche.gouv.fr/fr/projections-des-effectifs-d-etudiants-de-l-enseignement-superieur-jusqu-en-2034-101497",
)
OUTRE_MER = {"reunion": "La Réunion", "caledonie": "Nouvelle-Calédonie", "polynesie": "Polynésie française"}
COS = cos(radians(46.5))
DOM_Y = (45.6, 44.55, 43.5)  # encadrés outre-mer, empilés dans l’Atlantique


def projections():
    frame = csv("sies_projections_universites.csv", sep=",")
    return frame.set_index("rentree").effectif_universites


def coordonnees():
    return csv("universites_coordonnees.csv", sep=",").set_index(ID)


def contour():
    with open(DATA / "france_metropolitaine.json", encoding="utf-8") as f:
        return json.load(f)["geometry"]["coordinates"]


def croissance(avant, apres):
    return 100 * (apres / avant - 1)


def indices(data, periode, scenario="normal"):
    """Indice de tension = croissance des inscrits − moyenne (budget réel, enseignants)."""
    cols = ["inscrits", "recettes_reelles", "enseignants"]
    wide = data.loc[data.annee.isin([2020, 2023, 2024])].pivot_table(index=[ID, "universite"], columns="annee", values=cols)
    if periode == "projection":
        sies = projections()
        demande = croissance(sies.loc[2024], sies.loc[2030])

        def prolonge(colonne):
            moyen = (wide[colonne][2024] / wide[colonne][2020]) ** (1 / 4) - 1
            recent = wide[colonne][2024] / wide[colonne][2023] - 1
            rythme = {"bien": pd.concat([moyen, recent], axis=1).max(axis=1),
                      "mal": pd.concat([moyen, recent], axis=1).min(axis=1)}.get(scenario, moyen)
            return 100 * ((1 + rythme) ** 6 - 1)

        frame = pd.DataFrame({"demande": demande, "budget": prolonge("recettes_reelles"),
                              "humains": prolonge("enseignants")})
    else:
        start = 2023 if periode == "annuelle" else 2020
        frame = pd.DataFrame({name: croissance(wide[col][start], wide[col][2024])
                              for name, col in (("demande", "inscrits"), ("budget", "recettes_reelles"),
                                                ("humains", "enseignants"))})
    frame["indice"] = frame.demande - (frame.budget + frame.humains) / 2
    frame["inscrits"] = wide["inscrits"][2024]
    frame = frame.reset_index().set_index(ID).join(coordonnees())
    return frame


def positions(frame):
    """Projection simple de la métropole, encadrés pour l’Île-de-France et l’outre-mer."""
    x = frame.lon * COS
    y = frame.lat.copy()
    idf = frame.zone.eq("idf")
    if idf.any():
        box = dict(x0=-5.0 * COS, x1=-1.2 * COS, y0=49.6, y1=51.4)
        lon, lat = frame.loc[idf, "lon"], frame.loc[idf, "lat"]
        sx = (box["x1"] - box["x0"] - .5) / max(lon.max() - lon.min(), .01)
        sy = (box["y1"] - box["y0"] - .55) / max(lat.max() - lat.min(), .01)
        scale = min(sx, sy)
        x[idf] = box["x0"] + .25 + (lon - lon.min()) * scale
        y[idf] = box["y0"] + .2 + (lat - lat.min()) * scale
    for i, zone in enumerate(OUTRE_MER):
        rows = frame.zone.eq(zone)
        x[rows] = -4.4 * COS
        y[rows] = DOM_Y[i] + .4
    return x, y


def carte(frame, choisie):
    chart = figure()
    for polygon in contour():
        ring = polygon[0]
        chart.add_scatter(x=[p[0] * COS for p in ring], y=[p[1] for p in ring], mode="lines",
                          fill="toself", fillcolor="#f5f4f7", line=dict(color=PALE, width=1),
                          hoverinfo="skip", showlegend=False)
    # Encadrés : Île-de-France (en haut à gauche) et outre-mer (en bas à gauche).
    chart.add_shape(type="rect", x0=-5.0 * COS, x1=-1.2 * COS, y0=49.6, y1=51.4,
                    line=dict(color=PALE), fillcolor=PAPER, layer="below")
    chart.add_annotation(x=-4.95 * COS, y=51.35, text="Île-de-France", showarrow=False,
                         xanchor="left", yanchor="top", font=dict(size=11, color=GRAY))
    chart.add_shape(type="line", x0=-1.2 * COS, y0=49.6, x1=2.35 * COS, y1=48.86,
                    line=dict(color=PALE, dash="dot"))
    for y0, nom in zip(DOM_Y, OUTRE_MER.values()):
        x0 = -5.5 * COS
        chart.add_shape(type="rect", x0=x0, x1=x0 + 2.4 * COS, y0=y0, y1=y0 + .9,
                        line=dict(color=PALE), fillcolor=PAPER, layer="below")
        chart.add_annotation(x=x0 + .06, y=y0 + .87, text=nom, showarrow=False, xanchor="left",
                             yanchor="top", font=dict(size=10, color=GRAY))
    x, y = positions(frame)
    tension = frame.indice.gt(0)
    alpha = (0.35 + 0.6 * (frame.indice.clip(0, 10) / 10)).where(tension, .9)
    colors = [f"rgba(103,56,149,{a:.2f})" if t else PALE for t, a in zip(tension, alpha)]
    chart.add_scatter(
        x=x, y=y, mode="markers", showlegend=False,
        marker=dict(size=frame.inscrits, sizemode="area", sizeref=2 * frame.inscrits.max() / 34 ** 2, sizemin=5,
                    color=colors, line=dict(color=[DARK if u == choisie else PAPER for u in frame.universite],
                                            width=[2.5 if u == choisie else 1 for u in frame.universite])),
        customdata=frame[["universite", "indice", "demande", "budget", "humains"]].to_numpy(),
        hovertemplate="<b>%{customdata[0]}</b><br>Indice de tension : %{customdata[1]:+.1f} pts"
                      "<br>Inscrits %{customdata[2]:+.1f} % · budget %{customdata[3]:+.1f} % · "
                      "enseignants %{customdata[4]:+.1f} %<extra></extra>",
    )
    labels = frame.loc[tension].nlargest(4, "indice").index.union(frame.index[frame.universite.eq(choisie)])
    for key in labels:
        chart.add_annotation(x=x[key], y=y[key], text=f"<b>{frame.ville[key]}</b>", showarrow=False,
                             xanchor="left", xshift=9, font=dict(size=11, color=DARK), bgcolor="rgba(255,255,255,.7)")
    chart.update_xaxes(visible=False, range=[-5.7 * COS, 9.9 * COS])
    chart.update_yaxes(visible=False, range=[41.2, 51.6], scaleanchor="x", scaleratio=1, showgrid=False)
    chart.update_layout(height=520, margin=dict(l=4, r=4, t=8, b=4), plot_bgcolor=PAPER, dragmode=False)
    st.plotly_chart(chart, key="tension_map", width="stretch", theme=None,
                    config={"displaylogo": False, "scrollZoom": False, "displayModeBar": False})


def fiche(frame, choisie):
    row = frame.loc[frame.universite.eq(choisie)].iloc[0]
    st.markdown(f"**{choisie}**")
    a, b, c, d = st.columns(4)
    a.metric("Inscrits", signed(row.demande))
    b.metric("Budget après inflation", signed(row.budget))
    c.metric("Enseignants", signed(row.humains))
    d.metric("Indice de tension", f"{'+' if row.indice > 0 else ''}{fr(row.indice)} pts")


def projection_panel(data):
    sies = projections()
    observed = totals(data).loc[list(RECENT)]
    e24, t24 = observed.loc[2024, "inscrits"], observed.loc[2024, "enseignants"]
    trend = (t24 / observed.loc[2020, "enseignants"]) ** (1 / 4) - 1
    best = observed.loc[2023, "inscrits"] / observed.loc[2023, "enseignants"]
    years = list(range(2020, 2031))
    future = range(2024, 2031)
    students = {year: e24 * sies.loc[year] / sies.loc[2024] for year in future}
    target = (students[2030] / best / t24) ** (1 / 6) - 1
    teachers = {
        "Situation actuelle": {year: t24 * (1 + trend) ** (year - 2024) for year in future},
        "Adaptation proportionnelle": {year: t24 * sies.loc[year] / sies.loc[2024] for year in future},
        "Investissement renforcé": {year: t24 * (1 + target) ** (year - 2024) for year in future},
    }
    frame = pd.DataFrame(index=years, dtype=float)
    frame["Observé"] = (observed.inscrits / observed.enseignants).reindex(years)
    for name, values in teachers.items():
        frame[name] = pd.Series({year: students[year] / values[year] for year in future}).reindex(years)
    extra = teachers["Adaptation proportionnelle"][2030] - teachers["Situation actuelle"][2030]
    st.subheader(f"Au rythme de recrutement actuel, {fr(frame.loc[2030, 'Situation actuelle'])} étudiants "
                 f"par enseignant en 2030")
    lines(frame, {name: name for name in frame.columns}, "Étudiants par enseignant", "tension_projection",
          domain=tuple(years), focus="Situation actuelle")
    st.markdown(f"Garder l’encadrement de 2024 demanderait **{fr(extra, 0)} enseignants de plus** "
                f"que la tendance d’ici 2030.")
    st.caption(f"Inscrits : projection du ministère pour les universités "
               f"({signed(croissance(sies.loc[2024], sies.loc[2030]))} entre 2024 et 2030). "
               f"Enseignants : rythme moyen 2020–2024 ({signed(100 * trend)} par an), même rythme que les inscrits, "
               f"ou retour en 2030 à l’encadrement de 2023, le meilleur observé.")
    cite(SIES_PROJECTIONS)


def tension_dashboard(data):
    left, right = st.columns([3, 2])
    periode = PERIODES[left.radio("Période", list(PERIODES), horizontal=True, key="tension_periode")]
    scenario = "normal"
    if periode == "projection":
        scenario = SCENARIOS[right.radio("Scénario 2030", list(SCENARIOS), index=1, horizontal=True,
                                         key="tension_scenario")]
    frame = indices(data, periode, scenario)
    under = int(frame.indice.gt(0).sum())
    when = {"annuelle": "à la dernière rentrée", "periode": "entre 2020 et 2024",
            "projection": "d’ici 2030 si les tendances se prolongent"}[periode]
    st.subheader(f"{under} universités sur {len(frame)} sont sous tension {when}")
    st.caption("Sous tension : les inscriptions progressent plus vite que la moyenne du budget (après inflation) "
               "et des enseignants. Plus le violet est foncé, plus l’écart est grand ; la taille du cercle suit les inscrits.")
    names = sorted(frame.universite)
    map_col, proj_col = st.columns(2, gap="medium")
    with map_col.container(border=True):
        default = "Aix-Marseille Université"
        choisie = st.selectbox("Université", names, index=names.index(default) if default in names else 0,
                               key="tension_univ")
        carte(frame, choisie)
        fiche(frame, choisie)
        sources = ("MESR · inscriptions SISE", "MESR · comptes financiers", "DGRH · enseignants", "Insee · IPC")
        st.caption("Sources · " + " · ".join(sources) + (" · SIES · projections" if periode == "projection" else ""))
    with proj_col.container(border=True):
        projection_panel(data)
    with st.expander("Comment l’indice est calculé, et ses limites"):
        st.markdown(
            "- **Indice de tension** = évolution des inscrits − moyenne (évolution du budget après inflation, "
            "évolution des enseignants recensés), en points. Au-dessus de 0, la demande progresse plus vite que les moyens.\n"
            "- **Projection 2024 → 2030** : les inscrits suivent la projection nationale du SIES pour les universités "
            "(la même pour toutes). Le budget et les enseignants prolongent un rythme observé dans chaque université : "
            "sa moyenne 2020–2024 (« ça reste normal »), le meilleur de ses deux rythmes observés, moyenne ou dernière "
            "rentrée (« ça va bien »), ou le moins bon (« ça va mal »). C’est un signal d’alerte, pas une prévision.\n"
            "- Évry Paris-Saclay passe de 6 438 à 10 242 inscrits entre 2023 et 2024, probablement à la suite d’un "
            "changement de périmètre : à vérifier avant de le commenter.\n"
            "- Les cercles sont placés sur la ville du siège de chaque université. L’évolution démographique locale "
            "n’est pas disponible par université."
        )
