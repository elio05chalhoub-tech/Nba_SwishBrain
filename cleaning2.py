# cleaning2.py
# -*- coding: utf-8 -*-

import os
import pandas as pd
from cleaning import _safe_numeric
import numpy as np
from sklearn.model_selection import train_test_split

def get_training_teams(user_team1, user_team2, raw_dir="data/raw/games"):
    """
    Retourne TOUTES les équipes présentes dans data/raw/games
    sauf les deux équipes choisies par l'utilisateur.
    """
    if not os.path.exists(raw_dir):
        print(f"[get_training_teams] Dossier introuvable : {raw_dir}")
        return []

    raw_teams = {
        f.split("_")[0]
        for f in os.listdir(raw_dir)
        if f.endswith(".csv") and len(f.split("_")[0]) == 3
    }

    training_teams = [
        t for t in raw_teams
        if t not in (user_team1, user_team2)
    ]

    training_teams = sorted(list(training_teams))

    print(f"[get_training_teams] Équipes trouvées dans RAW : {sorted(list(raw_teams))}")
    print(f"[get_training_teams] Équipes utilisées pour le training (hors {user_team1}, {user_team2}) : {training_teams}")

    return training_teams


def clean_training_teams(
    teams_list,
    raw_dir="data/raw/games",
    out_path="data/clean/training.csv"
):


    dfs = []

    if not os.path.exists(raw_dir):
        return None

    if not teams_list:
        return None

    for team in teams_list:
        files = [
            os.path.join(raw_dir, f)
            for f in os.listdir(raw_dir)
            if f.startswith(team) and f.endswith(".csv")
        ]

        if not files:
            continue

        for fp in files:
            df = pd.read_csv(fp).drop_duplicates()
            df["TEAM"] = team

            if "GAME_DATE" in df.columns:
                df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"], errors="coerce")
                df["GAME_DATE"] = df["GAME_DATE"].dt.strftime("%Y-%m-%d")

            for col in df.columns:
                if col != "GAME_DATE":
                    df[col] = _safe_numeric(df[col])

            dfs.append(df)

    if not dfs:
        return None

    df = pd.concat(dfs, ignore_index=True)

    df["HOME"] = df["MATCHUP"].apply(
        lambda x: 1 if isinstance(x, str) and "vs." in x else 0
    )
    df["VICTORY"] = df["WL"].apply(lambda x: 1 if x == "W" else 0)
    df["TEAM_ID_NUM"] = df["TEAM"].astype("category").cat.codes

    def extract_opp(m):
        if not isinstance(m, str):
            return None
        m = m.replace("vs. ", "").replace("@ ", "")
        parts = m.split(" ")
        return parts[-1] if len(parts) > 1 else None

    df["OPP"] = df["MATCHUP"].apply(extract_opp)
    df["OPP_ID"] = df["OPP"].astype("category").cat.codes

    if "GAME_ID" in df.columns and "TEAM_ID" in df.columns:
        def assign_opp(group):
            if group["TEAM_ID"].nunique() != 2 or len(group) != 2:
                group["OPP_TEAM_ID"] = np.nan
            else:
                vals = group["TEAM_ID"].values
                group["OPP_TEAM_ID"] = vals[::-1]
            return group

        df = df.groupby("GAME_ID", group_keys=False).apply(assign_opp)

    if "PTS" in df.columns:
        df["POINT_DIFF"] = df.groupby("GAME_ID")["PTS"].transform(
            lambda x: x.iloc[0] - x.iloc[-1] if len(x) == 2 else 0
        )

    drop_cols = [
        "TEAM_NAME",
        "TEAM_ABBREVIATION",
        "MATCHUP",
        "OPP",
        "TEAM",
        "WL",
        "VIDEO_AVAILABLE",
    ]
    df = df.drop(columns=[c for c in drop_cols if c in df.columns], errors="ignore")

    if "GAME_DATE" in df.columns:
        df = df.sort_values("GAME_DATE")

    base_dir = os.path.dirname(out_path)
    os.makedirs(base_dir, exist_ok=True)

    base_cols = []
    if "SEASON_ID" in df.columns:
        base_cols.append("SEASON_ID")
    if "TEAM_ID" in df.columns:
        base_cols.append("TEAM_ID")
    if "OPP_TEAM_ID" in df.columns:
        base_cols.append("OPP_TEAM_ID")
    elif "OPP_ID" in df.columns:
        base_cols.append("OPP_ID")
    if "GAME_DATE" in df.columns:
        base_cols.append("GAME_DATE")
    if "VICTORY" in df.columns:
        base_cols.append("VICTORY")

    training_base = df[base_cols].copy()
    training_base.to_csv(os.path.join(base_dir, "training_base.csv"), index=False)

    training_full = df.copy()
    training_full.to_csv(os.path.join(base_dir, "training_full.csv"), index=False)

    train_df, test_df = train_test_split(
        training_full,
        test_size=0.2,
        shuffle=True,
        random_state=42
    )

    train_df.to_csv(os.path.join(base_dir, "training_train.csv"), index=False)
    test_df.to_csv(os.path.join(base_dir, "training_test.csv"), index=False)

    test_ids_cols = [c for c in base_cols if c in test_df.columns]
    training_test_ids = test_df[test_ids_cols].copy()
    training_test_ids.to_csv(os.path.join(base_dir, "training_test_ids.csv"), index=False)

    return train_df, test_df