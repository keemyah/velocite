"""API de prédiction VéloCité (version de départ)."""
import sys

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel

sys.path.append("src")
from predict import charger_modele, preparer  # noqa: E402

app = FastAPI(title="VéloCité - station Accor Arena vide dans l'heure")
model = charger_modele("models/model.pkl")


class Releve(BaseModel):
    heure: int
    jour_semaine: str
    vacances_scolaires: int
    jour_ferie: int
    meteo: str
    temperature: float
    velos_dispo: int
    evenement_arena: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(releve: Releve):
    X = preparer(pd.DataFrame([releve.model_dump()]), model.feature_names_in_)
    risque = float(model.predict_proba(X)[0, 1])
    return {"risque": round(risque, 3), "vide_dans_1h": risque >= 0.5}
