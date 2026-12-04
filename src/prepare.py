"""Prépare les données : encodage, découpage entraînement / test."""
import os

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

params = yaml.safe_load(open("params.yaml"))["prepare"]

df = pd.read_csv("data/raw/releves.csv")
df = df.drop(columns=["date_heure", "evenement_nom"])

# Encodage « fait main » de la météo, du jour et de l'événement
METEO = {"soleil": 0, "nuageux": 1, "pluie": 2}
JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4,
         "samedi": 5, "dimanche": 6}
df["meteo"] = [METEO[m] for m in df["meteo"]]
df["jour_semaine"] = [JOURS[j] for j in df["jour_semaine"]]
EVENEMENT = {"aucun": 0, "concert": 1, "spectacle": 2}
df["evenement_arena"] = [EVENEMENT[e] for e in df["evenement_arena"]]

train, test = train_test_split(df, test_size=params["test_size"], stratify=df["vide_dans_1h"])

os.makedirs("data/processed", exist_ok=True)
train.to_csv("data/processed/train.csv", index=False)
test.to_csv("data/processed/test.csv", index=False)
print("train :", train.shape, "test :", test.shape)
