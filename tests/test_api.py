"""Tests de l'API : SQUELETTE À COMPLÉTER (étape 4 du TP).

À lancer après l'entraînement : l'API charge models/model.pkl à son démarrage.
Lancer : pytest tests/test_api.py -v   (depuis la racine du projet)
"""
import sys

import pytest

sys.path.insert(0, ".")          # pour que « from app.main import app » fonctionne

# Un relevé valide : sortie de concert, mardi soir de pluie, 3 vélos restants.
# Pour fabriquer un cas invalide : RELEVE | {"meteo": "neige"}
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


def test_predict(api):
    # TODO : envoyer RELEVE à /predict (api.post(..., json=...)),
    # vérifier le code 200 et que le risque est entre 0 et 1
    pytest.skip("à compléter")


def test_refuse_une_meteo_inconnue(api):
    # TODO : RELEVE avec "meteo": "neige" doit être refusé avec le code 422
    # (avec le kit de départ, l'API répond 500 : c'est un défaut à corriger dans app/main.py)
    pytest.skip("à compléter")


# TODO : d'autres cas invalides (heure 25, velos_dispo négatif, champ inconnu…).
# Astuce : @pytest.mark.parametrize évite d'écrire un test par cas.
