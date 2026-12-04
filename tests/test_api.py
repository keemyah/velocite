"""Tests de l'API : réponses valides, version, et refus (422) des entrées invalides.

À lancer après l'entraînement (./run.sh) : l'API charge models/model.pkl à son démarrage.
Lancer : pytest tests/test_api.py -v   (depuis la racine du projet)
"""
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))  # pour que « from app.main import app » fonctionne

# Un relevé valide : sortie de concert, mardi soir de pluie, 3 vélos restants.
RELEVE = {"heure": 22, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
          "meteo": "pluie", "temperature": 9.5, "velos_dispo": 3,
          "evenement_arena": "concert"}


@pytest.fixture(scope="module")
def api():
    """Un faux client HTTP qui appelle l'API sans lancer uvicorn."""
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


def test_health(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"


def test_health_renvoie_la_version_du_fichier_version(api):
    version = (RACINE / "VERSION").read_text(encoding="utf-8").strip()
    assert api.get("/health").json()["version"] == version


def test_predict(api):
    reponse = api.post("/predict", json=RELEVE)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert 0 <= corps["risque"] <= 1
    assert corps["vide_dans_1h"] == (corps["risque"] >= 0.5)


def test_accepte_une_temperature_entiere(api):
    # strict=True ne doit pas refuser 9 pour un float : en JSON, 9 est un nombre valide
    assert api.post("/predict", json=RELEVE | {"temperature": 9}).status_code == 200


def test_refuse_une_meteo_inconnue(api):
    reponse = api.post("/predict", json=RELEVE | {"meteo": "neige"})
    assert reponse.status_code == 422           # et non plus 500


@pytest.mark.parametrize("modification", [
    {"heure": 25},
    {"heure": -1},
    {"velos_dispo": -3},
    {"velos_dispo": 36},
    {"jour_semaine": "funday"},
    {"evenement_arena": "match"},
    {"vacances_scolaires": 2},
    {"jour_ferie": -1},
    {"temperature": 80},
    {"heure": "vingt-deux"},
    {"champ_inconnu": 1},
    # strict=True : pas de conversion implicite des types
    {"vacances_scolaires": True},
    {"jour_ferie": False},
    {"heure": "22"},
    {"heure": 22.0},
    {"velos_dispo": "3"},
    {"temperature": "9.5"},
], ids=lambda m: f"{next(iter(m))}={next(iter(m.values()))}")
def test_refuse_les_releves_invalides(api, modification):
    assert api.post("/predict", json=RELEVE | modification).status_code == 422


@pytest.mark.parametrize("champ", list(RELEVE))
def test_refuse_un_champ_manquant(api, champ):
    releve = {k: v for k, v in RELEVE.items() if k != champ}
    assert api.post("/predict", json=releve).status_code == 422
