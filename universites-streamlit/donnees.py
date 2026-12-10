from math import log
from pathlib import Path

import pandas as pd
import streamlit as st

from perimetre import PANEL

DATA = Path(__file__).with_name("data")
YEARS = tuple(range(2015, 2025))
RECENT = YEARS[5:]
ID = "etablissement_id_paysage"
KEYS = [ID, "annee"]
INSCRIPTION_FIELDS = {
    "effectif_sans_cpge": "inscrits",
    "nouv_bachelier_sans_cpge": "nouveaux_bacheliers",
    "cursus_lmdl": "licence",
    "cursus_lmdm": "master",
    "cursus_lmdd": "doctorat",
}
FINANCES = {
    "produits_de_fonctionnement_encaissables": "recettes",
    "charges_de_fonctionnement_decaissables": "charges",
    "charges_de_personnel": "personnel",
    "charges_externes": "charges_externes",
    "acquisitions_d_immobilisations": "immobilisations",
    "resultat_net_comptable": "resultat",
    "ressources_propres_encaissables": "propres",
    "droits_d_inscription": "droits",
    "formation_continue_diplomes_propres_et_vae": "formation",
}
PAYS = {"FR": "France", "DE": "Allemagne", "ES": "Espagne", "IT": "Italie",
        "NL": "Pays-Bas", "SE": "Suède", "DK": "Danemark", "FI": "Finlande"}


def csv(name, columns=None, sep=";"):
    path = DATA / name
    if not path.exists():  # données volumineuses compressées pour GitHub
        path = DATA / f"{name}.gz"
    return pd.read_csv(path, sep=sep, encoding="utf-8-sig", usecols=columns, low_memory=False)


def panel_rows(frame, date):
    frame = frame.loc[frame[ID].isin(PANEL)].copy()
    frame["annee"] = frame[date].astype(str).str[:4].astype(int)
    return frame.loc[frame.annee.isin(YEARS)]


def collect_staff(kind, category, alias):
    staff = pd.concat(
        [csv(f"enseignants/{kind}_{year}.csv", [ID, "rentree", "effectif", category]) for year in RECENT],
        ignore_index=True,
    )
    staff = panel_rows(staff, "rentree")
    if alias == "contractuels":
        staff = staff.loc[staff[category].ne("DOCT SANS ENS")]
    grouped = staff.groupby(KEYS)
    total = grouped["effectif"].sum(min_count=1).rename(alias).to_frame()
    if alias == "titulaires":
        secondary = staff[category].eq("AM2D")
        split = staff.assign(corps=secondary.map({True: "autres_titulaires", False: "enseignants_chercheurs"}))
        total = total.join(split.groupby([*KEYS, "corps"]).effectif.sum(min_count=1).unstack(fill_value=0))
    return total.reset_index()


def panel():
    return _load_panel(tuple(INSCRIPTION_FIELDS.items()), tuple(FINANCES.items()))


@st.cache_data(show_spinner=False)
def _load_panel(inscription_fields, finance_fields):
    inscription_columns = dict(inscription_fields)
    finance_columns = dict(finance_fields)
    enrolled = panel_rows(csv(
        "fr-esr-statistiques-sur-les-effectifs-d-etudiants-inscrits-par-etablissement-hcp.csv",
        [ID, "annee_universitaire", "etablissement_lib", *inscription_columns],
    ), "annee_universitaire")
    names = enrolled.loc[enrolled.annee.eq(2024)].set_index(ID)["etablissement_lib"]
    enrolled = enrolled.rename(columns=inscription_columns)
    enrolled["universite"] = enrolled[ID].map(names)
    financial = panel_rows(csv("fr-esr-operateurs-indicateurs-financiers.csv", [ID, "exercice", *finance_columns]),
                           "exercice").rename(columns=finance_columns)
    staff = collect_staff("titulaires", "code_categorie_assimil", "titulaires")
    temporary = collect_staff("nonpermanents", "code_categorie_pers", "contractuels")
    data = enrolled[[*KEYS, "universite", *inscription_columns.values()]].merge(
        financial[[*KEYS, *finance_columns.values()]], on=KEYS, validate="one_to_one",
    ).merge(staff, on=KEYS, how="left", validate="one_to_one").merge(
        temporary, on=KEYS, how="left", validate="one_to_one",
    )
    data["enseignants"] = data.titulaires + data.contractuels
    prices = ipc()
    data["recettes_reelles"] = data.recettes * prices.loc[2020] / data.annee.map(prices)
    return data.sort_values(["annee", "universite"])


@st.cache_data(show_spinner=False)
def european():
    raw = csv("educ_uoe_fine09.csv", sep=",")
    selected = raw.loc[
        raw.unit.eq("PPS") & raw.isced11.eq("ED5-8") & raw.geo.isin(PAYS)
        & raw.TIME_PERIOD.isin(YEARS),
        ["TIME_PERIOD", "geo", "OBS_VALUE"],
    ].rename(columns={"TIME_PERIOD": "annee", "OBS_VALUE": "depenses"})
    return selected.assign(pays=selected.geo.map(PAYS))


def totals(data):
    return data.groupby("annee").sum(numeric_only=True, min_count=1)


def evolution(before, after):
    return 100 * (after / before - 1) if before else float("nan")


def average_log(a, b):
    return a if a == b else (b-a) / log(b/a)


def decomposition(start, end, all_staff=True, inverse=False):
    key = "enseignants" if all_staff else "titulaires"
    n0, n1, t0, t1 = start.inscrits, end.inscrits, start[key], end[key]
    first, last = (100*t0/n0, 100*t1/n1) if inverse else (n0/t0, n1/t1)
    weight = average_log(first, last) * (-1 if inverse else 1)
    teacher_weight = weight / average_log(t0, t1)
    parts = {
        "Inscriptions": weight * log(n1/n0),
        "Titulaires": -teacher_weight * (end.titulaires-start.titulaires),
    }
    if all_staff:
        parts["Contractuels"] = -teacher_weight * (end.contractuels-start.contractuels)
    return first, last, dict(sorted(parts.items(), key=lambda item: abs(item[1]), reverse=True))


@st.cache_data(show_spinner=False)
def ipc():
    monthly = csv("insee_001759970.csv", ["TIME_PERIOD", "OBS_VALUE"])
    year = monthly.TIME_PERIOD.str[:4].astype(int)
    return monthly.groupby(year).OBS_VALUE.mean().round(2)


@st.cache_data(show_spinner=False)
def demographics():
    raw = csv("demo_pjan.csv", sep=",")
    selected = raw.loc[
        raw.age.isin([f"Y{age}" for age in range(18, 25)]) & raw.sex.eq("T")
        & raw.unit.eq("NR") & raw.TIME_PERIOD.isin(YEARS)
    ]
    return selected.groupby("TIME_PERIOD").OBS_VALUE.sum(min_count=7)


@st.cache_data(show_spinner=False)
def bac():
    raw = csv("fr-en-proportion-de-bacheliers-dans-une-generation.csv")
    mask = raw.perimetre_geo.eq("France hors Mayotte") & raw.annee.isin(YEARS)
    return raw[mask].pivot(index="annee", columns="serie", values="pourcentage_de_bacheliers_dans_une_generation")


@st.cache_data(show_spinner=False)
def sies():
    raw = pd.read_csv(DATA / "sies_2507_graphique_encadre.csv", sep=";", encoding="utf-8-sig", header=None)
    header = raw.index[raw[3].eq("2019-2023")][0]
    values = raw.iloc[header+1:header+5, [1, 3]]
    return pd.Series(values[3].astype(float).to_numpy(), index=values[1])


@st.cache_data(show_spinner=False)
def poursuite():
    raw = csv("fr-esr-taux-poursuite-enseignement-superieur-par-academie.csv")
    mask = raw.rentree_session.isin([2015, 2024]) & raw.voie_du_baccalaureat.isin(
        ["Bac général", "Bac technologique", "Bac professionnel"]
    )
    destinations = [col for col in raw if col.endswith(("_stable", "_flux_a", "_flux_ar"))]
    grouped = raw.loc[mask].groupby(["rentree_session", "voie_du_baccalaureat"])
    counts = grouped[["bacheliers", *destinations]].sum(min_count=1)
    rates = 100 * counts[destinations].sum(axis=1, min_count=1) / counts.bacheliers
    return rates.rename("taux").reset_index().rename(columns={"rentree_session": "annee", "voie_du_baccalaureat": "voie"})
