"""Porte de qualité : refuse un modèle dont les métriques sont sous les seuils de params.yaml.

Lit metrics.json (écrit par evaluate.py) et la section « evaluate » de params.yaml.
Code de sortie 1 si une métrique est sous son seuil : run.sh s'arrête, donc la CI échoue
et un modèle moins bon ne peut pas être livré sans qu'on s'en rende compte.
Usage : python src/verifier_qualite.py
"""
import json
import sys

import yaml

# métrique de metrics.json -> clé du seuil dans params.yaml (section evaluate)
SEUILS = {"roc_auc": "roc_auc_min", "f1": "f1_min"}


def verifier(metrics, seuils):
    """Renvoie la liste des métriques sous leur seuil (vide = modèle accepté)."""
    return [f"{nom} = {metrics[nom]} < {seuils[cle]}"
            for nom, cle in SEUILS.items() if metrics[nom] < seuils[cle]]


if __name__ == "__main__":
    with open("params.yaml", encoding="utf-8") as f:
        seuils = yaml.safe_load(f)["evaluate"]
    with open("metrics.json", encoding="utf-8") as f:
        metrics = json.load(f)
    problemes = verifier(metrics, seuils)
    if problemes:
        print("Modèle REFUSÉ par la porte de qualité : " + " ; ".join(problemes))
        sys.exit(1)
    print("Modèle accepté : " + ", ".join(f"{n} = {metrics[n]} >= {seuils[c]}"
                                          for n, c in SEUILS.items()))
