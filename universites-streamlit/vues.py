import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from donnees import RECENT, YEARS, bac, decomposition, demographics, european, evolution, poursuite, sies, totals
from graphiques import (
    CONTRACTUELS, DARK, FINANCES, GRAY, INSEE, INSCRIPTIONS, PALE, PAPER,
    TITULAIRES, VIOLET, WARM_GRAY, axis_range, cite, figure, horizontal, lines, player, show,
)

ALL = "Panel de 40 universités"


def fr(value, digits=1):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def signed(value):
    return ("+" if value > 0 else "") + fr(value) + " %"


def scope(data, key):
    choice = st.selectbox("Université", [ALL, *sorted(data.universite.unique())], key=key)
    return data if choice == ALL else data[data.universite.eq(choice)]


def europe(_data, presenting):
    frame = european()
    years = tuple(frame.groupby("annee").pays.nunique().loc[lambda counts: counts.eq(8)].index)
    def draw(year):
        selected = frame[frame.annee.eq(year)].set_index("pays").depenses.sort_values()
        deviation = evolution(selected.mean(), selected.loc["France"])
        position = "sous" if deviation < 0 else "au-dessus de"
        st.subheader(f"En {year}, la France se situe {position} la moyenne des huit pays")
        horizontal(selected, "europe_bars",
                   unit="Dépenses publiques d’enseignement supérieur par étudiant, corrigées des écarts de prix entre pays",
                   highlights=("France",), mean=selected.mean(), decimals=0)
        st.caption("Enseignement supérieur CITE 5–8 · étudiants en équivalent temps plein.")
    player(years, "europe", draw)


def inscriptions(data, presenting):
    sample = scope(data, "d_scope")
    frame = totals(sample)
    a, b = st.columns(2)
    start = a.selectbox("Période", [2015, 2020], format_func=lambda y: f"{y}–2024", key="insc_from")
    unit = b.radio("Unité", ["Effectifs étudiants", "Indice base 100"], horizontal=True)
    view = frame.loc[start:, ["inscrits"]].copy()
    if unit == "Indice base 100":
        view = 100 * view / view.iloc[0]
    peak = frame.loc[start:].inscrits.idxmax()
    change = evolution(frame.loc[start, "inscrits"], frame.loc[2024, "inscrits"])
    heading = "augmentent" if change > 0 else "diminuent" if change < 0 else "restent stables"
    amount = f" de {fr(abs(change))} %" if change else ""
    variation_2022 = frame.loc[2022, "inscrits"] - frame.loc[2021, "inscrits"]
    st.subheader(f"Les inscriptions {heading}{amount} entre {start} et 2024")
    def draw(year):
        limit = axis_range(view)
        series = view.inscrits.loc[:year]
        chart = figure(go.Scatter(x=series.index, y=series, mode="lines+markers",
                       line=dict(color=VIOLET, width=3)), y=unit)
        chart.update_xaxes(range=[start-.2, 2024.2], dtick=1)
        chart.update_yaxes(range=limit)
        if year >= peak:
            chart.add_vline(x=peak, line_dash="dot", line_color=GRAY)
            chart.add_annotation(x=peak, y=series.loc[peak], text=f"Pic · {fr(frame.loc[peak, 'inscrits'], 0)}",
                                 ax=-40 if peak > start else 50, ay=-30, arrowcolor=VIOLET,
                                 font=dict(color=VIOLET, size=13), bgcolor=PAPER)
        if year >= 2022 and variation_2022 < 0:
            chart.add_annotation(x=2022, y=series.loc[2022], text=f"{fr(variation_2022, 0)} inscrits en un an",
                                 ax=65, ay=32, arrowcolor=VIOLET, font=dict(color=VIOLET, size=13), bgcolor=PAPER)
        show(chart, "inscrits_plot")
        st.caption(f"{year} · {fr(frame.loc[year, 'inscrits'], 0)} inscrits · {signed(evolution(frame.loc[start, 'inscrits'], frame.loc[year, 'inscrits']))} depuis {start}")
    player(tuple(range(start, 2025)), "inscriptions", draw, default=start if presenting else 2024)

    with st.expander("Que s’est-il passé entre les rentrées 2021 et 2022 ?"):
        columns = ["licence", "master", "doctorat"]
        counts = sample.loc[sample.annee.isin([2021, 2022]), ["annee", *columns, "nouveaux_bacheliers"]]
        breakdown = counts.groupby("annee").sum(min_count=sample.etablissement_id_paysage.nunique())
        differences = breakdown.loc[2022] - breakdown.loc[2021]
        if differences[columns].isna().any():
            st.info("Les effectifs par cursus ne sont pas tous renseignés aux deux rentrées.")
            return
        by_level = differences[columns].rename(index=str.capitalize)
        if variation_2022 < 0 and by_level.idxmin() == "Licence":
            licence_share = 100 * by_level["Licence"] / variation_2022
            if by_level.le(0).all():
                st.markdown(f"**Le cursus licence représente {fr(licence_share)} % de la baisse des inscriptions.**")
            else:
                st.markdown(f"**Le cursus licence enregistre le plus fort recul · {fr(by_level['Licence'], 0)} inscrits.**")
        else:
            st.markdown("**Variation des inscriptions par cursus**")
        horizontal(by_level.sort_values(ascending=False), "inscrits_repli",
                   unit="Variation du nombre d’inscrits de 2021 à 2022", highlights=("Licence",),
                   decimals=0, extent=axis_range(by_level, zero=True))
        new = differences.nouveaux_bacheliers
        if pd.notna(new) and new < 0:
            st.write(f"On compte aussi **{fr(abs(new), 0)} nouveaux bacheliers de moins** sur ce périmètre. "
                     "Ils sont déjà comptés dans les cursus.")
        st.caption("À l’échelle nationale, le SIES relève qu’il y a eu moins de nouveaux bacheliers en 2022 "
                   "et qu’ils se sont moins souvent inscrits à l’université. "
                   "Les barres montrent où les effectifs ont baissé dans le périmètre sélectionné.")


def contributions_demande(_data, _presenting):
    label = "Part des jeunes qui ont le bac"
    parts = sies().rename(index={"Taux d'accès au baccalauréat": label, "Durée d'études": "Durée des parcours et autres effets"})
    st.subheader("La hausse de la part de jeunes ayant le bac explique la plus grande part de la croissance")
    horizontal(parts.sort_values(), "sies_contrib", unit="Contribution annuelle · points de pourcentage",
               highlights=(label,))
    st.caption("Le SIES rapporte les bacheliers des six dernières années à l’ensemble des 18–24 ans. "
               "Le taux de réussite rapporte les admis aux candidats présents à l’examen.")
    st.write("Pour l’ensemble de l’enseignement supérieur français entre 2019 et 2023, le SIES relie la hausse "
             "à des générations plus nombreuses et à une part plus élevée de jeunes ayant le bac. "
             "La poursuite d’études après le bac y contribue aussi.")
    st.caption("La catégorie « durée des parcours et autres effets » correspond à la part de la variation que les trois autres facteurs n’expliquent pas.")


def mecanismes(_data, _presenting):
    mode = st.segmented_control("Mécanisme", ["Démographie", "Part d’une génération qui obtient le bac", "Poursuite d’études"],
                                default="Démographie", required=True)
    if mode == "Démographie":
        frame = demographics().to_frame("population")
        change = evolution(frame.iloc[0, 0], frame.iloc[-1, 0])
        st.subheader(f"La population des 18–24 ans augmente de {fr(change)} % entre 2015 et 2024")
        lines(frame, {"population": "Population des 18–24 ans"}, "Personnes", "population", domain=YEARS)
    elif mode == "Part d’une génération qui obtient le bac":
        rates = bac().loc[[2015, 2019, 2020, 2022, 2024]]
        total = rates["Tous baccalauréats"]
        st.subheader("La part d’une génération qui obtient le bac culmine en 2020")
        chart = figure(
            go.Bar(y=rates.index.astype(str), x=total, name="Avec le bac", orientation="h",
                   marker_color=[VIOLET if year == 2020 else GRAY for year in rates.index],
                   texttemplate="Avec le bac %{x:.1f} %", textposition="inside", textangle=0, textfont_color=PAPER),
            go.Bar(y=rates.index.astype(str), x=100-total, name="Sans le bac", orientation="h", marker_color=PALE,
                   texttemplate="Sans bac %{x:.1f} %", textposition="inside", textangle=0, textfont_color=DARK),
            x="Part estimée d’une génération (%)", barmode="stack", showlegend=False,
        )
        chart.update_xaxes(range=[0, 100])
        show(chart, "bac_generation")
        st.caption("« Sans bac » désigne la part estimée de la génération qui n’obtient pas le diplôme, "
                   "y compris les jeunes qui ne se présentent pas à l’examen.")
        st.write("En 2020, pendant la crise sanitaire, le taux de réussite au bac est exceptionnellement élevé. "
                 f"La part d’une génération qui obtient le diplôme atteint {fr(total.loc[2020])} %, "
                 f"puis retombe à {fr(total.loc[2022])} % en 2022.")
        cite(("SIES · effet de la session 2020 sur les inscriptions",
              "https://www.enseignementsup-recherche.gouv.fr/fr/baisse-des-effectifs-inscrits-dans-l-enseignement-superieur-en-2022-2023-91918"))
        with st.expander("Détail par voie"):
            st.dataframe(rates, width="stretch")
    else:
        rates = poursuite()
        st.subheader("La poursuite d’études progresse surtout après un bac professionnel")
        chart = figure(x="Inscription dans le supérieur (%)", barmode="group", bargroupgap=.06)
        for year, values in rates.groupby("annee"):
            recent = year == rates.annee.max()
            professional = values.voie.eq("Bac professionnel")
            chart.add_bar(x=values.taux, y=values.voie, name=str(year), orientation="h",
                          text=[f"{year} · {fr(value)} %" if pro else "" for value, pro in zip(values.taux, professional)],
                          textposition="inside", textangle=0, insidetextanchor="middle", textfont_color=PAPER,
                          marker=dict(color=[VIOLET if pro else WARM_GRAY for pro in professional],
                                      pattern=dict(shape="" if recent else "/", fgcolor=PAPER, solidity=.15)))
        chart.update_xaxes(range=[0, 100])
        chart.update_yaxes(categoryorder="array", categoryarray=["Bac professionnel", "Bac technologique", "Bac général"],
                           showgrid=False)
        show(chart, "poursuite")



def funding(data, _presenting):
    last = data[data.annee.eq(2024)]
    deficits = last.resultat.lt(0).sum()
    st.metric("Universités déficitaires en 2024", f"{deficits} sur {last.resultat.notna().sum()}")
    selected = totals(scope(data, "fund_scope"))
    baseline = 100 * selected.loc[2020, "propres"] / selected.loc[2020, "recettes"]

    def draw(year):
        row = selected.loc[year]
        own_share = 100 * row.propres / row.recettes
        other = row.recettes - row.propres
        other_share = 100 - own_share
        groups = ["Ressources propres", "Dotations et autres financements"]
        if other_share >= own_share:
            st.subheader(f"En {year}, les dotations et autres financements représentent {fr(other_share)} % des recettes")
        else:
            st.subheader(f"En {year}, les ressources propres représentent {fr(own_share)} % des recettes")
        chart = figure(go.Pie(
            labels=groups, values=[row.propres, other], hole=.66, sort=False, textinfo="none",
            marker=dict(colors=[VIOLET, PALE], line=dict(color=PAPER, width=2)),
            hovertemplate="%{label} · %{percent:.1%}<extra></extra>",
        ))
        chart.update_layout(height=275, margin=dict(t=12, b=12, l=12, r=12), showlegend=False)
        chart.add_annotation(x=.5, y=.55, xref="paper", yref="paper", showarrow=False,
                             text=f"<b>{fr(own_share).removesuffix(',0')} %</b>",
                             font=dict(size=32, color=VIOLET))
        chart.add_annotation(x=.5, y=.43, xref="paper", yref="paper", showarrow=False,
                             text="Ressources propres", font=dict(size=13, color=DARK))

        plot, context = st.columns([1, 1.15], vertical_alignment="center")
        with plot:
            show(chart, "funding_parts")
        with context:
            st.markdown(f"**{fr(own_share)} %** · Ressources propres")
            st.markdown(f"**{fr(other_share)} %** · Dotations et autres financements")
            if year > 2020:
                change = own_share - baseline
                sign = "+" if change > 0 else ""
                st.markdown(
                    f"**Ressources propres · {fr(baseline).removesuffix(',0')} % (2020) → "
                    f"{fr(own_share).removesuffix(',0')} % ({year})** "
                    f"· {sign}{fr(change)} points"
                )

        with st.expander("Détail des recettes par poste"):
            if pd.isna(row.droits) or pd.isna(row.formation):
                labels = groups
                values = [row.propres, other]
            else:
                labels = ["Droits d’inscription", "Formation continue", "Autres ressources propres", groups[1]]
                values = [row.droits, row.formation, row.propres-row.droits-row.formation, other]
            st.dataframe(pd.DataFrame({
                "Poste": labels,
                "Montant (M€)": [fr(value/1e6) for value in values],
                "Part des recettes": [f"{fr(100*value/row.recettes)} %" for value in values],
            }), hide_index=True)
            st.caption("Le poste « dotations et autres financements » inclut des recettes dont le financeur n’est pas détaillé.")

    player(RECENT, "funding", draw)


def finance_ipc(data, presenting):
    base = totals(data).loc[2020:]
    per_student = pd.DataFrame({"Euros courants": base.recettes/base.inscrits,
                                "Euros constants de 2020": base.recettes_reelles/base.inscrits})
    changes = per_student.pct_change().mul(100).iloc[1:]
    cumulative = per_student.iloc[-1].div(per_student.iloc[0]).sub(1).mul(100)

    def draw(stage):
        selected = changes.iloc[:, :stage]
        labels = {column: column for column in selected}
        note = None
        if stage == 2:
            st.subheader("Après inflation, les recettes par étudiant reculent en 2023 et 2024")
            for column in labels:
                basis = "Courants" if column == "Euros courants" else "Constants (2020)"
                labels[column] = f"{basis} · {signed(changes.loc[2024, column])}"
            note = (2023, changes.loc[2023, "Euros constants de 2020"], "Sous zéro en 2023")
        else:
            st.subheader("Comment évoluent les recettes par étudiant ?")
        st.markdown("**Cumul 2020–2024** · " + " · ".join(
            f"{label} **{signed(cumulative[column])}**" for column, label in
            zip(selected, ("Euros courants", "Après inflation"))
        ))
        lines(selected, labels, "Variation par rapport à l’année précédente (%)", "inflation_comparison",
              domain=tuple(changes.index), full=changes, focus="Euros constants de 2020",
              zero=True, point_note=note)
        if stage == 1:
            st.caption("Première lecture en euros courants. L’étape suivante montre la série après inflation.")
    if presenting:
        player((1, 2), "finance_ipc", draw, label="Séries affichées", default=1, show_slider=False)
    else:
        draw(2)


def finance_trends(data, _presenting):
    st.subheader("Des dépenses qui progressent plus vite que les recettes")
    frame = totals(data).loc[2020:, ["inscrits", "recettes", "charges"]]
    lines(frame.div(frame.iloc[0]).mul(100),
          {"inscrits": "Inscrits", "recettes": "Recettes", "charges": "Dépenses"},
          "Indice 2020 = 100", "finances_trends", domain=RECENT, focus="charges")


def finance_costs(data, _presenting):
    sample = data.loc[data.annee.isin(RECENT)]
    t = totals(sample)
    remaining = t.charges - t.personnel
    costs = pd.DataFrame({"Personnel": t.personnel})
    external_available = sample.charges_externes.notna().all()
    if external_available:
        costs["Charges externes"] = t.charges_externes
        remaining = remaining - t.charges_externes
    other_label = "Autres dépenses du quotidien"
    costs[other_label] = remaining
    delta = costs.loc[2024] - costs.loc[2020]
    shares = 100 * delta / delta.sum()
    st.subheader(f"Le personnel représente {fr(shares.loc['Personnel'])} % de la hausse des dépenses du quotidien")
    amounts = delta.sort_values().div(1e6)
    chart = figure(go.Bar(
        x=amounts, y=amounts.index, orientation="h",
        marker_color=[VIOLET if name == "Personnel" else PALE for name in amounts.index],
        text=[f"{fr(value)} M€ · {fr(shares.loc[name])} %" for name, value in amounts.items()],
        textposition="outside", textangle=0, cliponaxis=False,
        hovertemplate="%{y}<br>%{text}<extra></extra>",
    ), x="Dépenses supplémentaires entre 2020 et 2024 (en millions d’euros)")
    lower, upper = axis_range(amounts, zero=True)
    chart.update_layout(height=275, margin=dict(r=125))
    chart.update_xaxes(range=[0 if amounts.min() >= 0 else lower, upper])
    labels = {
        "Personnel": "Personnel<br>(salaires et cotisations)",
        other_label: f"{other_label}<br>(énergie, entretien, fournitures)",
    }
    chart.update_yaxes(showgrid=False, tickmode="array", tickvals=list(amounts.index),
                       ticktext=[labels.get(name, name) for name in amounts.index])
    show(chart, "charges_parts")
    st.caption("Chaque barre montre la différence entre le montant de 2024 et celui de 2020.")
    st.caption("Les dépenses de personnel comprennent notamment les salaires et les cotisations payées "
               "par l’université pour ses équipes, par exemple les enseignants, les bibliothécaires "
               "et les personnels administratifs et techniques.")
    if not external_available:
        st.caption("L’énergie, l’entretien et les fournitures sont des exemples. "
                   "Le fichier donne un total pour ces dépenses, sans les détailler poste par poste.")

    investment = "Investissement · acquisitions d’immobilisations"
    st.markdown(f"**{investment}** · "
                f"{fr(t.loc[2020, 'immobilisations'] / 1e6)} M€ en 2020 → "
                f"{fr(t.loc[2024, 'immobilisations'] / 1e6)} M€ en 2024.")
    st.caption("Le mobilier acheté pour durer, comme des tables ou des chaises, peut être compté dans les investissements. "
               "Le fichier ne donne pas de montant séparé pour le mobilier.")
    details = costs.assign(**{investment: t.immobilisations})
    with st.expander("Détail des montants et investissements"):
        start, end = details.loc[2020], details.loc[2024]
        summary = pd.DataFrame({"2020 (M€)": start.div(1e6), "2024 (M€)": end.div(1e6),
                                "Variation (M€)": end.sub(start).div(1e6)})
        if not external_available:
            summary.loc["Charges externes · données indisponibles"] = float("nan")
        st.dataframe(summary, width="stretch", column_config={
            name: st.column_config.NumberColumn(format="%.1f") for name in summary.columns
        })
        st.caption("Les acquisitions d’immobilisations relèvent de l’investissement. Les parts du graphique principal portent sur le fonctionnement.")
        choice = st.selectbox("Voir l’évolution d’un poste", list(details), index=len(details.columns)-1)
        lines(details[[choice]].div(1e6), {choice: choice}, "Montant (M€)", "charges_detail", domain=RECENT)


def staff_trajectory(data, presenting):
    frame = totals(data).loc[list(RECENT), ["inscrits", "enseignants"]]
    indexed = frame.div(frame.iloc[0]).mul(100)
    latest = frame.pct_change().iloc[-1].mul(100)
    labels = {"inscrits": "Inscrits", "enseignants": "Enseignants recensés"}

    def draw(year):
        if year == 2024:
            st.subheader("En 2024, les inscriptions augmentent plus vite que les effectifs enseignants")
        else:
            st.subheader("Les effectifs enseignants suivent-ils le retour des étudiants ?")
        lines(indexed.loc[:year], labels, "Indice 2020 = 100", "staff_trajectory",
              domain=RECENT, full=indexed, focus="inscrits")
        if year == 2024:
            st.markdown(f"**Entre les rentrées 2023 et 2024** · {signed(latest.inscrits)} d’inscrits "
                        f"· {signed(latest.enseignants)} d’enseignants recensés.")
        st.caption("40 universités · Les deux courbes partent de 100 en 2020 pour comparer leurs rythmes.")

    if presenting:
        player((2023, 2024), "staff_rebound", draw, default=2023, show_slider=False)
    else:
        draw(2024)


def staff_trends(data, _presenting):
    sample = totals(data)
    start, end = RECENT[0], RECENT[-1]
    if sample.loc[[start, end], ["contractuels", "titulaires"]].isna().any().any():
        st.info("Les deux statuts doivent être renseignés aux deux dates pour comparer leurs effectifs.")
        return
    change = sample.loc[end] - sample.loc[start]
    contractuels, titulaires = change[["contractuels", "titulaires"]]
    if contractuels > max(titulaires, 0):
        headline = f"L’effectif des contractuels augmente de {fr(contractuels, 0)} entre {start} et {end}"
    else:
        headline = f"Les effectifs par statut entre {start} et {end}"
    st.subheader(headline)
    counts = pd.Series({"Titulaires": titulaires, "Contractuels": contractuels})
    limits = axis_range(counts, zero=True)
    if counts.min() >= 0:
        limits[0] = 0
    horizontal(counts.sort_values(), "staff_changes", unit="Variation du nombre d’enseignants recensés",
               highlights=("Contractuels",), decimals=0, extent=limits, outside=True)
    share = 100 * sample.contractuels/sample.enseignants
    st.markdown(f"**Part des contractuels parmi les enseignants recensés** · "
                f"{fr(share.loc[start])} % en {start} → {fr(share.loc[end])} % en {end}")
    st.caption("Le graphique compare deux effectifs. L’écart cumule les arrivées et les départs sur la période.")

    labels = {"inscrits": "Inscriptions", "titulaires": "Titulaires", "contractuels": "Contractuels",
              "enseignants": "Enseignants recensés", "enseignants_chercheurs": "Enseignants-chercheurs titulaires",
              "autres_titulaires": "Autres titulaires"}
    with st.expander("Explorer les effectifs année par année"):
        unit = st.radio("Unité", ["Indice base 100", "Effectifs absolus"], horizontal=True)
        choices = st.multiselect("Séries affichées", list(labels), default=list(labels)[:4], format_func=labels.get)
        if choices:
            displayed = sample.loc[start:end, choices]
            if unit == "Indice base 100":
                displayed = displayed.div(displayed.iloc[0].where(displayed.iloc[0].ne(0))).mul(100)
            mapping = {key: labels[key] for key in labels if key in choices}
            if "enseignants_chercheurs" in mapping:
                mapping["enseignants_chercheurs"] = "Ens.-chercheurs titulaires"
            lines(displayed, mapping, unit, "staff_lines", domain=tuple(range(start, end+1)),
                  focus="contractuels" if "contractuels" in mapping else next(iter(mapping)))


def ratios(data, presenting):
    start, end = RECENT[0], RECENT[-1]
    a, b = st.columns(2)
    all_staff = a.selectbox("Statut", ["Tous les enseignants recensés", "Titulaires"], key="ratio_status") != "Titulaires"
    unit = b.selectbox("Ratio", ["Étudiants par enseignant", "Enseignants pour 100 inscrits"])
    inverse = unit.startswith("Enseignants")
    key = "enseignants" if all_staff else "titulaires"
    sample = data.loc[data.annee.isin([start, end]) & data[key].notna()].copy()
    complete = sample.groupby("etablissement_id_paysage").annee.nunique()
    sample = sample.loc[sample.etablissement_id_paysage.isin(complete[complete.eq(2)].index)]
    if sample.empty:
        st.info("Aucune université renseignée aux deux dates.")
        return
    total = totals(sample)
    before, after, parts = decomposition(total.loc[start], total.loc[end], all_staff, inverse)
    sample["ratio"] = 100*sample[key]/sample.inscrits if inverse else sample.inscrits/sample[key]
    pivot = sample.pivot(index="universite", columns="annee", values="ratio")
    delta = pivot[end] - pivot[start]
    direction = delta.gt(0) if inverse else delta.lt(0)
    trend = "recule" if after < before else "augmente" if after > before else "reste stable"
    st.subheader(f"Le ratio d’encadrement {trend} entre {start} et {end}")
    st.caption("On compte les enseignants en personnes. "
               + ("On divise les inscriptions par le nombre d’enseignants retenus."
                  if not inverse else "On divise les enseignants retenus par les inscriptions, puis on multiplie par 100."))
    cols = st.columns(3)
    cols[0].metric(f"Ratio global · {start}", fr(before))
    cols[1].metric(f"Ratio global · {end}", fr(after))
    cols[2].metric("Universités avec moins d’inscrits par enseignant", f"{direction.sum()} sur {len(pivot)}")
    labels = list(parts)
    bounds = axis_range(pd.Series(parts), zero=True)
    label_margin = max(abs(bounds[0]), abs(bounds[1])) * .17
    extent = [bounds[0]-label_margin, bounds[1]+label_margin]
    def draw(step):
        if step == 0:
            st.markdown("**Qu’est-ce qui a le plus pesé, les inscriptions ou les effectifs enseignants ?**")
        displayed = labels[:step]
        values = pd.Series({name: parts[name] if name in displayed else None for name in reversed(labels)}, dtype=float)
        horizontal(values, "ratio_components", unit=f"Contribution · {unit.lower()}",
                   highlights=(labels[0],), decimals=3, extent=extent, outside=True)
        if displayed == labels and after < before and not inverse:
            if all_staff and parts["Contractuels"] < 0 and parts["Inscriptions"] < 0:
                st.write("La hausse des contractuels et la baisse des inscriptions contribuent au recul du ratio.")
            if not all_staff and parts["Inscriptions"] < 0:
                st.write("Même avec les seuls titulaires, le ratio recule. La baisse des inscriptions y contribue.")
    st.markdown("**Contributions à la variation du ratio**")
    if presenting:
        player(tuple(range(len(parts)+1)), "ratio_steps", draw, label="Facteurs dévoilés", default=0, show_slider=False)
    else:
        draw(len(parts))
    with st.expander("Explorer la distribution des ratios d’encadrement"):
        medians = pivot.median()
        st.markdown(f"**La médiane passe de {fr(medians[start])} à {fr(medians[end])} {unit.lower()}.**")
        chart = figure(*[go.Box(y=pivot[year], name=f"{year} · n = {pivot[year].count()}",
                                marker=dict(color=color, size=5, opacity=.55),
                                boxpoints="all", jitter=.34, pointpos=0)
                         for year, color in zip([start,end], [WARM_GRAY,VIOLET])], y=unit, showlegend=False)
        show(chart, "distribution")
        st.dataframe(pivot.assign(variation=delta).rename(columns=str), width="stretch")
        st.caption("Le ratio compte les enseignants en personnes physiques. La décomposition décrit la variation arithmétique du ratio.")


def staff_variations(data, _presenting):
    start, end = RECENT[-2:]
    sample = data.loc[data.annee.isin([start, end])]
    fields = ["inscrits", "enseignants"]
    paired = sample.pivot(index="universite", columns="annee", values=fields).dropna()
    before = paired.xs(start, axis=1, level="annee")
    after = paired.xs(end, axis=1, level="annee")
    base = before.loc[before.gt(0).all(axis=1)]
    if base.empty:
        st.info("Aucune université renseignée aux deux dates.")
        return
    delta = after.loc[base.index] - base
    change = delta.div(base).mul(100)
    faster = (change.inscrits.gt(0) & change.inscrits.gt(change.enseignants)).sum()
    st.subheader(f"Les inscriptions augmentent plus vite que les effectifs enseignants dans {faster} universités sur {len(change)}")
    names = list(change.index)
    example = "Aix-Marseille Université"
    selected = st.selectbox("Comparer dans une université", names,
                            index=names.index(example) if example in names else 0)
    rates = change.loc[selected].rename(index={"inscrits": "Inscrits", "enseignants": "Enseignants recensés"})
    horizontal(rates.sort_values(), "staff_variations", unit=f"Évolution entre {start} et {end} (%)",
               highlights=("Inscrits",), extent=axis_range(rates, zero=True), outside=True)
    a, b = st.columns(2)
    for column, field, label in [(a, "inscrits", "Variation des inscriptions"),
                                 (b, "enseignants", "Variation du nombre d’enseignants")]:
        value = delta.loc[selected, field]
        column.metric(label, f"{'+' if value > 0 else ''}{fr(value, 0)}")

    with st.expander("Comparer aussi le budget et le nombre d’étudiants par enseignant"):
        scatter(data)


def scatter(data):
    staff = "enseignants" if st.selectbox("Statut", ["Tous les enseignants recensés", "Titulaires"],
                                         key="scatter_status") != "Titulaires" else "titulaires"
    points = data.loc[data.annee.isin(RECENT)].dropna(subset=[staff]).copy()
    points["budget"] = points.recettes_reelles/points.inscrits
    points["ratio"] = points.inscrits/points[staff]
    selected = st.selectbox("Mettre une université en évidence", [ALL, *sorted(points.universite.unique())])
    def draw(year):
        annual = points.loc[points.annee.eq(year)]
        x_mid, y_mid = annual.budget.median(), annual.ratio.median()
        low = annual[annual.budget.lt(x_mid)]
        high_ratio = low.ratio.gt(y_mid).sum()
        st.subheader(f"{high_ratio} universités sur {len(low)} moins dotées par étudiant ont aussi davantage d’inscrits par enseignant")
        colors = [VIOLET if name == selected else WARM_GRAY for name in annual.universite]
        symbols = ["diamond" if name == selected else "circle" for name in annual.universite]
        chart = figure(go.Scatter(x=annual.budget, y=annual.ratio, mode="markers", text=annual.universite,
                    customdata=annual.inscrits, marker=dict(color=colors, symbol=symbols, size=annual.inscrits, opacity=.82,
                    sizeref=2*points.inscrits.max()/42**2, sizemode="area", sizemin=4),
                    hovertemplate="%{text}<br>%{x:,.0f} € par inscrit<br>%{y:.1f} étudiants par enseignant<extra></extra>"),
                    x="Recettes par étudiant · € de 2020", y="Étudiants par enseignant")
        chart.update_xaxes(range=axis_range(points.budget))
        chart.update_yaxes(range=axis_range(points.ratio))
        chart.add_vline(x=x_mid, line_dash="dot", line_color=GRAY)
        chart.add_hline(y=y_mid, line_dash="dot", line_color=GRAY)
        if selected != ALL:
            selected_row = annual.loc[annual.universite.eq(selected)]
            if not selected_row.empty:
                row = selected_row.iloc[0]
                chart.add_annotation(x=row.budget, y=row.ratio, text=selected, ax=-45, ay=-30,
                                     arrowcolor=VIOLET, bgcolor=PAPER, font=dict(color=VIOLET, size=12))
        show(chart, "quadrants")
        st.caption("Les groupes sont définis par les médianes de l’année, en pointillés. La taille des bulles représente les inscriptions. Le losange désigne l’université sélectionnée.")
        st.caption("Une association entre les deux mesures ne démontre pas un effet des recettes. Les inscriptions entrent dans le calcul des deux indicateurs.")
    player(RECENT, "quadrant_year", draw)
    with st.expander("Comparer les trajectoires universitaires"):
        names = sorted(points.universite.unique())
        schools = st.multiselect("Universités", names, default=names[:3])
        table = points.loc[points.universite.isin(schools) & points.annee.isin([2020,2024])]
        st.dataframe(table[["universite","annee","inscrits","budget","ratio"]], hide_index=True, width="stretch")


def bilan(data, _presenting):
    sums = totals(data)
    growth = evolution(sums.loc[2020, "recettes_reelles"]/sums.loc[2020, "inscrits"],
                       sums.loc[2024, "recettes_reelles"]/sums.loc[2024, "inscrits"])
    latest = sums[["inscrits", "enseignants"]].pct_change().loc[2024].mul(100)
    st.subheader("En 2024, le retour des étudiants dépasse la hausse des effectifs enseignants")
    a, b, c = st.columns(3)
    a.metric("Recettes par étudiant après inflation · 2020–2024", signed(growth))
    b.metric("Inscriptions · 2023–2024", signed(latest.inscrits))
    c.metric("Enseignants recensés · 2023–2024", signed(latest.enseignants))
    st.caption("Pour savoir ce que cela change dans les amphis et les TD, il faudrait les heures de cours et la taille des groupes par formation.")
    cite(INSCRIPTIONS, FINANCES, INSEE, TITULAIRES, CONTRACTUELS)
    if st.toggle("Explorer le ratio étudiants par enseignant"):
        ratios(data, presenting=False)


def staff_per_thousand(data, _presenting):
    """Titulaires et contractuels pour 1 000 étudiants : barres zoomées sur les trois dernières rentrées."""
    from math import ceil, floor
    from plotly.subplots import make_subplots

    frame = totals(data).loc[list(RECENT)]
    first, last = frame.index[0], frame.index[-1]
    shown = list(frame.index[-3:])
    per = {
        "titulaires": 1000 * frame.titulaires / frame.inscrits,
        "contractuels": 1000 * frame.contractuels / frame.inscrits,
    }
    growth = 100 * (frame.contractuels.loc[last] / frame.contractuels.loc[first] - 1)
    st.subheader(f"Entre {first} et {last}, les contractuels augmentent de {fr(growth)} %, "
                 f"les titulaires stagnent")
    st.caption(f"Enseignants pour 1 000 étudiants, rentrées {shown[0]} à {last} · panel de 40 universités")

    panels = (("titulaires", "Titulaires", DARK), ("contractuels", "Contractuels", VIOLET))
    chart = make_subplots(rows=1, cols=2, horizontal_spacing=.14,
                          subplot_titles=[f"<b>{label}</b> pour 1 000 étudiants" for _, label, _ in panels])
    chart.update_annotations(font=dict(color=DARK, size=13), yshift=26)
    years = [str(year) for year in shown]
    for col, (key, label, color) in enumerate(panels, start=1):
        values = per[key].loc[shown]
        low, high = floor(values.min() - .5), ceil(values.max() + .3)
        chart.add_bar(x=years, y=(values - low).tolist(), base=low, row=1, col=col, showlegend=False,
                      marker_color=[PALE] * (len(years) - 1) + [color], width=.6,
                      text=[f"<b>{fr(v)}</b>" if i == len(years) - 1 else fr(v) for i, v in enumerate(values)],
                      textposition="outside", textfont=dict(color=DARK, size=14), cliponaxis=False,
                      customdata=values.tolist(),
                      hovertemplate=f"%{{x}} · {label.lower()} : %{{customdata:.1f}} pour 1 000 étudiants<extra></extra>")
        change = values.iloc[-1] - values.iloc[0]
        axis = "" if col == 1 else str(col)
        chart.add_annotation(x=1, y=high, xref=f"x{axis}", yref=f"y{axis}", showarrow=False, yshift=14,
                             text=f"<b>{'+' if change >= 0 else '−'}{fr(abs(change))} depuis {shown[0]}</b>",
                             font=dict(color=color, size=13))
        chart.add_annotation(x=0, y=0, xref=f"x{axis} domain", yref=f"y{axis} domain", showarrow=False,
                             text="≈", xshift=-6, yshift=14, font=dict(color=GRAY, size=16))
        chart.update_yaxes(range=[low, high], dtick=.5, tickformat=".1f", row=1, col=col)
        chart.update_xaxes(type="category", row=1, col=col)
    chart.update_layout(height=380, margin=dict(t=70, l=45, r=10, b=40), bargap=.35,
                        paper_bgcolor=PAPER, plot_bgcolor=PAPER, separators=", ",
                        font=dict(color=DARK))
    chart.update_yaxes(gridcolor="#e6e5e9", tickfont=dict(color=GRAY), zeroline=False)
    chart.update_xaxes(tickfont=dict(color=DARK, size=13), linecolor=PALE)
    show(chart, "staff_per_1000")

    tit = frame.titulaires.loc[last] - frame.titulaires.loc[first]
    con = frame.contractuels.loc[last] - frame.contractuels.loc[first]
    share = {y: 100 * frame.contractuels.loc[y] / (frame.titulaires.loc[y] + frame.contractuels.loc[y]) for y in (first, last)}
    figures = [
        (f"{'+' if tit >= 0 else '−'}{fr(abs(tit), 0)}", f"titulaires en quatre ans<br>({fr(frame.titulaires.loc[first], 0)} → {fr(frame.titulaires.loc[last], 0)})", DARK),
        (f"{'+' if con >= 0 else '−'}{fr(abs(con), 0)}", f"contractuels en quatre ans<br>({fr(frame.contractuels.loc[first], 0)} → {fr(frame.contractuels.loc[last], 0)})", VIOLET),
        (f"{fr(share[last])} %", f"des enseignants sont contractuels en {last} ({fr(share[first])} % en {first})", VIOLET),
    ]
    st.html('<div style="display:flex;gap:18px;flex-wrap:wrap;margin:2px 0 6px">' + "".join(
        f'<div style="flex:1 1 140px"><div style="font-size:1.9rem;font-weight:700;line-height:1.1;color:{color}">{big}</div>'
        f'<div style="font-size:.85rem;color:{DARK};line-height:1.35;margin-top:4px">{small}</div></div>'
        for big, small, color in figures) + "</div>")
    total = per["titulaires"] + per["contractuels"]
    st.caption(f"Depuis {shown[0]}, les titulaires pour 1 000 étudiants reculent ({fr(per['titulaires'].loc[shown[0]])} → "
               f"{fr(per['titulaires'].loc[last])}) et les contractuels compensent en partie. Au total, "
               f"{fr(total.loc[shown[-2]])} → {fr(total.loc[last])} enseignants pour 1 000 étudiants en {last}. "
               "Les axes ne partent pas de 0 (≈) pour rendre les écarts visibles. "
               "Enseignants recensés en personnes physiques.")
