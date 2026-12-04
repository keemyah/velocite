"""Vérifie l'empreinte md5 des données brutes (équivalent de « md5sum -c data/raw/donnees.md5 »).

Écrit en Python (hashlib) pour marcher partout : Linux, Windows, Mac (où md5sum n'existe pas)
et dans la CI. Code de sortie 1 si un fichier a changé.
Usage : python src/verifier_donnees.py
Après un changement VOLONTAIRE des données : python src/verifier_donnees.py --mettre-a-jour
"""
import hashlib
import sys
from pathlib import Path

EMPREINTES = Path("data/raw/donnees.md5")
FICHIERS = ["data/raw/releves.csv", "data/raw/meteo_bercy.csv"]


def md5(chemin):
    return hashlib.md5(Path(chemin).read_bytes()).hexdigest()


def verifier(fichier_empreintes=EMPREINTES):
    """Renvoie la liste des fichiers dont l'empreinte ne correspond pas (vide = tout va bien)."""
    problemes = []
    for ligne in Path(fichier_empreintes).read_text(encoding="utf-8").splitlines():
        attendu, chemin = ligne.split(maxsplit=1)
        if not Path(chemin).exists() or md5(chemin) != attendu:
            problemes.append(chemin)
    return problemes


if __name__ == "__main__":
    if "--mettre-a-jour" in sys.argv:
        EMPREINTES.write_text("".join(f"{md5(c)}  {c}\n" for c in FICHIERS),
                              encoding="utf-8", newline="\n")
        print(f"Empreintes écrites dans {EMPREINTES}")
        sys.exit(0)
    problemes = verifier()
    if problemes:
        print("Données MODIFIÉES ou absentes : " + ", ".join(problemes))
        sys.exit(1)
    print("Données OK (empreintes md5 identiques)")
