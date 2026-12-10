# Plus d’étudiants, quels moyens ?

Application de présentation Streamlit écrite en Python. Les graphiques sont construits avec Plotly pour Python et affichés avec `st.plotly_chart`. L’amphithéâtre de l’introduction est une animation canvas (`intro_scene.py`) alimentée par les inscriptions du panel : 1 personnage = 5 000 inscrits. Les sélecteurs et les animations utilisent les widgets et fragments Streamlit.

## Lancer

Décompresser l’archive, ouvrir un terminal dans le dossier `universites-streamlit`, puis exécuter :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Sous Windows, remplacer `.venv/bin/python` par `.venv\Scripts\python.exe`. Python 3.11 ou plus récent est conseillé. Une fois les dépendances installées, l’application fonctionne sans connexion.

## Parcourir le dashboard

L’entrée `app.py` ouvre la version compacte, organisée en quatre onglets **Demande**, **Finances**, **Moyens d’enseignement** et **Universités sous tension**. « Moyens d’enseignement » présente l’état des bâtiments des opérateurs de l’enseignement supérieur en France en 2024. « Universités sous tension » conclut : une carte des 40 universités selon un indice de tension (dernière rentrée, 2020–2024 ou projection 2030 en trois scénarios) et une projection de l’encadrement jusqu’en 2030. Le menu latéral permet de revoir l’introduction et de télécharger la fiche des sources.

## Données

La [fiche des sources](sources-donnees.pdf) relie chaque CSV à sa publication et à son export d’origine.

- `data/` contient les fichiers d’entrée. Les exports enseignants sont conservés par année de publication des effectifs. L’IPC et la feuille « Graph. Encadré » du SIES ont été enregistrés en CSV depuis leurs formats de publication, en conservant les observations et les valeurs.
- `perimetre.py` donne les identifiants Paysage des 40 universités du projet.
- `data/patrimoine-immobilier-enseignement-superieur-2024.csv` est l’export 2024 du [jeu de données sur le patrimoine immobilier des opérateurs de l’enseignement supérieur](https://data.enseignementsup-recherche.gouv.fr/explore/dataset/fr-esr-patrimoine-immobilier-des-operateurs-de-l-enseignement-superieur/). Le dashboard compact retient les bâtiments situés en France disposant d’une surface utile brute positive. Il regroupe les états déclarés et calcule les parts sur l’ensemble de la surface retenue, y compris lorsque l’état est non renseigné.
- `data/universites_coordonnees.csv` donne la ville du siège et ses coordonnées pour chaque université du panel. `data/france_metropolitaine.json` est le contour simplifié de la France métropolitaine (Natural Earth 1:50m, via world-atlas). `data/sies_projections_universites.csv` reprend le tableau 2 de la [note d’information SIES n° 2026-04](https://www.enseignementsup-recherche.gouv.fr/fr/projections-des-effectifs-d-etudiants-de-l-enseignement-superieur-jusqu-en-2034-101497) (effectifs universitaires, IUT compris, 2024 observé et 2025–2034 projeté).
- `tension.py` calcule l’indice de tension (évolution des inscrits moins la moyenne des évolutions du budget en euros constants et des enseignants), les scénarios 2030 et dessine la carte.
- `donnees.py` effectue les filtres par année et établissement, l’agrégation des catégories enseignantes et les jointures. Il calcule la moyenne annuelle de l’IPC mensuel, les recettes en euros constants, les taux et la décomposition du ratio. Les CSV restent inchangés quand l’application tourne.

## Présenter

- **Sur l'ordinateur :** double-cliquez sur `Lancer la presentation.command` (Mac) ou `Lancer la presentation.bat` (Windows). La première fois, l'installation prend 2 à 3 minutes, puis le tableau de bord s'ouvre seul sur http://localhost:8510. Les fois suivantes, il s'ouvre en quelques secondes.
- **Sur l'iPad :** avec l'ordinateur lancé et l'iPad sur le même Wi-Fi, ouvrez l'adresse « Network URL » affichée dans la fenêtre du lanceur (du type http://192.168.x.x:8510).
- **En ligne :** déployez le dossier sur Streamlit Community Cloud (fichier principal `app.py`) pour obtenir un lien `…streamlit.app` qui marche partout.
- L'introduction (l'amphithéâtre qui se remplit) s'affiche à l'ouverture ; « Passer l'intro » mène aux chapitres, et le menu latéral permet de la revoir.
