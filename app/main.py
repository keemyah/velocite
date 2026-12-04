"""API de prédiction VéloCité : la station de l'Accor Arena sera-t-elle vide dans l'heure ?

Les entrées sont validées par Pydantic AVANT d'atteindre le modèle : une valeur hors du
domaine connu ("meteo": "neige", "heure": 25, champ inconnu…) donne une erreur 422 qui
explique le problème, au lieu d'une erreur 500 (ou, pire, d'une prédiction absurde).
"""
import sys
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

RACINE = Path(__file__).resolve().parent.parent   # chemins indépendants du dossier courant
sys.path.append(str(RACINE / "src"))
from predict import charger_modele, preparer  # noqa: E402

VERSION = (RACINE / "VERSION").read_text(encoding="utf-8").strip()

app = FastAPI(title="VéloCité - station Accor Arena vide dans l'heure", version=VERSION)
model = charger_modele(RACINE / "models" / "model.pkl")


class Releve(BaseModel):
    # extra="forbid" : un champ inconnu (faute de frappe…) est refusé au lieu d'être ignoré
    model_config = ConfigDict(extra="forbid")

    heure: int = Field(ge=0, le=23)
    jour_semaine: Literal["lundi", "mardi", "mercredi", "jeudi", "vendredi",
                          "samedi", "dimanche"]
    vacances_scolaires: Literal[0, 1]
    jour_ferie: Literal[0, 1]
    meteo: Literal["soleil", "nuageux", "pluie"]
    temperature: float = Field(ge=-30, le=50)
    velos_dispo: int = Field(ge=0, le=35)          # capacité de la station : 35 vélos
    evenement_arena: Literal["aucun", "concert", "spectacle"]


@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.post("/predict")
def predict(releve: Releve):
    X = preparer(pd.DataFrame([releve.model_dump()]), model.feature_names_in_)
    risque = float(model.predict_proba(X)[0, 1])
    return {"risque": round(risque, 3), "vide_dans_1h": risque >= 0.5, "version": VERSION}
