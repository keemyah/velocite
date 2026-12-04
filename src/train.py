"""Entraîne le modèle « station vide dans l'heure »."""
import os
import pickle

import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier

params = yaml.safe_load(open("params.yaml"))["train"]

train = pd.read_csv("data/processed/train.csv")
X = train.drop(columns=["vide_dans_1h"])
y = train["vide_dans_1h"]

model = RandomForestClassifier(n_estimators=params["n_estimators"], max_depth=params["max_depth"],
                               class_weight="balanced", n_jobs=-1)
model.fit(X, y)

os.makedirs("models", exist_ok=True)
pickle.dump(model, open("models/model.pkl", "wb"))
print("Modèle enregistré dans models/model.pkl")
