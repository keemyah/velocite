"""Prépare les données : encodage, découpage entraînement / test -> data/processed/."""
import os

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

from predict import encoder   # même encodage que l'API (src/ est le dossier du script)

with open("params.yaml", encoding="utf-8") as f:
    params = yaml.safe_load(f)["prepare"]

df = pd.read_csv("data/raw/releves.csv")
df = encoder(df.drop(columns=["date_heure", "evenement_nom"]))

train, test = train_test_split(df, test_size=params["test_size"],
                               random_state=params["seed"],   # graine : même découpage à chaque fois
                               stratify=df["vide_dans_1h"])

os.makedirs("data/processed", exist_ok=True)
train.to_csv("data/processed/train.csv", index=False)
test.to_csv("data/processed/test.csv", index=False)
print("train :", train.shape, "test :", test.shape)
