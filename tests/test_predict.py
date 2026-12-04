import sys

import pandas as pd

sys.path.append("src")
from predict import preparer  # noqa: E402


def test_preparer_encode_meteo_jour_evenement():
    df = pd.DataFrame([{"date_heure": "2026-10-20 21:00", "heure": 21, "jour_semaine": "mardi",
                        "vacances_scolaires": 1, "jour_ferie": 0, "meteo": "pluie",
                        "temperature": 9.5, "velos_dispo": 3, "evenement_arena": "concert",
                        "evenement_nom": "Bigflo & Oli"}])
    colonnes = ["heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
                "temperature", "velos_dispo", "evenement_arena"]
    X = preparer(df, colonnes)
    assert list(X.columns) == colonnes
    assert X.loc[0, "meteo"] == 2
    assert X.loc[0, "jour_semaine"] == 1
    assert X.loc[0, "evenement_arena"] == 1
