"""Tests des données brutes : on n'entraîne jamais sur des données inattendues.

Lancer depuis la racine du projet : pytest tests/test_data.py -v
"""
import sys

import pandas as pd
import pytest

sys.path.insert(0, "src")
from predict import ENCODAGES  # noqa: E402  (les modalités connues du modèle et de l'API)
from verifier_donnees import verifier  # noqa: E402

COLONNES = ["date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
            "temperature", "velos_dispo", "evenement_arena", "evenement_nom", "vide_dans_1h"]


@pytest.fixture(scope="module")
def releves():
    return pd.read_csv("data/raw/releves.csv", parse_dates=["date_heure"])


def test_empreintes_md5_inchangees():
    assert verifier() == [], "données modifiées : relancer verifier_donnees.py --mettre-a-jour si c'est voulu"


def test_colonnes_attendues(releves):
    assert list(releves.columns) == COLONNES


def test_un_releve_par_heure(releves):
    assert len(releves) == 1344                               # 56 jours x 24 heures
    assert releves["date_heure"].is_unique
    assert (releves["date_heure"].diff().dropna() == pd.Timedelta("1h")).all()


def test_pas_de_valeur_manquante(releves):
    # evenement_nom est vide les soirs sans événement : c'est normal, il n'est pas utilisé par le modèle
    assert releves.drop(columns=["evenement_nom"]).notna().all().all()


@pytest.mark.parametrize("colonne", list(ENCODAGES))
def test_modalites_connues(releves, colonne):
    # une modalité inconnue (ex. « neige ») ferait planter l'encodage
    assert set(releves[colonne]) <= set(ENCODAGES[colonne])


def test_valeurs_dans_les_bornes(releves):
    assert releves["heure"].between(0, 23).all()
    assert releves["velos_dispo"].between(0, 35).all()       # capacité de la station
    assert releves["temperature"].between(-20, 45).all()     # plausible à Paris
    for colonne in ["vacances_scolaires", "jour_ferie", "vide_dans_1h"]:
        assert set(releves[colonne]) <= {0, 1}


def test_coherence_avec_la_date(releves):
    jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    assert (releves["heure"] == releves["date_heure"].dt.hour).all()
    assert (releves["jour_semaine"] == releves["date_heure"].dt.day_of_week.map(dict(enumerate(jours)))).all()


def test_evenements_le_soir_avec_un_nom(releves):
    soirs = releves[releves["evenement_arena"] != "aucun"]
    assert soirs["heure"].between(18, 23).all()
    assert soirs["evenement_nom"].notna().all()
    assert releves.loc[releves["evenement_arena"] == "aucun", "evenement_nom"].isna().all()


def test_les_deux_classes_sont_presentes(releves):
    taux = releves["vide_dans_1h"].mean()
    assert 0.05 < taux < 0.95                                 # ~20 % de « vide dans l'heure »
