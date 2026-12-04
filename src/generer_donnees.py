"""Génère le jeu de données de VéloCité : une station de vélos en libre-service, devant
l'Accor Arena (Paris-Bercy, 12e arrondissement), du 1er octobre au 25 novembre 2026.

Ce qui est RÉEL : les dates, les jours de la semaine, les vacances de la Toussaint
(zone C, du 17/10 au 01/11/2026, reprise le 02/11), les 1er et 11 novembre fériés,
la programmation de l'Accor Arena relevée sur des billetteries en ligne en novembre 2026
(à titre pédagogique : une date a pu changer ou être annulée), et la MÉTÉO heure par heure
à Bercy (data/raw/meteo_bercy.csv, archive Open-Meteo : réanalyse météo, pas une station
de mesure ; licence CC BY 4.0).
Ce qui est SIMULÉ : le nombre de vélos et la cible. Ce ne sont pas des données d'un
opérateur de vélos.

Un relevé par heure. Cible : la station a été vide dans l'heure suivante.
Script déterministe : la même graine donne exactement le même fichier.
Usage : python src/generer_donnees.py
"""
import numpy as np
import pandas as pd

GRAINE = 2027
CAPACITE = 35          # nombre de bornes de la station (fictif)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

# Programmation Accor Arena, octobre-novembre 2026 (soirées, ouverture des portes vers 18 h)
ARENA = {
    "2026-10-15": ("concert", "Stevie Wonder"),
    "2026-10-16": ("concert", "Gradur"),
    "2026-10-17": ("concert", "Youssou Ndour"),
    "2026-10-19": ("concert", "Bigflo & Oli"),
    "2026-10-20": ("concert", "Bigflo & Oli"),
    "2026-10-25": ("concert", "Don Toliver"),
    "2026-10-26": ("concert", "Meryl"),
    "2026-10-27": ("concert", "Meryl"),
    "2026-10-28": ("concert", "Duran Duran"),
    "2026-10-29": ("concert", "Macklemore"),
    "2026-10-30": ("concert", "Jungle"),
    "2026-10-31": ("concert", "Simple Plan"),
    "2026-11-02": ("spectacle", "The World of Hans Zimmer"),
    "2026-11-05": ("concert", "J. Cole"),
    "2026-11-06": ("concert", "Niall Horan"),
    "2026-11-07": ("concert", "Lujipeka"),
    "2026-11-12": ("concert", "Sofiane"),
    "2026-11-18": ("concert", "No Limit"),
    "2026-11-20": ("concert", "Christophe Maé"),
}
VACANCES = ("2026-10-17", "2026-11-01")      # Toussaint zone C : reprise le lundi 02/11
FERIES = {"2026-11-01", "2026-11-11"}


def generer(graine=GRAINE):
    rng = np.random.default_rng(graine)
    dates = pd.date_range("2026-10-01 00:00", "2026-11-25 23:00", freq="h")
    n = len(dates)
    jour_iso = dates.strftime("%Y-%m-%d")
    heure = dates.hour.to_numpy()
    jour = np.array([JOURS[d] for d in dates.day_of_week])
    vacances = ((jour_iso >= VACANCES[0]) & (jour_iso <= VACANCES[1])).astype(int)
    ferie = np.isin(jour_iso, list(FERIES)).astype(int)

    # Événement « en cours » autour de l'Arena : de 18 h (arrivées) à 23 h (sorties)
    soiree = (heure >= 18) & (heure <= 23)
    evenement = np.array([ARENA[j][0] if (j in ARENA and s) else "aucun"
                          for j, s in zip(jour_iso, soiree, strict=True)])
    nom = np.array([ARENA[j][1] if (j in ARENA and s) else "" for j, s in zip(jour_iso, soiree, strict=True)])

    # Vraie météo à Bercy : pluie si au moins 0,2 mm dans l'heure, soleil si ciel dégagé
    reel = pd.read_csv("data/raw/meteo_bercy.csv")
    assert list(reel["date_heure"]) == list(dates.strftime("%Y-%m-%d %H:%M"))
    pluie = reel["precipitation_mm"].to_numpy() >= 0.2
    degage = reel["nebulosite_pct"].to_numpy() < 40
    meteo = np.where(pluie, "pluie", np.where(degage, "soleil", "nuageux"))
    temperature = reel["temperature_c"].round(1).to_numpy()
    velos = rng.integers(0, CAPACITE + 1, size=n)

    repos = np.isin(jour, ["samedi", "dimanche"]) | (ferie == 1)
    pointe = ~repos & (np.isin(heure, [8, 9]) | np.isin(heure, [18, 19]))
    apres_midi_libre = repos & (heure >= 13) & (heure <= 19)   # Bercy Village, parc de Bercy
    sortie = np.isin(heure, [22, 23]) & (evenement != "aucun")  # fin de concert : ruée
    nuit = heure <= 5

    # Score latent : la station se vide quand il reste peu de vélos, à la sortie d'un
    # concert, aux heures de pointe, les après-midi de repos et par beau temps
    z = (
        0.6
        - 0.22 * velos
        + np.where(evenement != "aucun", 1.6, 0.0)
        + 2.2 * sortie
        + 1.1 * pointe
        + 0.9 * apres_midi_libre
        - 1.3 * nuit
        + np.where(meteo == "soleil", 0.6, np.where(meteo == "pluie", -0.9, 0.0))
        + 0.05 * (temperature - 12)
        + 0.4 * vacances
        + rng.normal(0, 0.6, size=n)
    )
    proba = 1 / (1 + np.exp(-z))
    vide = (rng.random(n) < proba).astype(int)

    return pd.DataFrame({
        "date_heure": dates.strftime("%Y-%m-%d %H:%M"),
        "heure": heure,
        "jour_semaine": jour,
        "vacances_scolaires": vacances,
        "jour_ferie": ferie,
        "meteo": meteo,
        "temperature": temperature,
        "velos_dispo": velos,
        "evenement_arena": evenement,
        "evenement_nom": nom,
        "vide_dans_1h": vide,
    })


if __name__ == "__main__":
    df = generer()
    df.to_csv("data/raw/releves.csv", index=False)
    print(f"{len(df)} relevés écrits dans data/raw/releves.csv "
          f"(station vide dans l'heure : {df['vide_dans_1h'].mean():.1%})")
