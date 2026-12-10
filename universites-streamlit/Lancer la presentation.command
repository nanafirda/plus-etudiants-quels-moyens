#!/bin/bash
# Double-cliquez sur ce fichier (Mac) pour lancer le tableau de bord dans votre navigateur.
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Première ouverture : installation (2 à 3 minutes)…"
  python3 -m venv .venv && .venv/bin/python -m pip install -q -r requirements.txt || { echo "Installation impossible. Vérifiez que Python 3 est installé."; read -r; exit 1; }
fi
echo ""
echo "Le tableau de bord s'ouvre dans votre navigateur (http://localhost:8510)."
echo "Pour l'iPad : connectez-le au même Wi-Fi et ouvrez l'adresse « Network URL » affichée ci-dessous."
echo "Pour arrêter : fermez cette fenêtre."
echo ""
.venv/bin/python -m streamlit run app.py --server.port 8510
