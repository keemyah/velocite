"""Encodage des relevés et prédiction du risque « station vide dans l'heure ».

Usage : python src/predict.py data/raw/releves.csv

L'encodage est défini UNE seule fois ici : prepare.py (entraînement), ce script et
l'API (app/main.py) l'utilisent tous, ils ne peuvent donc pas diverger.
"""
import pickle
import sys

import pandas as pd

METEO = {"soleil": 0, "nuageux": 1, "pluie": 2}
JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4,
         "samedi": 5, "dimanche": 6}
EVENEMENT = {"aucun": 0, "concert": 1, "spectacle": 2}
ENCODAGES = {"meteo": METEO, "jour_semaine": JOURS, "evenement_arena": EVENEMENT}


def encoder(df):
    """Remplace les modalités texte par des entiers. Modalité inconnue -> ValueError."""
    df = df.copy()
    for colonne, table in ENCODAGES.items():
        inconnues = set(df[colonne]) - set(table)
        if inconnues:
            raise ValueError(f"{colonne} : modalité(s) inconnue(s) {sorted(inconnues)}")
        df[colonne] = df[colonne].map(table)
    return df


def preparer(df, colonnes_modele):
    """Encode un DataFrame de relevés comme à l'entraînement, colonnes dans l'ordre du modèle."""
    X = df.drop(columns=["date_heure", "evenement_nom", "vide_dans_1h"], errors="ignore")
    return encoder(X)[list(colonnes_modele)]


def charger_modele(chemin="models/model.pkl"):
    with open(chemin, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    model = charger_modele()
    df = pd.read_csv(sys.argv[1])
    X = preparer(df, model.feature_names_in_)
    df["risque"] = model.predict_proba(X)[:, 1].round(3)
    print(df[["date_heure", "evenement_nom", "velos_dispo", "risque"]]
          .sort_values("risque", ascending=False).head(10).to_string(index=False))
