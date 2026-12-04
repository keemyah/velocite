"""Prédit le risque « station vide dans l'heure » pour un fichier CSV de relevés.

Usage : python src/predict.py data/raw/releves.csv
"""
import pickle
import sys

import pandas as pd

METEO = {"soleil": 0, "nuageux": 1, "pluie": 2}
JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4,
         "samedi": 5, "dimanche": 6}
EVENEMENT = {"aucun": 0, "concert": 1, "spectacle": 2}


def preparer(df, colonnes_modele):
    """Encode un DataFrame de relevés comme à l'entraînement."""
    X = df.drop(columns=["date_heure", "evenement_nom", "vide_dans_1h"], errors="ignore").copy()
    X["meteo"] = [METEO[m] for m in X["meteo"]]
    X["jour_semaine"] = [JOURS[j] for j in X["jour_semaine"]]
    X["evenement_arena"] = [EVENEMENT[e] for e in X["evenement_arena"]]
    return X[list(colonnes_modele)]


def charger_modele(chemin="models/model.pkl"):
    return pickle.load(open(chemin, "rb"))


if __name__ == "__main__":
    model = charger_modele()
    df = pd.read_csv(sys.argv[1])
    X = preparer(df, model.feature_names_in_)
    df["risque"] = model.predict_proba(X)[:, 1].round(3)
    print(df[["date_heure", "evenement_nom", "velos_dispo", "risque"]]
          .sort_values("risque", ascending=False).head(10).to_string(index=False))
