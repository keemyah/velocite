# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/keemyah/velocite/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/keemyah/velocite/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3), **en binôme**. **Version de départ** : le prototype
d'un data scientist, qui « marche sur son PC ». À vous d'en faire un service
reproductible, testé, intégré en continu, conteneurisé et livré en **deux versions** (consignes :
`tp-maison-velocite.html`). À rendre le **dimanche 6 décembre 2026 à 23h59**, sur Blackboard : le **projet en ZIP** + le lien du **dépôt GitHub public**.

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle
s'occupe d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena**
(12e). À la sortie d'un concert, des centaines de spectateurs cherchent un vélo
en même temps ; le week-end, Bercy Village et le parc de Bercy attirent du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation
  de l'Accor Arena (relevée sur des billetteries en ligne, une date a pu changer),
  météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, licence CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible. Ce ne sont **pas** des données d'un
  opérateur de vélos. Le script `src/generer_donnees.py` les recrée à l'identique.

| Colonne | Signification |
|---|---|
| `date_heure` | date et heure du relevé (heure de Paris) |
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint |
| `jour_ferie` | 1 le 1er et le 11 novembre |
| `meteo` | `soleil`, `nuageux` ou `pluie` (vraie météo de l'heure) |
| `temperature` | température de l'heure, en °C (Open-Meteo) |
| `velos_dispo` | vélos présents au moment du relevé (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` (de 18 h à 23 h les soirs d'événement) |
| `evenement_nom` | nom de l'artiste ou du spectacle (vide sinon) |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Structure

```
data/raw/releves.csv       données (cible incluse)
data/raw/meteo_bercy.csv   vraie météo horaire à Bercy
params.yaml                paramètres
src/generer_donnees.py     recrée releves.csv (déjà fait)
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            évaluation -> metrics.json
src/predict.py             prédiction sur un CSV
app/main.py                API FastAPI (/health, /predict)
tests/                     tests pytest (test_api.py : squelette à compléter)
```

## Installation (Python 3.12 conseillé)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Sur Mac, `md5sum` n'existe pas : `md5 -r fichier` donne la même empreinte.

## Utilisation (toujours depuis la racine du projet)

```bash
python src/prepare.py
python src/train.py
python src/evaluate.py
python src/predict.py data/raw/releves.csv
pytest                             # test_api.py : 2 tests « skipped » à compléter
uvicorn app.main:app --port 8000   # puis http://127.0.0.1:8000/docs
```

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## API : entrées validées (422 au lieu de 500)

`app/main.py` valide chaque relevé avec Pydantic **avant** le modèle : modalités autorisées
(`Literal`), bornes (`heure` 0 à 23, `velos_dispo` 0 à 35, `temperature` -30 à 50 °C,
`vacances_scolaires` et `jour_ferie` 0 ou 1) et champs inconnus refusés (`extra="forbid"`).
Les types doivent être exacts (`strict=True`) : `true`, `"22"` ou `22.0` ne sont plus convertis
en silence en `1` ou `22`, ils sont refusés. Une entrée invalide renvoie une **422** qui explique le problème. `/health` et `/predict`
renvoient la version servie, lue dans le fichier `VERSION`.

## Docker

```bash
docker compose up -d --build      # construit velocite:1.0.0 (le modèle est entraîné par ./run.sh pendant le build)
docker compose ps                 # STATUS : healthy
docker compose down
```

Le healthcheck de `compose.yaml` appelle `/health` avec Python (`curl` n'est pas dans l'image slim).

```text
$ docker compose ps
NAME             IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
velocite-api-1   velocite:1.0.0   "uvicorn app.main:ap…"   api       8 seconds ago   Up 6 seconds (healthy)   0.0.0.0:8000->8000/tcp

$ curl -s http://localhost:8000/health
{"status":"ok","version":"1.0.0"}

$ curl -s -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.74,"vide_dans_1h":true,"version":"1.0.0"}

$ curl -s -w '\nHTTP %{http_code}\n' -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]}
HTTP 422
```

(`"heure": 25` renvoie aussi une 422.)

## Intégration continue

`.github/workflows/ci.yml` tourne à chaque push et à chaque pull request :
- **tests** : Python 3.12, `pip install -r requirements.txt`, `./run.sh`, `pytest`, puis
  `git diff --exit-code` (les métriques de `metrics.json` ne doivent pas avoir changé) ;
- **docker** : `docker compose up --wait` (healthy), `/health`, `"meteo": "neige"` → 422,
  et vérification que le service ne tourne pas en root.

## Bonus

- **Image non-root** : le Dockerfile crée l'utilisateur `velocite` (`USER velocite`). Si
  quelqu'un exploite une faille de l'API, il n'a pas les droits root dans le conteneur.
  Preuve : `docker compose exec api whoami` → `velocite`.
- **Publication sur GHCR** : `.github/workflows/publish.yml` construit et publie l'image sur
  `ghcr.io/keemyah/velocite` à chaque étiquette `v*` (onglet « Packages » du dépôt), avec le
  jeton automatique `GITHUB_TOKEN`, sans aucun secret stocké dans le dépôt.
## Porte de qualité : seuils et justification

`./run.sh` se termine par `src/verifier_qualite.py`, qui compare `metrics.json` aux seuils de
`params.yaml` (section `evaluate`). Si une métrique est en dessous, le script sort avec le code 1 :
`run.sh` s'arrête, la CI échoue, et un modèle moins bon ne peut pas être livré sans qu'on le voie.

| Métrique | Seuil | Repère « sans modèle » | Modèle actuel | Variation selon le découpage (20 graines) |
|---|---|---|---|---|
| ROC AUC | **0.80** | 0.50 (hasard) | 0.8588 | 0.82 à 0.92 |
| F1 (classe « vide ») | **0.50** | 0.33 (toujours prédire « vide ») | 0.5874 | 0.54 à 0.71 |

- **Pourquoi ces deux métriques ?** La station est vide dans l'heure dans seulement 20 % des
  relevés : l'accuracy serait trompeuse (prédire « jamais vide » donne déjà 80 %). Le ROC AUC
  mesure si le modèle classe bien les heures à risque, ce qui compte pour choisir où envoyer le
  camion. Le F1 mesure si les alertes au seuil de 0,5 sont utiles : assez de vraies alertes, sans
  trop de fausses.
- **Pourquoi ces valeurs ?** Elles sont nettement au-dessus d'un modèle qui ne sert à rien
  (0,50 et 0,33), et un peu en dessous de la plus mauvaise valeur obtenue en changeant seulement
  la graine du découpage (0,82 et 0,54). Un modèle sain passe donc toujours, et un modèle cassé
  ou nettement moins bon est refusé.
- **Vérifié** : avec `roc_auc_min: 0.99`, `run.sh` affiche « Modèle REFUSÉ » et s'arrête avec le
  code 1 (test `tests/test_qualite.py::test_run_sh_echoue_si_le_modele_est_sous_le_seuil`).

## Tests

```bash
./run.sh      # d'abord : l'API et test_qualite.py ont besoin du modèle et de metrics.json
pytest -v
```

- `tests/test_data.py` : empreintes md5, colonnes, une ligne par heure, pas de valeur manquante,
  modalités connues, bornes (heure, vélos, température), cohérence avec la date, événements le soir.
- `tests/test_qualite.py` : `metrics.json` au-dessus des seuils, la porte refuse un modèle moins bon,
  `run.sh` échoue sous le seuil, deux exécutions dans un dossier neuf donnent les mêmes métriques.
- `tests/test_predict.py` : encodage des relevés.
- `tests/test_api.py` : l'API (`/health`, `/predict`, erreurs 422).
