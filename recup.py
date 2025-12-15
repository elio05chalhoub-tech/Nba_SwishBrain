import os
import time
import pandas as pd
from nba_api.stats.endpoints import LeagueGameLog

API_DELAY = 1

SEASONS_FULL = ["2024-25", "2025-26"]
CURRENT_SEASON = "2025-26"
OLD_SEASON = "2024-25"

OUTPUT_DIR = "data/raw/games"
os.makedirs(OUTPUT_DIR, exist_ok=True)

SEASON_TYPES = {
    "Preseason": "Pre Season",
    "Regular": "Regular Season",
    "Playoffs": "Playoffs"
}

def season_files_exist(team, season):
    """Vérifie que TOUS les fichiers d'une saison existent."""
    for stype in SEASON_TYPES.keys():
        filename = f"{team}_{season.replace('-', '')}_{stype}.csv"
        if not os.path.exists(os.path.join(OUTPUT_DIR, filename)):
            return False
    return True

def delete_current_season_files(team):
    """Supprime tous les fichiers de la saison 2025-26 pour une équipe."""
    print(f"  Suppression de l'ancienne saison {CURRENT_SEASON} pour {team}...")
    removed = False
    for stype in list(SEASON_TYPES.keys()) + ["PlayIn"]:
        filename = f"{team}_{CURRENT_SEASON.replace('-', '')}_{stype}.csv"
        path = os.path.join(OUTPUT_DIR, filename)

        if os.path.exists(path):
            os.remove(path)
            removed = True
            print(f"    Supprimé : {filename}")

    if not removed:
        print("    Aucun fichier à supprimer.")

def save_team_file(df, team, season, stype):
    filename = f"{team}_{season.replace('-', '')}_{stype}.csv"
    path = os.path.join(OUTPUT_DIR, filename)
    df.to_csv(path, index=False)
    print(f"    Sauvegardé : {path} ({len(df)} matchs)")

def detect_playin(df_reg):
    if "GAME_ID" not in df_reg.columns:
        return pd.DataFrame()

    # Chaque GAME_ID qui commence par "0042"
    mask = df_reg["GAME_ID"].astype(str).str.startswith("0042")
    return df_reg[mask]

def scrape_season(team, season):
    """Scrape une saison complète."""
    print(f"\n=== Saison {season} ===")
    regular_df = None

    for stype, api_name in SEASON_TYPES.items():
        print(f"  → {stype}...")

        try:
            log = LeagueGameLog(season=season, season_type_all_star=api_name)
            df = log.get_data_frames()[0]
            df_team = df[df["TEAM_ABBREVIATION"] == team]

            if df_team.empty:
                print("    Aucun match.")
                continue

            save_team_file(df_team, team, season, stype)

            if stype == "Regular":
                regular_df = df_team.copy()

            time.sleep(API_DELAY)

        except Exception as e:
            print(f"    Erreur : {e}")

    # Play-In
    if regular_df is not None:
        print("  → Play-In...")
        playin = detect_playin(regular_df)
        if not playin.empty:
            save_team_file(playin, team, season, "PlayIn")
        else:
            print("    Aucun match Play-In.")

def fetch_team_data(team, full_if_missing=True):
    """
    Règles :
    - Si 2024-25 existe ⇒ ne jamais rescrapper.
    - Si 2025-26 existe ⇒ supprimer et rescrapper.
    - Si 2024-25 n'existe pas ⇒ télécharger 2024-25 + 2025-26.
    """

    print(f"\nRécupération pour {team}...")

    old_exists = season_files_exist(team, OLD_SEASON)
    current_exists = season_files_exist(team, CURRENT_SEASON)

    # CAS 1 : La saison 2024-25 existe déjà
    if old_exists:
        print("  Saison 2024-25 déjà présente → ignorée")

        # Si la saison actuelle existe → on la supprime et la rescrappe
        if current_exists:
            delete_current_season_files(team)
            scrape_season(team, CURRENT_SEASON)
        else:
            # Sinon → scraper uniquement la saison actuelle
            print("  Saison 2025-26 manquante → récupération")
            scrape_season(team, CURRENT_SEASON)

        return

    # CAS 2 : 2024-25 n'existe pas → télécharger les deux saisons
    print("  Saison 2024-25 manquante → scraping complet")
    scrape_season(team, OLD_SEASON)
    scrape_season(team, CURRENT_SEASON)
