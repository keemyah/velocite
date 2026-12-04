"""Tests de la porte de qualité et de la reproductibilité.

Lancer depuis la racine du projet, après ./run.sh : pytest tests/test_qualite.py -v
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, "src")
from verifier_qualite import verifier  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
SEUILS = yaml.safe_load((RACINE / "params.yaml").read_text(encoding="utf-8"))["evaluate"]


def test_seuils_presents_et_plausibles():
    assert 0.5 < SEUILS["roc_auc_min"] < 1                    # au-dessus du hasard
    assert 0 < SEUILS["f1_min"] < 1


def test_metriques_au_dessus_des_seuils():
    metrics = json.loads((RACINE / "metrics.json").read_text(encoding="utf-8"))
    assert verifier(metrics, SEUILS) == []


@pytest.mark.parametrize("metrics, refusees", [
    ({"roc_auc": 0.95, "f1": 0.80}, []),
    ({"roc_auc": SEUILS["roc_auc_min"], "f1": SEUILS["f1_min"]}, []),   # pile au seuil : accepté
    ({"roc_auc": 0.60, "f1": 0.80}, ["roc_auc"]),
    ({"roc_auc": 0.95, "f1": 0.30}, ["f1"]),
    ({"roc_auc": 0.50, "f1": 0.00}, ["roc_auc", "f1"]),
])
def test_la_porte_refuse_un_modele_moins_bon(metrics, refusees):
    problemes = verifier(metrics, SEUILS)
    assert [p.split(" ")[0] for p in problemes] == refusees


def test_run_sh_echoue_si_le_modele_est_sous_le_seuil(tmp_path):
    """Seuil impossible (ROC AUC >= 0.99) : run.sh doit s'arrêter avec une erreur."""
    copie = _copier_projet(tmp_path)
    params = yaml.safe_load((copie / "params.yaml").read_text(encoding="utf-8"))
    params["evaluate"]["roc_auc_min"] = 0.99
    (copie / "params.yaml").write_text(yaml.safe_dump(params), encoding="utf-8")
    resultat = subprocess.run(["bash", "run.sh"], cwd=copie, capture_output=True, text=True)
    assert resultat.returncode != 0
    assert "REFUSÉ" in resultat.stdout


def test_deux_executions_donnent_les_memes_metriques(tmp_path):
    """Reproductibilité : deux ./run.sh dans un dossier neuf -> mêmes métriques que metrics.json."""
    copie = _copier_projet(tmp_path)
    resultats = []
    for _ in range(2):
        subprocess.run(["bash", "run.sh"], cwd=copie, check=True, capture_output=True)
        resultats.append((copie / "metrics.json").read_text(encoding="utf-8"))
    assert resultats[0] == resultats[1] == (RACINE / "metrics.json").read_text(encoding="utf-8")


def _copier_projet(destination):
    """Copie ce qu'il faut pour lancer run.sh, sans toucher aux fichiers du dépôt."""
    for nom in ["run.sh", "params.yaml"]:
        shutil.copy(RACINE / nom, destination / nom)
    shutil.copytree(RACINE / "src", destination / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(RACINE / "data" / "raw", destination / "data" / "raw")
    return destination
