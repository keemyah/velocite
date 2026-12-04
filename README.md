# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/keemyah/velocite/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/keemyah/velocite/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3), **en binôme** :

- **Keemyah OMOLONGO** ([@keemyah](https://github.com/keemyah))
- **Jhesime Harolde KONNON** ([@Harolde04](https://github.com/Harolde04))

Point de départ : le prototype d'un data scientist, qui « marche sur son PC ». Nous en avons
fait un service **versionné, reproductible, testé, intégré en continu, conteneurisé** et livré
en **deux versions** (voir [`CHANGELOG.md`](CHANGELOG.md)).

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
data/raw/releves.csv        données (cible incluse)
data/raw/meteo_bercy.csv    vraie météo horaire à Bercy
data/raw/donnees.md5        empreintes md5 des données brutes
params.yaml                 paramètres : graines, réglages du modèle, seuils de qualité
run.sh                      chaîne complète (md5 -> prepare -> train -> evaluate -> porte de qualité)
src/verifier_donnees.py     contrôle des empreintes md5 (hashlib)
src/prepare.py              encodage + découpage -> data/processed/
src/train.py                entraînement -> models/model.pkl
src/evaluate.py             évaluation -> metrics.json
src/verifier_qualite.py     porte de qualité : refuse un modèle sous les seuils
src/predict.py              encodage (partagé avec l'API) + prédiction sur un CSV
src/generer_donnees.py      recrée releves.csv (déjà fait)
app/main.py                 API FastAPI (/health, /predict), entrées validées
tests/                      tests pytest : données, qualité, encodage, API
Dockerfile, compose.yaml    image et service Docker (healthcheck)
.github/workflows/          CI (ci.yml) et publication de l'image sur GHCR (publish.yml)
VERSION, CHANGELOG.md       version servie et journal des versions
requirements-dev.txt        outils de développement (ruff, pre-commit), en plus de requirements.txt
ruff.toml, .pre-commit-config.yaml   linter et hook git (bonus)
.github/dependabot.yml      mises à jour automatiques des dépendances (bonus)
```

## Tout relancer depuis un poste neuf

Prérequis : Git, **Python 3.12**, et Docker pour la partie service (sinon : GitHub Codespaces).

```bash
git clone https://github.com/keemyah/velocite.git
cd velocite
python3.12 -m venv .venv          # Windows : py -3.12 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt    # versions épinglées (==)
./run.sh                           # md5, prepare, train, evaluate, porte de qualité
pytest                             # 51 tests
git status                         # propre : metrics.json n'a pas changé
```

Puis le service :

```bash
docker compose up -d --build       # construit velocite:1.1.0 (le modèle est entraîné pendant le build)
docker compose ps                  # STATUS : healthy
curl http://localhost:8000/health  # {"status":"ok","version":"1.1.0"}
docker compose down
```

Sans Docker, l'API se lance aussi directement (après `./run.sh`) :
`uvicorn app.main:app --port 8000`, puis http://127.0.0.1:8000/docs.
`python src/predict.py data/raw/releves.csv` affiche les 10 heures les plus à risque.

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Métriques obtenues (et preuve qu'elles ne changent plus)

`./run.sh` écrit `metrics.json`, qui est versionné dans Git :

| Métrique | v1.0.0 (`max_depth` 8) | v1.1.0 (`max_depth` 5, version actuelle) |
|---|---|---|
| Accuracy | 0.7807 | 0.7732 |
| F1 | 0.5874 | 0.5906 |
| ROC AUC | 0.8588 | 0.8587 |

Deux exécutions de suite donnent exactement les mêmes métriques :

```text
$ ./run.sh && cp metrics.json /tmp/run1.json && ./run.sh > /dev/null && diff /tmp/run1.json metrics.json && echo IDENTIQUES
...
== 4/5 Évaluation
{'accuracy': 0.7732, 'f1': 0.5906, 'roc_auc': 0.8587}
== 5/5 Porte de qualité (seuils de params.yaml)
Modèle accepté : roc_auc = 0.8587 >= 0.8, f1 = 0.5906 >= 0.5
== Chaîne terminée sans erreur
IDENTIQUES
$ git status --short
$
```

Cette preuve est aussi automatisée :
- `tests/test_qualite.py::test_deux_executions_donnent_les_memes_metriques` relance `run.sh` deux
  fois dans un dossier temporaire et compare au `metrics.json` du dépôt ;
- la CI échoue si `metrics.json` a changé après `./run.sh` (`git diff --exit-code`).

## Deux versions : v1.0.0 et v1.1.0

Chaque version = une étiquette Git (`v1.0.0`, `v1.1.0`), une image Docker (`velocite:1.0.0`,
`velocite:1.1.0`, aussi publiée sur `ghcr.io/keemyah/velocite`), le fichier `VERSION` (renvoyé
par `/health`) et une entrée du [`CHANGELOG.md`](CHANGELOG.md).

La v1.1.0 change **un seul réglage** dans `params.yaml` : `train.max_depth` passe de 8 à 5
(détail des métriques avant / après dans le CHANGELOG).

**La v1.1.0 est-elle meilleure ?** Un peu : ROC AUC identique (0.8587 contre 0.8588), F1 en
légère hausse (0.5906 contre 0.5874), et surtout elle détecte 44 stations vides sur 54 au lieu de
42, au prix de 4 fausses alertes de plus (accuracy 0.7732 contre 0.7807).
**La garderiez-vous en service ?** Oui : pour VéloCité, rater une station vide (des spectateurs
sans vélo à la sortie d'un concert) coûte plus cher qu'un camion envoyé pour rien. Ses arbres
moins profonds collent aussi moins aux données d'entraînement (F1 train 0.705 contre 0.808),
ce qui la rend plus robuste sur de nouvelles semaines. Et si elle déçoit en production, revenir à
la v1.0.0 prend une commande (ci-dessous).

### Passer d'une version à l'autre (et revenir en arrière)

Les deux images existent en local (construites depuis chaque étiquette :
`git checkout v1.0.0 && docker compose build`, puis de même pour `v1.1.0`). `compose.yaml`
choisit l'image avec `VELOCITE_VERSION`, sans rien reconstruire :

```text
$ docker images velocite
velocite:1.1.0   b8929acb20be
velocite:1.0.0   4b26f7bbb936

$ VELOCITE_VERSION=1.1.0 docker compose up -d --no-build --wait
 Container velocite-api-1  Healthy
$ docker compose ps --format "table {{.Name}}	{{.Image}}	{{.Status}}"
NAME             IMAGE            STATUS
velocite-api-1   velocite:1.1.0   Up 6 seconds (healthy)
$ curl -s localhost:8000/health
{"status":"ok","version":"1.1.0"}

$ VELOCITE_VERSION=1.0.0 docker compose up -d --no-build --wait     # retour arrière
 Container velocite-api-1  Healthy
$ docker compose ps --format "table {{.Name}}	{{.Image}}	{{.Status}}"
NAME             IMAGE            STATUS
velocite-api-1   velocite:1.0.0   Up 6 seconds (healthy)
$ curl -s localhost:8000/health
{"status":"ok","version":"1.0.0"}
```

Même sortie de concert (mardi soir de pluie, 3 vélos) sur les deux versions :

```text
v1.0.0 : {"risque":0.74,"vide_dans_1h":true,"version":"1.0.0"}
v1.1.0 : {"risque":0.728,"vide_dans_1h":true,"version":"1.1.0"}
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
docker compose up -d --build      # construit velocite:<VERSION> (le modèle est entraîné par ./run.sh pendant le build)
docker compose ps                 # STATUS : healthy
docker compose down
```

Le healthcheck de `compose.yaml` appelle `/health` avec Python (`curl` n'est pas dans l'image slim).

Sorties obtenues sur la v1.0.0 :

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
- **ruff + pre-commit** : `ruff` (linter, règles dans `ruff.toml`) repère les erreurs et le code
  mal écrit (import inutile, variable non définie, imports mal triés…). `pre-commit` le lance à
  chaque `git commit` et **refuse le commit** s'il trouve une erreur ; le job **Lint** de la CI
  fait la même vérification, pour le cas où le hook n'est pas installé. Installation (une fois) :
  `pip install -r requirements-dev.txt && pre-commit install` ; tout vérifier :
  `pre-commit run --all-files`.
- **Dependabot** : `.github/dependabot.yml` vérifie chaque semaine `requirements.txt` et les
  actions des workflows, et ouvre une pull request quand une nouvelle version sort (correctif de
  sécurité…). Nos versions restent épinglées : la mise à jour est explicite, et la CI la teste
  avant qu'on la fusionne.

## Porte de qualité : seuils et justification

`./run.sh` se termine par `src/verifier_qualite.py`, qui compare `metrics.json` aux seuils de
`params.yaml` (section `evaluate`). Si une métrique est en dessous, le script sort avec le code 1 :
`run.sh` s'arrête, la CI échoue, et un modèle moins bon ne peut pas être livré sans qu'on le voie.

| Métrique | Seuil | Repère « sans modèle » | v1.0.0 → v1.1.0 | Variation selon le découpage (20 graines, v1.0.0) |
|---|---|---|---|---|
| ROC AUC | **0.80** | 0.50 (hasard) | 0.8588 → 0.8587 | 0.82 à 0.92 |
| F1 (classe « vide ») | **0.50** | 0.33 (toujours prédire « vide ») | 0.5874 → 0.5906 | 0.54 à 0.71 |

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

Les bornes de température ne sont volontairement pas les mêmes : `test_data.py` vérifie que les
**données d'entraînement** restent plausibles pour Paris (-20 à 45 °C ; observé : 1,2 à 24,8 °C),
alors que l'API accepte toute **entrée** physiquement possible (-30 à 50 °C) et ne refuse que les
valeurs absurdes.

## Défauts trouvés

Chaque défaut du prototype de départ, sa cause et notre correction.

| # | Défaut constaté | Cause | Correction |
|---|---|---|---|
| 1 | Deux lancements de `prepare → train → evaluate` donnent des **métriques différentes** | `train_test_split` sans `random_state` : le découpage entraînement / test change à chaque fois. `prepare.seed` existait dans `params.yaml` mais n'était jamais lu | `random_state=params["seed"]` dans `src/prepare.py` |
| 2 | Même avec le même découpage, le **modèle change** | `RandomForestClassifier` sans `random_state` : les arbres sont tirés au hasard. `train.seed` n'était jamais lu non plus | `random_state=params["seed"]` dans `src/train.py` |
| 3 | Le projet **ne s'installera pas pareil dans six mois** ou sur une autre machine | `requirements.txt` sans versions : `pip` installe les dernières versions du moment | Versions épinglées avec `==`, testées avec Python 3.12 ; `.python-version` ; image `python:3.12-slim` |
| 4 | On peut **entraîner sur des données modifiées** sans le savoir | Aucun contrôle des données brutes | Empreintes md5 dans `data/raw/donnees.md5`, vérifiées par `src/verifier_donnees.py` (étape 1 de `run.sh`, test `test_empreintes_md5_inchangees`) ; `.gitattributes` empêche Git de convertir les fins de ligne des CSV |
| 5 | **Encodage dupliqué** entre l'entraînement et l'API | `prepare.py` avait sa propre copie des tables météo / jour / événement : une modification d'un seul côté aurait faussé les prédictions sans erreur | Encodage défini une seule fois (`encoder` dans `src/predict.py`), réutilisé par `prepare.py` et l'API |
| 6 | `"meteo": "neige"` → **erreur 500** | Aucune validation : la valeur arrive jusqu'à l'encodage, qui plante (`KeyError`) | Validation Pydantic (`Literal["soleil","nuageux","pluie"]`) : **422** avec un message clair |
| 7 | `"heure": 25` → **accepté (200)**, avec une prédiction absurde ; de même pour `velos_dispo` négatif, un champ inconnu ignoré… | Champs typés `int` / `str` sans bornes | `Field(ge=0, le=23)`, `velos_dispo` 0 à 35, `Literal` pour les modalités, `int` strict 0 ou 1 (`true` refusé), `extra="forbid"`, `strict=True` (pas de conversion implicite) : **422** |
| 8 | On peut **livrer un modèle moins bon** sans s'en rendre compte | `evaluate.py` écrit les métriques, mais rien ne les compare à un seuil | Porte de qualité (`src/verifier_qualite.py`, seuils dans `params.yaml`) : `run.sh` s'arrête, la CI échoue |
| 9 | On ne sait pas **quelle version** du service répond | `/health` renvoie seulement `{"status": "ok"}` | Fichier `VERSION`, renvoyé par `/health` et `/predict` |
| 10 | Chaîne **manuelle** et non testée | Trois commandes à lancer dans le bon ordre ; tests de l'API laissés en squelette (`skip`) | `run.sh` (`set -euo pipefail`) ; 51 tests pytest ; CI GitHub Actions à chaque push et pull request |
| 11 | L'API **plante si on la lance d'un autre dossier** | Chemins relatifs au dossier courant (`models/model.pkl`, `sys.path.append("src")`) | Chemins calculés depuis l'emplacement de `app/main.py` |
| 12 | Fichiers **ouverts sans être fermés** | `pickle.load(open(...))`, `json.dump(..., open(...))` | `with open(...)` partout ; `metrics.json` écrit en UTF-8 avec des fins de ligne LF (identique sur toutes les machines) |
