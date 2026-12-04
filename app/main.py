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
    # extra="forbid" : un champ inconnu (faute de frappe…) est refusé au lieu d'être ignoré.
    # strict=True : aucune conversion implicite. Sans lui, Pydantic transforme true en 1,
    # "22" en 22 ou 22.0 en 22. Les types doivent être exacts (un entier reste accepté
    # pour temperature : 9 est un float valide en JSON).
    model_config = ConfigDict(extra="forbid", strict=True)

    heure: int = Field(ge=0, le=23)
    jour_semaine: Literal["lundi", "mardi", "mercredi", "jeudi", "vendredi",
                          "samedi", "dimanche"]
    # int borné plutôt que Literal[0, 1] : Literal accepte true (True == 1 en Python),
    # alors qu'un int strict refuse les booléens
    vacances_scolaires: int = Field(ge=0, le=1)
    jour_ferie: int = Field(ge=0, le=1)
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
