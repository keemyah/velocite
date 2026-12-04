# Journal des versions

Toutes les évolutions notables du service VéloCité. Une version = une étiquette Git `vX.Y.Z`,
une image Docker `velocite:X.Y.Z` et le contenu du fichier `VERSION` (renvoyé par `/health`).

Métriques calculées par `./run.sh` sur le jeu de test (20 % des relevés, graine 42), identiques
à chaque exécution. Porte de qualité : ROC AUC ≥ 0.80 et F1 ≥ 0.50.

## [1.1.0] - 2026-12-04

Évolution du modèle : **un seul réglage changé**, des arbres moins profonds. Le code, les
données, la graine et le seuil de décision de l'API (0.5) sont identiques à la 1.0.0.

### Modifié
- `params.yaml` : `train.max_depth` passe de **8** à **5**.

### Métriques (même jeu de test : 269 relevés, dont 54 « vide dans l'heure »)

| Métrique | 1.0.0 (`max_depth` 8) | 1.1.0 (`max_depth` 5) | Écart |
|---|---|---|---|
| Accuracy | 0.7807 | 0.7732 | -0.0075 |
| F1 | 0.5874 | 0.5906 | +0.0032 |
| ROC AUC | 0.8588 | 0.8587 | -0.0001 |
| Rappel (stations vides détectées) | 42 / 54 (0.778) | 44 / 54 (0.815) | +2 |
| Fausses alertes (camion envoyé pour rien) | 47 | 51 | +4 |
| F1 sur l'entraînement (surapprentissage) | 0.808 | 0.705 | écart train / test réduit |

La porte de qualité accepte la 1.1.0 (ROC AUC 0.8587 ≥ 0.80, F1 0.5906 ≥ 0.50).

Réglages écartés (même graine) : `max_depth` 10 (F1 0.607, ROC AUC 0.849, rappel 0.759) et 12
(F1 0.615, ROC AUC 0.852, rappel 0.741). Leur F1 est meilleur parce qu'ils font moins de fausses
alertes, mais ils **ratent plus de stations vides** et collent davantage aux données
d'entraînement (F1 train 0.905 et 0.947).

## [1.0.0] - 2026-12-04

Première version livrable : le prototype du data scientist devient un service reproductible,
testé, intégré en continu et conteneurisé.

### Modèle

| Réglage | Valeur |
|---|---|
| Algorithme | RandomForestClassifier, `class_weight="balanced"` |
| `n_estimators` | 200 |
| `max_depth` | 8 |
| Graines (`prepare.seed`, `train.seed`) | 42 |
| Seuil de décision de l'API | 0.5 |

| Métrique | Valeur | Seuil |
|---|---|---|
| Accuracy | 0.7807 | — |
| F1 | 0.5874 | ≥ 0.50 |
| ROC AUC | 0.8588 | ≥ 0.80 |

### Ajouté
- `run.sh` : vérification md5 des données, préparation, entraînement, évaluation, porte de qualité.
- Empreintes md5 des données brutes (`data/raw/donnees.md5`, `src/verifier_donnees.py`).
- Porte de qualité (`src/verifier_qualite.py`, seuils dans `params.yaml`) : `run.sh` échoue sous les seuils.
- Tests pytest : données, porte de qualité et reproductibilité, encodage, API (51 tests).
- Validation des entrées de l'API (Pydantic) : erreur 422 au lieu de 500 ; version dans `/health` et `/predict`.
- Types stricts dans l'API (`strict=True`) : `true`, `"22"` ou `22.0` sont refusés (422) au lieu d'être convertis en silence.
- `Dockerfile` (`python:3.12-slim`, utilisateur non-root), `compose.yaml` avec healthcheck.
- Intégration continue GitHub Actions (`run.sh`, `pytest`, dépôt propre, service Docker) et badge.
- Publication de l'image sur GitHub Container Registry à chaque étiquette `v*`.
- Fichiers `VERSION` et `CHANGELOG.md`.

### Corrigé
- Métriques différentes à chaque exécution : les graines de `params.yaml` sont enfin lues.
- Dépendances non épinglées : versions fixées avec `==` dans `requirements.txt`.
- Encodage dupliqué entre `prepare.py` et l'API : défini une seule fois (`predict.encoder`).
- Fichiers ouverts sans être fermés (`with open`), chemins de l'API indépendants du dossier courant.

Le détail de chaque défaut (cause et correction) est dans la section « Défauts trouvés » du README.
