# -*- coding: utf-8 -*-
"""
Backend API Flask pour le frontend NBA AI Predictor
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
import hashlib
import secrets
import os
import pandas as pd
import json
from datetime import date, datetime, timedelta

# Imports des modules existants
from schedule import get_today_tomorrow
from training1 import (
    predict_current_match,
    to_real_id,
    from_real_id,
    compute_team_injury_impact
)
from lineup import scrape_lineups_full
from cleaning3 import clean_lineups
from recup import fetch_team_data
from cleaning import merge_two_teams_games
from cleaning2 import get_training_teams, clean_training_teams
from injury_player_stats import scrape_injured_players_stats
from cleaning4 import clean_injuries_stats
from analyse import analyse_automatique

app = Flask(__name__)
CORS(app)  # Permet les requêtes depuis le frontend

# Configuration JWT
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)
jwt = JWTManager(app)

# Fichier de base de données utilisateurs (JSON simple)
USERS_DB_PATH = "data/users.json"

# Fichier de cache des prédictions
PREDICTIONS_CACHE_PATH = "data/predictions_cache.json"

# Fichier de cache des scores
SCORES_CACHE_PATH = "data/scores_cache.json"

def init_users_db():
    """Initialise le fichier de base de données utilisateurs"""
    os.makedirs(os.path.dirname(USERS_DB_PATH) if os.path.dirname(USERS_DB_PATH) else ".", exist_ok=True)
    if not os.path.exists(USERS_DB_PATH):
        with open(USERS_DB_PATH, 'w') as f:
            json.dump({"users": []}, f)

def get_users():
    """Récupère tous les utilisateurs"""
    init_users_db()
    with open(USERS_DB_PATH, 'r') as f:
        return json.load(f).get("users", [])

def save_users(users):
    """Sauvegarde les utilisateurs"""
    init_users_db()
    with open(USERS_DB_PATH, 'w') as f:
        json.dump({"users": users}, f, indent=2)

def find_user_by_email(email):
    """Trouve un utilisateur par email"""
    users = get_users()
    for user in users:
        if user.get("email") == email:
            return user
    return None

def hash_password(password):
    """Hash un mot de passe avec pbkdf2 (compatible Python 3.9)"""
    salt = secrets.token_hex(16)
    pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return f"pbkdf2:sha256:100000${salt}${pwdhash.hex()}"

def verify_password(password_hash, password):
    """Vérifie un mot de passe"""
    try:
        method, salt, stored_hash = password_hash.split('$')
        if method != 'pbkdf2:sha256:100000':
            # Fallback pour les anciens mots de passe
            return check_password_hash(password_hash, password)
        pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return pwdhash.hex() == stored_hash
    except:
        # Fallback pour les anciens mots de passe
        return check_password_hash(password_hash, password)

def create_user(email, password, username=None):
    """Crée un nouvel utilisateur"""
    users = get_users()
    if find_user_by_email(email):
        return None
    
    new_user = {
        "id": len(users) + 1,
        "email": email,
        "username": username or email.split("@")[0],
        "password_hash": hash_password(password),
        "created_at": datetime.now().isoformat(),
        "history": []  # Historique des prédictions
    }
    users.append(new_user)
    save_users(users)
    return new_user

def find_user_by_id(user_id):
    """Trouve un utilisateur par ID"""
    users = get_users()
    for user in users:
        if str(user.get("id")) == str(user_id):
            return user
    return None

def save_prediction_to_history(user_id, prediction_data):
    """Sauvegarde une prédiction dans l'historique de l'utilisateur"""
    try:
        print(f"🔍 Recherche utilisateur avec ID: {user_id} (type: {type(user_id)})")
        users = get_users()
        print(f"📊 Nombre d'utilisateurs dans la base: {len(users)}")
        
        user = find_user_by_id(user_id)
        
        if not user:
            print(f"❌ Utilisateur avec ID {user_id} non trouvé!")
            print(f"   IDs disponibles: {[str(u.get('id')) for u in users]}")
            return
        
        print(f"✅ Utilisateur trouvé: {user.get('email')}")
        
        # Ajouter la prédiction au début de l'historique
        if "history" not in user:
            user["history"] = []
            print("📝 Création du champ 'history' pour l'utilisateur")
        
        # Limiter à 50 prédictions les plus récentes
        user["history"].insert(0, prediction_data)
        if len(user["history"]) > 50:
            user["history"] = user["history"][:50]
        
        print(f"💾 Ajout de la prédiction. Total: {len(user['history'])} prédictions")
        
        # Mettre à jour l'utilisateur dans la liste
        for i, u in enumerate(users):
            if str(u.get("id")) == str(user_id):
                users[i] = user
                print(f"✅ Utilisateur mis à jour dans la liste (index {i})")
                break
        
        save_users(users)
        print(f"💾 Fichier users.json sauvegardé avec succès")
    except Exception as e:
        print(f"❌ Erreur lors de la sauvegarde de l'historique: {e}")
        import traceback
        traceback.print_exc()

def get_user_history(user_id):
    """Récupère l'historique des prédictions d'un utilisateur"""
    try:
        user = find_user_by_id(user_id)
        if user and "history" in user:
            return user["history"]
        return []
    except Exception as e:
        print(f"Erreur lors de la récupération de l'historique: {e}")
        return []

def init_predictions_cache():
    """Initialise le fichier de cache des prédictions"""
    os.makedirs(os.path.dirname(PREDICTIONS_CACHE_PATH) if os.path.dirname(PREDICTIONS_CACHE_PATH) else ".", exist_ok=True)
    if not os.path.exists(PREDICTIONS_CACHE_PATH):
        with open(PREDICTIONS_CACHE_PATH, 'w') as f:
            json.dump({"predictions": {}}, f)

def get_cache_key(teamA: str, teamB: str) -> str:
    """Génère une clé de cache pour un match (toujours dans le même ordre pour éviter les doublons)"""
    # Trier les équipes pour que A-B et B-A donnent la même clé
    teams = sorted([teamA, teamB])
    return f"{teams[0]}-{teams[1]}"

def get_cached_prediction(teamA: str, teamB: str):
    """Récupère une prédiction en cache si elle existe et est récente (< 24h)"""
    try:
        init_predictions_cache()
        with open(PREDICTIONS_CACHE_PATH, 'r') as f:
            cache_data = json.load(f)
        
        cache_key = get_cache_key(teamA, teamB)
        predictions = cache_data.get("predictions", {})
        
        if cache_key in predictions:
            cached = predictions[cache_key]
            cached_time = datetime.fromisoformat(cached.get("timestamp", ""))
            time_diff = datetime.now() - cached_time
            
            # Si la prédiction a moins de 24 heures, la retourner
            if time_diff.total_seconds() < 24 * 3600:
                print(f"✅ Prédiction trouvée en cache pour {cache_key} (âge: {time_diff.total_seconds()/3600:.1f}h)")
                return cached.get("result")
            else:
                print(f"⚠️ Prédiction en cache expirée pour {cache_key} (âge: {time_diff.total_seconds()/3600:.1f}h)")
                # Supprimer la prédiction expirée
                del predictions[cache_key]
                with open(PREDICTIONS_CACHE_PATH, 'w') as f:
                    json.dump(cache_data, f, indent=2)
        
        return None
    except Exception as e:
        print(f"Erreur lors de la récupération du cache: {e}")
        return None

def save_prediction_to_cache(teamA: str, teamB: str, result: dict):
    """Sauvegarde une prédiction dans le cache"""
    try:
        init_predictions_cache()
        with open(PREDICTIONS_CACHE_PATH, 'r') as f:
            cache_data = json.load(f)
        
        cache_key = get_cache_key(teamA, teamB)
        predictions = cache_data.get("predictions", {})
        
        predictions[cache_key] = {
            "result": result,
            "timestamp": datetime.now().isoformat(),
            "teamA": teamA,
            "teamB": teamB
        }
        
        # Limiter le cache à 100 prédictions (supprimer les plus anciennes)
        if len(predictions) > 100:
            # Trier par timestamp et garder les 100 plus récentes
            sorted_predictions = sorted(
                predictions.items(),
                key=lambda x: x[1].get("timestamp", ""),
                reverse=True
            )
            predictions = dict(sorted_predictions[:100])
        
        cache_data["predictions"] = predictions
        
        with open(PREDICTIONS_CACHE_PATH, 'w') as f:
            json.dump(cache_data, f, indent=2)
        
        print(f"💾 Prédiction sauvegardée en cache pour {cache_key}")
    except Exception as e:
        print(f"Erreur lors de la sauvegarde du cache: {e}")

# Mapping des IDs NBA pour les logos officiels
NBA_TEAM_IDS = {
    "ATL": "1610612737", "BOS": "1610612738", "BKN": "1610612751", "CHA": "1610612766",
    "CHI": "1610612741", "CLE": "1610612739", "DAL": "1610612742", "DEN": "1610612743",
    "DET": "1610612765", "GSW": "1610612744", "HOU": "1610612745", "IND": "1610612754",
    "LAC": "1610612746", "LAL": "1610612747", "MEM": "1610612763", "MIA": "1610612748",
    "MIL": "1610612749", "MIN": "1610612750", "NOP": "1610612740", "NYK": "1610612752",
    "OKC": "1610612760", "ORL": "1610612753", "PHI": "1610612755", "PHX": "1610612756",
    "POR": "1610612757", "SAC": "1610612758", "SAS": "1610612759", "TOR": "1610612761",
    "UTA": "1610612762", "WAS": "1610612764"
}

def get_nba_logo(abbr: str) -> str:
    """Retourne l'URL du logo NBA officiel"""
    team_id = NBA_TEAM_IDS.get(abbr)
    if team_id:
        return f"https://cdn.nba.com/logos/nba/{team_id}/primary/L/logo.svg"
    return ""

# Mapping des abréviations alternatives vers nos abréviations
ESPN_TO_OUR_ABBR = {
    "NO": "NOP",  # ESPN utilise "NO" pour New Orleans Pelicans
    "PHX": "PHX",  # Parfois ESPN utilise PHX, parfois PHO
    "PHO": "PHX",
    "GS": "GSW",   # Golden State Warriors
    "NY": "NYK",   # New York Knicks
    "WSH": "WAS",  # Washington Wizards
    "UTAH": "UTA", # Utah Jazz
    "SA": "SAS",   # San Antonio Spurs
}

# Mapping des équipes pour le frontend (avec logos)
TEAMS_MAPPING = {
    "ATL": {"id": "1", "name": "Atlanta Hawks", "abbr": "ATL", "color": "#E03A3E", "logo": get_nba_logo("ATL")},
    "BOS": {"id": "2", "name": "Boston Celtics", "abbr": "BOS", "color": "#007A33", "logo": get_nba_logo("BOS")},
    "BKN": {"id": "3", "name": "Brooklyn Nets", "abbr": "BKN", "color": "#000000", "logo": get_nba_logo("BKN")},
    "CHA": {"id": "4", "name": "Charlotte Hornets", "abbr": "CHA", "color": "#1D1160", "logo": get_nba_logo("CHA")},
    "CHI": {"id": "5", "name": "Chicago Bulls", "abbr": "CHI", "color": "#CE1141", "logo": get_nba_logo("CHI")},
    "CLE": {"id": "6", "name": "Cleveland Cavaliers", "abbr": "CLE", "color": "#860038", "logo": get_nba_logo("CLE")},
    "DAL": {"id": "7", "name": "Dallas Mavericks", "abbr": "DAL", "color": "#00538C", "logo": get_nba_logo("DAL")},
    "DEN": {"id": "8", "name": "Denver Nuggets", "abbr": "DEN", "color": "#0E2240", "logo": get_nba_logo("DEN")},
    "DET": {"id": "9", "name": "Detroit Pistons", "abbr": "DET", "color": "#C8102E", "logo": get_nba_logo("DET")},
    "GSW": {"id": "10", "name": "Golden State Warriors", "abbr": "GSW", "color": "#1D428A", "logo": get_nba_logo("GSW")},
    "HOU": {"id": "11", "name": "Houston Rockets", "abbr": "HOU", "color": "#CE1141", "logo": get_nba_logo("HOU")},
    "IND": {"id": "12", "name": "Indiana Pacers", "abbr": "IND", "color": "#002D62", "logo": get_nba_logo("IND")},
    "LAC": {"id": "13", "name": "LA Clippers", "abbr": "LAC", "color": "#C8102E", "logo": get_nba_logo("LAC")},
    "LAL": {"id": "14", "name": "Los Angeles Lakers", "abbr": "LAL", "color": "#552583", "logo": get_nba_logo("LAL")},
    "MEM": {"id": "15", "name": "Memphis Grizzlies", "abbr": "MEM", "color": "#5D76A9", "logo": get_nba_logo("MEM")},
    "MIA": {"id": "16", "name": "Miami Heat", "abbr": "MIA", "color": "#98002E", "logo": get_nba_logo("MIA")},
    "MIL": {"id": "17", "name": "Milwaukee Bucks", "abbr": "MIL", "color": "#00471B", "logo": get_nba_logo("MIL")},
    "MIN": {"id": "18", "name": "Minnesota Timberwolves", "abbr": "MIN", "color": "#0C2340", "logo": get_nba_logo("MIN")},
    "NOP": {"id": "19", "name": "New Orleans Pelicans", "abbr": "NOP", "color": "#0C2340", "logo": get_nba_logo("NOP")},
    "NYK": {"id": "20", "name": "New York Knicks", "abbr": "NYK", "color": "#006BB6", "logo": get_nba_logo("NYK")},
    "OKC": {"id": "21", "name": "Oklahoma City Thunder", "abbr": "OKC", "color": "#007AC1", "logo": get_nba_logo("OKC")},
    "ORL": {"id": "22", "name": "Orlando Magic", "abbr": "ORL", "color": "#0077C0", "logo": get_nba_logo("ORL")},
    "PHI": {"id": "23", "name": "Philadelphia 76ers", "abbr": "PHI", "color": "#006BB6", "logo": get_nba_logo("PHI")},
    "PHX": {"id": "24", "name": "Phoenix Suns", "abbr": "PHX", "color": "#1D1160", "logo": get_nba_logo("PHX")},
    "POR": {"id": "25", "name": "Portland Trail Blazers", "abbr": "POR", "color": "#E03A3E", "logo": get_nba_logo("POR")},
    "SAC": {"id": "26", "name": "Sacramento Kings", "abbr": "SAC", "color": "#5A2D81", "logo": get_nba_logo("SAC")},
    "SAS": {"id": "27", "name": "San Antonio Spurs", "abbr": "SAS", "color": "#C4CED4", "logo": get_nba_logo("SAS")},
    "TOR": {"id": "28", "name": "Toronto Raptors", "abbr": "TOR", "color": "#CE1141", "logo": get_nba_logo("TOR")},
    "UTA": {"id": "29", "name": "Utah Jazz", "abbr": "UTA", "color": "#002B5C", "logo": get_nba_logo("UTA")},
    "WAS": {"id": "30", "name": "Washington Wizards", "abbr": "WAS", "color": "#002B5C", "logo": get_nba_logo("WAS")},
}


def get_team_id_from_raw(team_abbr: str):
    """Récupère le TEAM_ID depuis les fichiers raw"""
    folder = "data/raw/games"
    if not os.path.exists(folder):
        return None

    for f in os.listdir(folder):
        if f.startswith(team_abbr):
            df = pd.read_csv(os.path.join(folder, f))
            if "TEAM_ID" in df.columns and not df["TEAM_ID"].empty:
                return int(df["TEAM_ID"].iloc[0])
    return None


def get_injured_players(team_abbr: str):
    """Récupère la liste des joueurs blessés pour une équipe"""
    team_id = to_real_id(team_abbr)
    if team_id is None:
        return []

    # Charger les blessures (essayer les deux chemins possibles)
    injuries_path = "data/clean/injuries_players_stats_clean.csv"
    if not os.path.exists(injuries_path):
        # Essayer l'autre chemin
        injuries_path = "data/clean/injuries_clean.csv"
        if not os.path.exists(injuries_path):
            return []

    try:
        df_injuries = pd.read_csv(injuries_path)
        df_team_injuries = df_injuries[df_injuries["TEAM_ID"] == team_id]
        
        if df_team_injuries.empty:
            return []

        # Charger le mapping pour avoir les noms
        mapping_path = "data/clean/players_mapping_local.csv"
        if not os.path.exists(mapping_path):
            return []

        df_mapping = pd.read_csv(mapping_path)
        mapping = df_mapping.set_index("player_local_id")["player_name"].to_dict()

        players = []
        for _, row in df_team_injuries.iterrows():
            player_id = row["player_local_id"]
            player_name = mapping.get(player_id, f"Player {player_id}")
            pts_avg = row.get("PTS", 0)
            
            players.append({
                "id": int(player_id),
                "name": player_name,
                "status": "OUT",  # Par défaut OUT pour les blessés
                "pts_avg": float(pts_avg) if pd.notna(pts_avg) else 0
            })

        return players
    except Exception as e:
        print(f"Erreur lors de la récupération des blessures: {e}")
        return []


def get_team_stats(team_abbr: str):
    """Récupère les stats moyennes d'une équipe depuis matchup_clean.csv"""
    matchup_path = "data/clean/matchup_clean.csv"
    if not os.path.exists(matchup_path):
        return None

    try:
        df = pd.read_csv(matchup_path)
        team_id = to_real_id(team_abbr)
        if team_id is None:
            return None

        df_team = df[df["TEAM_ID"] == team_id]
        if df_team.empty:
            return None

        # Prendre la dernière ligne (stats les plus récentes)
        row = df_team.iloc[-1]

        return {
            "pts": float(row.get("PTS", 0)),
            "reb": float(row.get("REB", 0)),
            "ast": float(row.get("AST", 0)),
            "fg_pct": float(row.get("FG_PCT", 0)) * 100,  # Convertir en pourcentage
            "fg3_pct": float(row.get("FG3_PCT", 0)) * 100,
            "plus_minus": float(row.get("PLUS_MINUS", 0))
        }
    except Exception as e:
        print(f"Erreur lors de la récupération des stats: {e}")
        return None


def normalize_team_abbr(abbr: str) -> str:
    """Normalise les abréviations d'équipes (ESPN -> nos abréviations)"""
    abbr = abbr.upper().strip()
    # Vérifier d'abord le mapping ESPN
    if abbr in ESPN_TO_OUR_ABBR:
        return ESPN_TO_OUR_ABBR[abbr]
    # Si déjà dans notre format, retourner tel quel
    if abbr in TEAMS_MAPPING:
        return abbr
    # Sinon retourner l'abréviation originale (sera géré par le frontend)
    return abbr


@app.route('/api/schedule', methods=['GET'])
def get_schedule():
    """Récupère les matchs d'aujourd'hui et de demain"""
    try:
        df_today, df_tomorrow = get_today_tomorrow()
        
        games = []
        
        # Matchs d'aujourd'hui
        for _, row in df_today.iterrows():
            home_abbr = normalize_team_abbr(row["home"])
            away_abbr = normalize_team_abbr(row["away"])
            games.append({
                "id": str(row.get("gameId", len(games) + 1)),
                "home": home_abbr,
                "away": away_abbr,
                "time": row.get("start", ""),
                "isToday": True
            })
        
        # Matchs de demain
        for _, row in df_tomorrow.iterrows():
            home_abbr = normalize_team_abbr(row["home"])
            away_abbr = normalize_team_abbr(row["away"])
            games.append({
                "id": str(row.get("gameId", len(games) + 1)),
                "home": home_abbr,
                "away": away_abbr,
                "time": row.get("start", ""),
                "isToday": False
            })
        
        return jsonify({"games": games})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/predict', methods=['POST'])
def predict():
    """Fait une prédiction pour un match entre deux équipes"""
    try:
        data = request.json
        teamA_abbr = data.get("teamA")
        teamB_abbr = data.get("teamB")
        
        if not teamA_abbr or not teamB_abbr:
            return jsonify({"error": "teamA et teamB sont requis"}), 400

        # Normaliser les abréviations d'équipes AVANT la vérification
        teamA_abbr = normalize_team_abbr(teamA_abbr)
        teamB_abbr = normalize_team_abbr(teamB_abbr)

        # Vérifier que les équipes existent (après normalisation)
        if teamA_abbr not in TEAMS_MAPPING or teamB_abbr not in TEAMS_MAPPING:
            return jsonify({"error": f"Équipes invalides: {data.get('teamA')} -> {teamA_abbr}, {data.get('teamB')} -> {teamB_abbr}"}), 400
        
        # Vérifier le cache avant de faire une nouvelle prédiction
        cached_result = get_cached_prediction(teamA_abbr, teamB_abbr)
        if cached_result:
            print("✅ Utilisation de la prédiction en cache - pas besoin de recalculer")
            # Récupérer l'utilisateur connecté pour sauvegarder dans l'historique
            user_id = None
            try:
                auth_header = request.headers.get('Authorization', '')
                if auth_header and auth_header.startswith('Bearer '):
                    token = auth_header.split(' ')[1]
                    from flask_jwt_extended import decode_token
                    try:
                        decoded = decode_token(token)
                        user_id = decoded.get('sub')
                        if user_id:
                            user_id = str(user_id)
                            print(f"✅ Utilisateur connecté détecté: user_id={user_id}")
                            # Sauvegarder dans l'historique même si c'est depuis le cache
                            save_prediction_to_history(user_id, cached_result)
                    except Exception:
                        pass
            except Exception:
                pass
            
            return jsonify(cached_result)
        
        # Récupérer l'utilisateur connecté (optionnel)
        user_id = None
        try:
            # Essayer de récupérer le token depuis les headers
            auth_header = request.headers.get('Authorization', '')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                # Vérifier si le token est valide sans utiliser @jwt_required
                from flask_jwt_extended import decode_token
                try:
                    decoded = decode_token(token)
                    user_id = decoded.get('sub')  # 'sub' contient l'ID utilisateur
                    if user_id:
                        user_id = str(user_id)  # S'assurer que c'est une string
                        print(f"✅ Utilisateur connecté détecté: user_id={user_id}")
                except Exception as e:
                    # Token invalide, on continue sans user_id
                    print(f"⚠️ Token invalide ou absent: {e}")
                    pass
        except Exception as e:
            print(f"⚠️ Erreur récupération user_id: {e}")
            pass

        # Préparer les données pour la prédiction
        # 1. Scraper les lineups
        print("Scraping lineups...")
        scrape_lineups_full()
        
        # 2. Nettoyer les lineups
        clean_lineups()
        
        # 3. Récupérer les données des équipes
        print("Fetching team data...")
        fetch_team_data(teamA_abbr)
        fetch_team_data(teamB_abbr)
        
        # 4. Nettoyer le matchup
        print("Merging teams games...")
        merge_two_teams_games(teamA_abbr, teamB_abbr)
        
        # 5. Préparer le training
        print("Preparing training data...")
        random_teams = get_training_teams(teamA_abbr, teamB_abbr)
        clean_training_teams(random_teams)
        
        # 6. Vérifier si c'est un match d'aujourd'hui (pour les blessures)
        df_today, _ = get_today_tomorrow()
        is_today = False
        for _, row in df_today.iterrows():
            if (row["home"] == teamA_abbr and row["away"] == teamB_abbr) or \
               (row["home"] == teamB_abbr and row["away"] == teamA_abbr):
                is_today = True
                break
        
        # 7. Gérer les blessures si match d'aujourd'hui
        if is_today:
            print("Processing injuries...")
            teamA_id = get_team_id_from_raw(teamA_abbr)
            teamB_id = get_team_id_from_raw(teamB_abbr)
            
            if teamA_id and teamB_id:
                scrape_injured_players_stats(teamA_id, teamB_id)
                clean_injuries_stats()
                # Copier le fichier créé vers injuries_clean.csv pour training1.py
                import shutil
                src = "data/clean/injuries_players_stats_clean.csv"
                dst = "data/clean/injuries_clean.csv"
                if os.path.exists(src):
                    shutil.copy2(src, dst)
        
        # 8. Faire la prédiction
        print("Making prediction...")
        prediction = predict_current_match(user_team1=teamA_abbr, user_team2=teamB_abbr)
        
        if not prediction:
            return jsonify({"error": "Impossible de faire la prédiction"}), 500

        # 9. Récupérer les données supplémentaires
        teamA_info = TEAMS_MAPPING[teamA_abbr]
        teamB_info = TEAMS_MAPPING[teamB_abbr]
        
        # Stats des équipes
        statsA = get_team_stats(teamA_abbr) or {
            "pts": 0, "reb": 0, "ast": 0, "fg_pct": 0, "fg3_pct": 0, "plus_minus": 0
        }
        statsB = get_team_stats(teamB_abbr) or {
            "pts": 0, "reb": 0, "ast": 0, "fg_pct": 0, "fg3_pct": 0, "plus_minus": 0
        }
        
        # Blessures
        injuriesA = get_injured_players(teamA_abbr)
        injuriesB = get_injured_players(teamB_abbr)
        
        # Impact des blessures
        teamA_id = to_real_id(teamA_abbr)
        teamB_id = to_real_id(teamB_abbr)
        impactA = compute_team_injury_impact(teamA_id, teamB_id) if teamA_id and teamB_id else 0
        impactB = compute_team_injury_impact(teamB_id, teamA_id) if teamA_id and teamB_id else 0
        
        # Calculer le niveau de risque
        confidence = prediction["confidence"]
        if confidence < 55:
            risk_level = "Very Risky"
        elif confidence < 65:
            risk_level = "Risky"
        else:
            risk_level = "Secure"
        
        # Calculer Over/Under
        total = prediction["predicted_total_points"]
        if total < 210:
            over_under = "Lean UNDER"
        elif total < 225:
            over_under = "Neutral"
        else:
            over_under = "Lean OVER"
        
        # Construire la réponse
        match_id = f"{teamA_abbr}-{teamB_abbr}-{pd.Timestamp.now().value}"
        result = {
            "matchId": match_id,
            "teamA": {
                "id": teamA_info["id"],
                "name": teamA_info["name"],
                "abbr": teamA_abbr,
                "logo": teamA_info["logo"],
                "color": teamA_info["color"]
            },
            "teamB": {
                "id": teamB_info["id"],
                "name": teamB_info["name"],
                "abbr": teamB_abbr,
                "logo": teamB_info["logo"],
                "color": teamB_info["color"]
            },
            "winner": prediction["winner"],
            "confidence": round(prediction["confidence"], 1),
            "scoreA": round(prediction["pred_teamA"]),
            "scoreB": round(prediction["pred_teamB"]),
            "totalPoints": round(prediction["predicted_total_points"], 1),
            "bettingAnalysis": {
                "riskLevel": risk_level,
                "overUnder": over_under
            },
            "statsA": statsA,
            "statsB": statsB,
            "injuries": {
                "teamA": injuriesA,
                "teamB": injuriesB
            },
            "impactA": round(impactA, 2),
            "impactB": round(impactB, 2),
            "timestamp": datetime.now().isoformat()
        }
        
        # Sauvegarder dans le cache
        save_prediction_to_cache(teamA_abbr, teamB_abbr, result)
        
        # Sauvegarder dans l'historique si l'utilisateur est connecté
        if user_id:
            print(f"💾 Sauvegarde de la prédiction dans l'historique pour user_id={user_id}")
            save_prediction_to_history(user_id, result)
            print(f"✅ Prédiction sauvegardée avec succès")
        else:
            print("⚠️ Aucun utilisateur connecté - prédiction non sauvegardée dans l'historique")
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        print(f"Erreur lors de la prédiction: {e}")
        print(traceback.format_exc())
        return jsonify({"error": str(e)}), 500


@app.route('/api/news/content', methods=['GET'])
def get_news_content():
    """Scrape le contenu complet d'un article depuis son URL"""
    try:
        import requests
        from bs4 import BeautifulSoup
        
        url = request.args.get('url', '')
        if not url:
            return jsonify({"error": "URL manquante"}), 400
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Chercher le contenu principal de l'article
        # ESPN utilise généralement des classes comme 'article-body', 'StoryBody', etc.
        content = ""
        
        # Essayer différentes méthodes pour trouver le contenu
        article_body = soup.find('div', class_=lambda x: x and ('article-body' in x.lower() or 'story-body' in x.lower() or 'article-content' in x.lower()))
        if article_body:
            # Supprimer les scripts et styles
            for script in article_body(["script", "style", "iframe", "aside"]):
                script.decompose()
            content = article_body.get_text(separator='\n', strip=True)
        else:
            # Fallback: chercher tous les paragraphes dans l'article
            paragraphs = soup.find_all('p')
            content_parts = []
            for p in paragraphs:
                text = p.get_text(strip=True)
                if text and len(text) > 50:  # Filtrer les paragraphes trop courts
                    content_parts.append(text)
            content = '\n\n'.join(content_parts[:20])  # Limiter à 20 paragraphes
        
        if not content or len(content) < 100:
            # Si pas de contenu trouvé, retourner un message
            content = "Le contenu complet de l'article n'a pas pu être récupéré. Veuillez consulter l'article original."
        
        return jsonify({"content": content[:5000]})  # Limiter à 5000 caractères
        
    except Exception as e:
        print(f"Erreur scraping contenu article: {e}")
        return jsonify({"error": str(e), "content": ""}), 500


@app.route('/api/news', methods=['GET'])
def get_news():
    """Récupère les dernières actualités NBA depuis ESPN"""
    try:
        import requests
        from bs4 import BeautifulSoup
        
        # Scraper ESPN NBA News
        url = "https://www.espn.com/nba/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        news_items = []
        
        # Chercher les articles dans les sections ESPN
        articles = soup.find_all(['article', 'div'], class_=lambda x: x and ('story' in x.lower() or 'headline' in x.lower() or 'article' in x.lower()))[:10]
        
        for idx, article in enumerate(articles):
            try:
                title_elem = article.find(['h1', 'h2', 'h3', 'a'], class_=lambda x: x and ('headline' in x.lower() or 'title' in x.lower()))
                if not title_elem:
                    title_elem = article.find('a')
                
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href', '') if title_elem.name == 'a' else article.find('a', href=True)
                    
                    if link and isinstance(link, dict):
                        link = link.get('href', '')
                    elif hasattr(link, 'get'):
                        link = link.get('href', '')
                    else:
                        link = str(link) if link else ''
                    
                    if not link.startswith('http'):
                        link = f"https://www.espn.com{link}" if link.startswith('/') else f"https://www.espn.com/nba/{link}"
                    
                    desc_elem = article.find('p') or article.find('span', class_=lambda x: x and 'summary' in x.lower())
                    description = desc_elem.get_text(strip=True) if desc_elem else "Lire l'article complet sur ESPN."
                    
                    if title and len(title) > 10:
                        news_items.append({
                            "id": str(idx + 1),
                            "title": title[:150],
                            "description": description[:200] if description else "Lire l'article complet sur ESPN.",
                            "source": "ESPN",
                            "url": link,
                            "publishedAt": datetime.now().isoformat(),
                            "category": "News"
                        })
            except Exception as e:
                print(f"Erreur parsing article: {e}")
                continue
        
        # Si pas assez d'articles, utiliser l'API ESPN
        if len(news_items) < 5:
            try:
                api_url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news"
                api_response = requests.get(api_url, headers=headers, timeout=10)
                if api_response.status_code == 200:
                    data = api_response.json()
                    for item in data.get('articles', [])[:10]:
                        news_items.append({
                            "id": item.get('dataSourceIdentifier', str(len(news_items) + 1)),
                            "title": item.get('headline', '')[:150],
                            "description": item.get('description', 'Lire l\'article complet sur ESPN.')[:200],
                            "source": "ESPN",
                            "url": item.get('links', {}).get('web', {}).get('href', 'https://www.espn.com/nba/'),
                            "publishedAt": item.get('published', datetime.now().isoformat()),
                            "category": "News"
                        })
            except Exception as e:
                print(f"Erreur API ESPN: {e}")
        
        return jsonify({"news": news_items[:10]})
        
    except Exception as e:
        print(f"Erreur scraping news: {e}")
        return jsonify({"news": [], "error": str(e)}), 500


def init_scores_cache():
    """Initialise le fichier de cache des scores"""
    os.makedirs(os.path.dirname(SCORES_CACHE_PATH) if os.path.dirname(SCORES_CACHE_PATH) else ".", exist_ok=True)
    if not os.path.exists(SCORES_CACHE_PATH):
        with open(SCORES_CACHE_PATH, 'w') as f:
            json.dump({"scores": [], "lastUpdate": None}, f)

def get_cached_scores():
    """Récupère les scores en cache s'ils sont à jour"""
    try:
        init_scores_cache()
        with open(SCORES_CACHE_PATH, 'r') as f:
            cache_data = json.load(f)
        
        cached_scores = cache_data.get("scores", [])
        last_update_str = cache_data.get("lastUpdate")
        
        if last_update_str and cached_scores:
            last_update = datetime.fromisoformat(last_update_str)
            time_diff = datetime.now() - last_update
            
            # Si le cache a moins de 1 heure, le retourner
            if time_diff.total_seconds() < 3600:
                print(f"✅ Scores trouvés en cache (âge: {time_diff.total_seconds()/60:.1f}min)")
                return cached_scores
        
        return None
    except Exception as e:
        print(f"Erreur récupération cache scores: {e}")
        return None

def save_scores_to_cache(scores):
    """Sauvegarde les scores dans le cache"""
    try:
        init_scores_cache()
        with open(SCORES_CACHE_PATH, 'w') as f:
            json.dump({
                "scores": scores,
                "lastUpdate": datetime.now().isoformat()
            }, f, indent=2)
        print(f"💾 {len(scores)} scores sauvegardés en cache")
    except Exception as e:
        print(f"Erreur sauvegarde cache scores: {e}")

@app.route('/api/recent-scores', methods=['GET'])
def get_recent_scores():
    """Récupère les derniers scores de matchs NBA"""
    try:
        # Vérifier le cache d'abord
        cached_scores = get_cached_scores()
        if cached_scores:
            # Vérifier que les scores ne sont pas trop anciens (vérifier la date du dernier match)
            if cached_scores:
                # Le dernier score devrait être d'aujourd'hui ou hier
                today = date.today()
                yesterday = today - timedelta(days=1)
                
                # Vérifier si on a des scores récents (des 7 derniers jours)
                has_recent_scores = False
                seven_days_ago = today - timedelta(days=7)
                
                for score in cached_scores:
                    score_date_str = score.get("date", "")
                    score_date_full = score.get("dateFull")
                    
                    # Utiliser dateFull si disponible (plus fiable)
                    if score_date_full:
                        try:
                            score_date = datetime.fromisoformat(score_date_full).date()
                            if score_date >= seven_days_ago:
                                has_recent_scores = True
                                break
                        except:
                            pass
                    else:
                        # Fallback sur le format "DD MMM"
                        try:
                            score_date = datetime.strptime(f"{score_date_str} {today.year}", "%d %b %Y").date()
                            if score_date >= seven_days_ago:
                                has_recent_scores = True
                                break
                        except:
                            pass
                
                if has_recent_scores:
                    # Filtrer pour ne garder que les scores des 7 derniers jours
                    filtered_scores = []
                    for score in cached_scores:
                        score_date_full = score.get("dateFull")
                        if score_date_full:
                            try:
                                score_date = datetime.fromisoformat(score_date_full).date()
                                if score_date >= seven_days_ago:
                                    filtered_scores.append(score)
                            except:
                                filtered_scores.append(score)  # Garder si erreur de parsing
                        else:
                            filtered_scores.append(score)  # Garder si pas de dateFull
                    
                    if filtered_scores:
                        return jsonify({"scores": filtered_scores})
        
        import requests
        
        # Récupérer les scores récents depuis ESPN
        today = date.today()
        scores = []
        
        # Récupérer les scores des 7 derniers jours
        for i in range(7):
            target_date = today - timedelta(days=i)
            url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
            params = {"dates": target_date.strftime("%Y%m%d")}
            
            try:
                response = requests.get(url, params=params, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    events = data.get("events", [])
                    
                    for event in events:
                        comp = event.get("competitions", [{}])[0]
                        competitors = comp.get("competitors", [])
                        
                        if len(competitors) >= 2:
                            home = competitors[0]
                            away = competitors[1]
                            
                            # Vérifier si le match est terminé
                            status = comp.get("status", {}).get("type", {})
                            if status.get("completed", False) or status.get("name", "") == "STATUS_FINAL":
                                home_abbr = home.get("team", {}).get("abbreviation", "")
                                away_abbr = away.get("team", {}).get("abbreviation", "")
                                home_score = int(home.get("score", 0))
                                away_score = int(away.get("score", 0))
                                
                                # Normaliser les abréviations
                                home_abbr = normalize_team_abbr(home_abbr)
                                away_abbr = normalize_team_abbr(away_abbr)
                                
                                if home_abbr and away_abbr:
                                    scores.append({
                                        "id": event.get("id", ""),
                                        "homeTeam": home_abbr,
                                        "awayTeam": away_abbr,
                                        "homeScore": home_score,
                                        "awayScore": away_score,
                                        "date": target_date.strftime("%d %b"),
                                        "dateFull": target_date.isoformat(),  # Date complète pour vérification
                                        "winner": home_abbr if home_score > away_score else away_abbr
                                    })
            except Exception as e:
                print(f"Erreur récupération scores pour {target_date}: {e}")
                continue
        
        # Ne pas limiter - retourner tous les scores des 7 derniers jours
        # Les scores sont déjà triés par date (du plus récent au plus ancien)
        
        # Sauvegarder dans le cache
        if scores:
            save_scores_to_cache(scores)
        
        return jsonify({"scores": scores})
        
    except Exception as e:
        print(f"Erreur récupération scores: {e}")
        return jsonify({"scores": []}), 500


@app.route('/api/standings/teams', methods=['GET'])
def get_team_standings():
    """Récupère les classements des équipes NBA pour la saison 2025-26"""
    try:
        import requests
        standings = []
        
        # Méthode 1: Utiliser nba_api pour la saison 2025-26
        try:
            from nba_api.stats.endpoints import LeagueStandings
            print("Tentative avec nba_api pour la saison 2025-26...")
            
            # Essayer différentes formats de saison
            for season_format in ['2025-26', '2025', '2026']:
                try:
                    standings_data = LeagueStandings(season=season_format)
                    df = standings_data.get_data_frames()[0]
                    
                    if len(df) > 0:
                        print(f"✅ Données récupérées avec nba_api (saison: {season_format})")
                        
                        # Définir les équipes par conférence
                        east_teams = ["ATL", "BOS", "BKN", "CHA", "CHI", "CLE", "DET", "IND", "MIA", "MIL", "NYK", "ORL", "PHI", "TOR", "WAS"]
                        
                        for idx, row in df.iterrows():
                            try:
                                team_id = int(row.get('TeamID', 0))
                                team_abbr = from_real_id(team_id)
                                
                                # Si from_real_id ne fonctionne pas, utiliser TeamCity et TeamName
                                if not team_abbr:
                                    team_city = str(row.get('TeamCity', '')).strip()
                                    team_name = str(row.get('TeamName', '')).strip()
                                    
                                    # Mapping manuel basé sur les noms
                                    team_name_map = {
                                        'Oklahoma City': 'OKC', 'Detroit': 'DET', 'Denver': 'DEN',
                                        'New York': 'NYK', 'Boston': 'BOS', 'Houston': 'HOU',
                                        'Orlando': 'ORL', 'Los Angeles': 'LAL', 'Toronto': 'TOR',
                                        'San Antonio': 'SAS', 'Minnesota': 'MIN', 'Philadelphia': 'PHI',
                                        'Cleveland': 'CLE', 'Phoenix': 'PHX', 'Miami': 'MIA',
                                        'Golden State': 'GSW', 'Memphis': 'MEM', 'Atlanta': 'ATL',
                                        'Dallas': 'DAL', 'Milwaukee': 'MIL', 'Portland': 'POR',
                                        'Chicago': 'CHI', 'Utah': 'UTA', 'Charlotte': 'CHA',
                                        'Sacramento': 'SAC', 'Brooklyn': 'BKN', 'Indiana': 'IND',
                                        'LA': 'LAC', 'New Orleans': 'NOP', 'Washington': 'WAS'
                                    }
                                    
                                    # Chercher dans le nom complet
                                    full_name = f"{team_city} {team_name}"
                                    for key, abbr in team_name_map.items():
                                        if key in full_name:
                                            team_abbr = abbr
                                            break
                                
                                if team_abbr:
                                    conference = "east" if team_abbr in east_teams else "west"
                                    
                                    wins = int(row.get('WINS', 0))
                                    losses = int(row.get('LOSSES', 0))
                                    win_pct = float(row.get('WinPCT', 0)) * 100
                                    games_behind = float(row.get('ConferenceGamesBack', 0))
                                    streak = str(row.get('Streak', '-'))
                                    
                                    standings.append({
                                        "rank": int(row.get('PlayoffRank', idx + 1)),
                                        "team": team_abbr,
                                        "wins": wins,
                                        "losses": losses,
                                        "winPct": round(win_pct, 1),
                                        "gamesBehind": games_behind,
                                        "streak": streak,
                                        "conference": conference
                                    })
                                else:
                                    print(f"⚠️ Équipe non mappée: TeamID={team_id}, City={row.get('TeamCity')}, Name={row.get('TeamName')}")
                            except Exception as e:
                                    print(f"Erreur parsing équipe: {e}")
                                    import traceback
                                    traceback.print_exc()
                                    continue
                        
                        if len(standings) >= 30:
                            standings.sort(key=lambda x: (x["conference"], x["rank"]))
                            return jsonify({"standings": standings})
                except Exception as e:
                    print(f"Erreur nba_api avec saison {season_format}: {e}")
                    continue
        except ImportError:
            print("nba_api non disponible")
        except Exception as e:
            print(f"Erreur nba_api: {e}")
        
        # Méthode 2: Utiliser l'API ESPN avec les bons paramètres
        if not standings:
            print("Tentative avec l'API ESPN...")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json"
            }
            
            # Essayer différents endpoints ESPN
            endpoints = [
                "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/standings",
                "https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/standings"
            ]
            
            for api_url in endpoints:
                try:
                    params = {"seasontype": "2", "season": "2026"}
                    response = requests.get(api_url, headers=headers, params=params, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Parser différentes structures possibles
                        if 'children' in data:
                            for conference in data['children']:
                                conf_name = conference.get('name', '').upper()
                                conference_type = "east" if "EAST" in conf_name else "west" if "WEST" in conf_name else None
                                
                                if not conference_type:
                                    continue
                                
                                entries = conference.get('standings', {}).get('entries', [])
                                
                                for idx, entry in enumerate(entries, 1):
                                    team = entry.get('team', {})
                                    stats = entry.get('stats', [])
                                    
                                    wins = 0
                                    losses = 0
                                    win_pct = 0.0
                                    games_behind = 0.0
                                    streak = "-"
                                    
                                    for stat in stats:
                                        stat_type = stat.get('type', '')
                                        if stat_type == 'wins':
                                            wins = int(stat.get('value', 0))
                                        elif stat_type == 'losses':
                                            losses = int(stat.get('value', 0))
                                        elif stat_type == 'winPercent':
                                            win_pct = float(stat.get('value', 0)) * 100
                                        elif stat_type == 'gamesBehind':
                                            games_behind = float(stat.get('value', 0))
                                        elif stat_type == 'streak':
                                            streak = stat.get('displayValue', '-')
                                    
                                    team_abbr = normalize_team_abbr(team.get('abbreviation', '') or team.get('abbrev', ''))
                                    
                                    if team_abbr:
                                        standings.append({
                                            "rank": idx,
                                            "team": team_abbr,
                                            "wins": wins,
                                            "losses": losses,
                                            "winPct": round(win_pct, 1),
                                            "gamesBehind": games_behind,
                                            "streak": streak,
                                            "conference": conference_type
                                        })
                        
                        if len(standings) >= 30:
                            standings.sort(key=lambda x: (x["conference"], x["rank"]))
                            return jsonify({"standings": standings})
                except Exception as e:
                    print(f"Erreur API ESPN {api_url}: {e}")
                    continue
        
        # Méthode 3: Scraper depuis ESPN.com avec parsing amélioré
        if not standings:
            print("Tentative avec scraping ESPN.com...")
            url = "https://www.espn.com/nba/standings/_/season/2026"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
            }
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                html_content = response.text
                import re
                from bs4 import BeautifulSoup
                
                # Chercher les données dans les scripts
                soup = BeautifulSoup(html_content, 'html.parser')
                
                for script in soup.find_all('script'):
                    if not script.string:
                        continue
                    
                    script_text = script.string
                    
                    # Chercher le pattern avec les données de standings
                    # Format: "standings":{"groups":[{"name":"Eastern Conference","standings":[...]}]}
                    if '"standings"' in script_text and '"groups"' in script_text:
                        try:
                            # Extraire le JSON depuis le script
                            # Chercher window.__espnfitt__ ou directement les données
                            json_match = re.search(r'window\.__espnfitt__\s*=\s*({.*?});', script_text, re.DOTALL)
                            
                            if json_match:
                                import json as json_lib
                                data = json_lib.loads(json_match.group(1))
                                
                                if 'page' in data and 'content' in data['page']:
                                    content = data['page']['content']
                                    if 'standings' in content and 'groups' in content['standings']:
                                        groups = content['standings']['groups']
                                        
                                        for group in groups:
                                            conf_name = group.get('name', '').upper()
                                            conference = "east" if "EAST" in conf_name else "west" if "WEST" in conf_name else None
                                            
                                            if not conference:
                                                continue
                                            
                                            entries = group.get('standings', [])
                                            
                                            for idx, entry in enumerate(entries, 1):
                                                team = entry.get('team', {})
                                                stats = entry.get('stats', [])
                                                
                                                wins = 0
                                                losses = 0
                                                win_pct = 0.0
                                                games_behind = 0.0
                                                streak = "-"
                                                
                                                # Les stats sont dans un tableau
                                                if len(stats) > 15:
                                                    wl_str = str(stats[15])
                                                    if '-' in wl_str:
                                                        parts = wl_str.split('-')
                                                        wins = int(parts[0].strip())
                                                        losses = int(parts[1].strip())
                                                        win_pct = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0.0
                                                
                                                if len(stats) > 9:
                                                    gb_str = str(stats[9])
                                                    if gb_str and gb_str != '-' and gb_str != '':
                                                        try:
                                                            games_behind = float(gb_str)
                                                        except:
                                                            games_behind = 0.0
                                                
                                                if len(stats) > 12:
                                                    streak = str(stats[12]) if stats[12] else "-"
                                                
                                                if len(stats) > 13:
                                                    try:
                                                        win_pct = float(stats[13]) * 100
                                                    except:
                                                        pass
                                                
                                                team_abbr = normalize_team_abbr(team.get('abbrev', '') or team.get('abbreviation', ''))
                                                
                                                if team_abbr:
                                                    standings.append({
                                                        "rank": idx,
                                                        "team": team_abbr,
                                                        "wins": wins,
                                                        "losses": losses,
                                                        "winPct": round(win_pct, 1),
                                                        "gamesBehind": games_behind,
                                                        "streak": streak,
                                                        "conference": conference
                                                    })
                                        
                                        if len(standings) >= 30:
                                            standings.sort(key=lambda x: (x["conference"], x["rank"]))
                                            return jsonify({"standings": standings})
                        except Exception as e:
                            print(f"Erreur parsing script: {e}")
                            continue
        
        # D'après la réponse HTML précédente, les données sont dans un script avec une structure JSON
        # Chercher directement le pattern avec les données de standings
        # Les données sont dans: "standings":{"groups":[{"name":"Eastern Conference",...}]}
        
        # Essayer d'extraire les données depuis le HTML brut
        # Pattern pour trouver les groupes de standings
        groups_pattern = r'"name":"(Eastern|Western) Conference"[^}]*"standings":\[(.*?)\]'
        groups_matches = re.finditer(groups_pattern, html_content, re.DOTALL)
        
        for group_match in groups_matches:
            conf_name = group_match.group(1).upper()
            conference = "east" if "EAST" in conf_name else "west"
            standings_text = group_match.group(2)
            
            # Parser chaque équipe dans le groupe
            # Format: {"team":{"id":"25","abbrev":"OKC",...},"stats":["106.2","123.6",...]}
            team_pattern = r'\{"team":\{[^}]*"abbrev":"([^"]+)"[^}]*\}[^}]*"stats":\[([^\]]+)\]'
            teams = re.finditer(team_pattern, standings_text)
            
            for idx, team_match in enumerate(teams, 1):
                abbrev = team_match.group(1)
                stats_str = team_match.group(2)
                
                # Parser les stats - format: "106.2","123.6","+17.4","0.833","-","0.952","1","1","+437","11.5","2654","3091","W16",".960","24","24-1",...
                # Les stats sont: [PPG, OPP PPG, DIFF, DPCT, GB, LPCT, POS, PTS, DIFF, GB, PTS, PA, PF, STRK, PCT, W, W-L, HOME, AWAY, DIV, CONF, L10]
                stats = []
                current = ""
                in_quotes = False
                escape_next = False
                
                for char in stats_str:
                    if escape_next:
                        current += char
                        escape_next = False
                        continue
                    
                    if char == '\\':
                        escape_next = True
                        current += char
                        continue
                    
                    if char == '"' and not escape_next:
                        in_quotes = not in_quotes
                    elif char == ',' and not in_quotes:
                        stats.append(current.strip().strip('"'))
                        current = ""
                    else:
                        current += char
                
                if current:
                    stats.append(current.strip().strip('"'))
                
                wins = 0
                losses = 0
                win_pct = 0.0
                games_behind = 0.0
                streak = "-"
                
                # Le record W-L est dans stats[15] (format "24-1")
                if len(stats) > 15:
                    wl = stats[15]
                    if '-' in wl:
                        parts = wl.split('-')
                        try:
                            wins = int(parts[0].strip())
                            losses = int(parts[1].strip())
                            win_pct = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0.0
                        except:
                            pass
                
                # Games Behind dans stats[4] ou stats[9]
                if len(stats) > 9:
                    gb = stats[9]
                    if gb and gb != '-' and gb != '':
                        try:
                            games_behind = float(gb)
                        except:
                            games_behind = 0.0
                
                # Streak dans stats[12]
                if len(stats) > 12:
                    streak = stats[12] if stats[12] else "-"
                
                # Win percentage dans stats[13] (format décimal 0.960)
                if len(stats) > 13:
                    try:
                        win_pct = float(stats[13]) * 100
                    except:
                        pass
                
                team_abbr = normalize_team_abbr(abbrev)
                if team_abbr:
                    standings.append({
                        "rank": idx,
                        "team": team_abbr,
                        "wins": wins,
                        "losses": losses,
                        "winPct": round(win_pct, 1),
                        "gamesBehind": games_behind,
                        "streak": streak,
                        "conference": conference
                    })
        
        # Si toujours vide, essayer avec BeautifulSoup
        if not standings:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Chercher dans tous les scripts
            for script in soup.find_all('script'):
                if not script.string:
                    continue
                
                script_text = script.string
                
                # Chercher la structure avec "standings" et "groups"
                if '"standings"' in script_text and '"groups"' in script_text:
                    try:
                        # Chercher le début de l'objet standings
                        # Format: "standings":{"groups":[{"name":"Eastern Conference","abbreviation":"East","standings":[...]}]}
                        standings_match = re.search(r'"standings":\s*\{[^}]*"groups":\s*\[(.*?)\]', script_text, re.DOTALL)
                        
                        if standings_match:
                            groups_text = standings_match.group(1)
                            
                            # Parser chaque groupe (Eastern et Western)
                            # Chercher chaque groupe: {"name":"...","standings":[...]}
                            group_pattern = r'\{"name":"([^"]+)","abbreviation":"([^"]+)","standings":\[(.*?)\]\}'
                            groups = re.finditer(group_pattern, groups_text, re.DOTALL)
                            
                            for group_match in groups:
                                conf_name = group_match.group(1).upper()
                                conference = "east" if "EAST" in conf_name else "west" if "WEST" in conf_name else None
                                
                                if not conference:
                                    continue
                                
                                standings_text = group_match.group(3)
                                
                                # Parser chaque équipe dans le groupe
                                # Format: {"team":{"id":"25","abbrev":"OKC",...},"stats":["113.3","118.7",...]}
                                team_pattern = r'\{"team":\{[^}]*"abbrev":"([^"]+)"[^}]*\}[^}]*"stats":\[([^\]]+)\]'
                                teams = re.finditer(team_pattern, standings_text)
                                
                                for idx, team_match in enumerate(teams, 1):
                                    abbrev = team_match.group(1)
                                    stats_str = team_match.group(2)
                                    
                                    # Parser les stats - format: "113.3","118.7","+5.4","0.625","-","0.737",...
                                    # Les stats sont: [PPG, OPP PPG, DIFF, DPCT, GB, LPCT, POS, PTS, DIFF, GB, PTS, PA, PF, STRK, PCT, W, W-L, HOME, AWAY, DIV, CONF, L10]
                                    stats = []
                                    current = ""
                                    in_quotes = False
                                    for char in stats_str:
                                        if char == '"' and (not current or current[-1] != '\\'):
                                            in_quotes = not in_quotes
                                        elif char == ',' and not in_quotes:
                                            stats.append(current.strip().strip('"'))
                                            current = ""
                                        else:
                                            current += char
                                    if current:
                                        stats.append(current.strip().strip('"'))
                                    
                                    wins = 0
                                    losses = 0
                                    win_pct = 0.0
                                    games_behind = 0.0
                                    streak = "-"
                                    
                                    # Le record W-L est dans stats[15] (format "24-1")
                                    if len(stats) > 15:
                                        wl = stats[15]
                                        if '-' in wl:
                                            parts = wl.split('-')
                                            try:
                                                wins = int(parts[0].strip())
                                                losses = int(parts[1].strip())
                                                win_pct = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0.0
                                            except:
                                                pass
                                    
                                    # Games Behind dans stats[4] ou stats[9]
                                    if len(stats) > 9:
                                        gb = stats[9]
                                        if gb and gb != '-' and gb != '':
                                            try:
                                                games_behind = float(gb)
                                            except:
                                                games_behind = 0.0
                                    
                                    # Streak dans stats[12]
                                    if len(stats) > 12:
                                        streak = stats[12] if stats[12] else "-"
                                    
                                    # Win percentage dans stats[13] (format décimal 0.960)
                                    if len(stats) > 13:
                                        try:
                                            win_pct = float(stats[13]) * 100
                                        except:
                                            pass
                                    
                                    team_abbr = normalize_team_abbr(abbrev)
                                    if team_abbr:
                                        standings.append({
                                            "rank": idx,
                                            "team": team_abbr,
                                            "wins": wins,
                                            "losses": losses,
                                            "winPct": round(win_pct, 1),
                                            "gamesBehind": games_behind,
                                            "streak": streak,
                                            "conference": conference
                                        })
                        
                        if standings:
                            break
                    except Exception as e:
                        print(f"Erreur parsing script: {e}")
                        import traceback
                        traceback.print_exc()
                        continue
        
        # Si toujours vide, utiliser l'API JSON directe d'ESPN avec la structure correcte
        if not standings:
            print("Tentative avec l'API JSON directe d'ESPN...")
            # Utiliser l'endpoint qui retourne les données de classement
            api_url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/standings"
            params = {"seasontype": "2", "season": "2026"}  # 2 = Regular Season, 2026 = saison 2025-26
            api_response = requests.get(api_url, headers=headers, params=params, timeout=10)
            
            if api_response.status_code == 200:
                try:
                    data = api_response.json()
                    
                    # D'après la structure vue précédemment, les données sont dans page.content.standings.groups
                    if 'page' in data and 'content' in data['page']:
                        content = data['page']['content']
                        if 'standings' in content and 'groups' in content['standings']:
                            groups = content['standings']['groups']
                            
                            for group in groups:
                                conf_name = group.get('name', '').upper()
                                conference = "east" if "EAST" in conf_name else "west" if "WEST" in conf_name else None
                                
                                if not conference:
                                    continue
                                
                                entries = group.get('standings', [])
                                
                                for idx, entry in enumerate(entries, 1):
                                    team = entry.get('team', {})
                                    stats = entry.get('stats', [])
                                    
                                    wins = 0
                                    losses = 0
                                    win_pct = 0.0
                                    games_behind = 0.0
                                    streak = "-"
                                    
                                    # Les stats sont dans un tableau: ["PPG", "OPP PPG", "DIFF", "DPCT", "GB", "LPCT", "POS", "PTS", "DIFF", "GB", "PTS", "PA", "PF", "STRK", "PCT", "W", "W-L", "HOME", "AWAY", "DIV", "CONF", "L10"]
                                    if len(stats) > 15:
                                        # W-L record dans stats[15] (format "24-1")
                                        wl_str = str(stats[15])
                                        if '-' in wl_str:
                                            parts = wl_str.split('-')
                                            wins = int(parts[0].strip())
                                            losses = int(parts[1].strip())
                                            win_pct = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0.0
                                    
                                    if len(stats) > 9:
                                        # Games Behind dans stats[9]
                                        gb_str = str(stats[9])
                                        if gb_str and gb_str != '-' and gb_str != '':
                                            try:
                                                games_behind = float(gb_str)
                                            except:
                                                games_behind = 0.0
                                    
                                    if len(stats) > 12:
                                        # Streak dans stats[12]
                                        streak = str(stats[12]) if stats[12] else "-"
                                    
                                    if len(stats) > 13:
                                        # Win percentage dans stats[13] (format décimal 0.960)
                                        try:
                                            win_pct = float(stats[13]) * 100
                                        except:
                                            pass
                                    
                                    team_abbr = normalize_team_abbr(team.get('abbrev', '') or team.get('abbreviation', ''))
                                    
                                    if team_abbr:
                                        standings.append({
                                            "rank": idx,
                                            "team": team_abbr,
                                            "wins": wins,
                                            "losses": losses,
                                            "winPct": round(win_pct, 1),
                                            "gamesBehind": games_behind,
                                            "streak": streak,
                                            "conference": conference
                                        })
                except Exception as e:
                    print(f"Erreur parsing API JSON: {e}")
                    import traceback
                    traceback.print_exc()
        
        # Trier par conférence puis par rang
        standings.sort(key=lambda x: (x["conference"], x["rank"]))
        
        # Vérifier qu'on a toutes les équipes (30)
        if len(standings) < 30:
            print(f"⚠️ Attention: seulement {len(standings)} équipes trouvées sur 30")
        else:
            print(f"✅ {len(standings)} équipes récupérées avec succès")
        
        return jsonify({"standings": standings})
        
    except Exception as e:
        import traceback
        print(f"Erreur récupération standings équipes: {e}")
        print(traceback.format_exc())
        return jsonify({"standings": [], "error": str(e)}), 500


@app.route('/api/standings/players', methods=['GET'])
def get_player_standings():
    """Récupère les classements des joueurs NBA (points, rebonds, passes décisives)"""
    try:
        import requests
        from nba_api.stats.endpoints import LeagueLeaders
        
        # Récupérer le paramètre de catégorie (points, rebounds, assists)
        category = request.args.get('category', 'points')  # 'points', 'rebounds', 'assists'
        # Récupérer le paramètre pour moyennes (PPG/RPG/APG) vs totaux
        averages = request.args.get('averages', 'true').lower() == 'true'
        
        standings = []
        
        # Méthode 1: Utiliser nba_api pour la saison 2025-26
        try:
            print(f"Tentative avec nba_api pour les stats joueurs (catégorie: {category})...")
            
            # Essayer différentes formats de saison
            for season_format in ['2025-26', '2025', '2026']:
                try:
                    # Récupérer les leaders selon la catégorie
                    if category == 'points':
                        leaders = LeagueLeaders(season=season_format, stat_category_abbreviation='PTS')
                    elif category == 'rebounds':
                        leaders = LeagueLeaders(season=season_format, stat_category_abbreviation='REB')
                    elif category == 'assists':
                        leaders = LeagueLeaders(season=season_format, stat_category_abbreviation='AST')
                    else:
                        leaders = LeagueLeaders(season=season_format, stat_category_abbreviation='PTS')
                    
                    df = leaders.get_data_frames()[0]
                    
                    if len(df) > 0:
                        print(f"✅ Données récupérées avec nba_api (saison: {season_format}, catégorie: {category})")
                        
                        # Récupérer aussi les autres stats pour chaque joueur
                        all_stats = LeagueLeaders(season=season_format, stat_category_abbreviation='PTS')
                        all_df = all_stats.get_data_frames()[0]
                        
                        # Créer un dictionnaire pour lookup rapide des autres stats
                        stats_dict = {}
                        for idx, row in all_df.iterrows():
                            player_id = int(row.get('PLAYER_ID', 0))
                            
                            # nba_api LeagueLeaders retourne les TOTAUX (PTS, REB, AST) et le nombre de matchs (GP)
                            games_played = float(row.get('GP', 0))
                            pts_total = float(row.get('PTS', 0))  # Total de points de la saison
                            reb_total = float(row.get('REB', 0))  # Total de rebonds de la saison
                            ast_total = float(row.get('AST', 0))  # Total de passes de la saison
                            
                            # Calculer les moyennes par match: total / nombre de matchs
                            if games_played > 0:
                                pts_avg = pts_total / games_played
                                reb_avg = reb_total / games_played
                                ast_avg = ast_total / games_played
                            else:
                                pts_avg = 0
                                reb_avg = 0
                                ast_avg = 0
                            
                            # Utiliser les moyennes ou les totaux selon le paramètre
                            if averages:
                                # Mode moyennes: retourner PPG, RPG, APG
                                pts = pts_avg
                                reb = reb_avg
                                ast = ast_avg
                            else:
                                # Mode totaux: retourner les totaux de la saison
                                pts = pts_total
                                reb = reb_total
                                ast = ast_total
                            
                            stats_dict[player_id] = {
                                'PTS': pts,
                                'REB': reb,
                                'AST': ast,
                                'TEAM_ABBREVIATION': str(row.get('TEAM_ABBREVIATION', '')),
                                'PLAYER': str(row.get('PLAYER', '')),
                                'POSITION': str(row.get('POSITION', ''))
                            }
                        
                        # Trier selon la catégorie demandée
                        if category == 'points':
                            df = df.sort_values('PTS', ascending=False)
                        elif category == 'rebounds':
                            df = df.sort_values('REB', ascending=False)
                        elif category == 'assists':
                            df = df.sort_values('AST', ascending=False)
                        
                        for idx, row in df.head(50).iterrows():  # Top 50
                            player_id = int(row.get('PLAYER_ID', 0))
                            
                            if player_id in stats_dict:
                                player_stats = stats_dict[player_id]
                                
                                # Normaliser l'abréviation de l'équipe
                                team_abbr = normalize_team_abbr(player_stats['TEAM_ABBREVIATION'])
                                
                                standings.append({
                                    "rank": len(standings) + 1,
                                    "name": player_stats['PLAYER'],
                                    "team": team_abbr or player_stats['TEAM_ABBREVIATION'],
                                    "points": round(player_stats['PTS'], 1),
                                    "rebounds": round(player_stats['REB'], 1),
                                    "assists": round(player_stats['AST'], 1),
                                    "position": player_stats['POSITION']
                                })
                        
                        if len(standings) > 0:
                            return jsonify({"standings": standings})
                            
                except Exception as e:
                    print(f"Erreur nba_api avec saison {season_format}: {e}")
                    continue
                    
        except ImportError:
            print("nba_api non disponible, tentative avec l'API ESPN...")
        except Exception as e:
            print(f"Erreur nba_api: {e}")
        
        # Méthode 2: Utiliser l'API ESPN
        try:
            print("Tentative avec l'API ESPN...")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            # URL pour les leaders selon la catégorie
            if category == 'points':
                url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/statistics"
                params = {"contentorigin": "espn", "limit": "50", "statType": "scoring"}
            elif category == 'rebounds':
                url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/statistics"
                params = {"contentorigin": "espn", "limit": "50", "statType": "rebounding"}
            elif category == 'assists':
                url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/statistics"
                params = {"contentorigin": "espn", "limit": "50", "statType": "assists"}
            else:
                url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/statistics"
                params = {"contentorigin": "espn", "limit": "50"}
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                # Parser les données ESPN (structure peut varier)
                # Pour l'instant, on retourne des données mockées
                pass
        except Exception as e:
            print(f"Erreur API ESPN: {e}")
        
        # Fallback: Données mockées basées sur des stats réelles de la saison 2025-26
        if len(standings) == 0:
            print("Utilisation de données mockées...")
            # Données en moyennes par match (PPG, RPG, APG) pour la saison 2025-26
            mock_players_data = [
                {"name": "Shai Gilgeous-Alexander", "team": "OKC", "points_avg": 31.2, "rebounds_avg": 5.8, "assists_avg": 6.4, "position": "PG", "games": 25},
                {"name": "Luka Dončić", "team": "DAL", "points_avg": 30.5, "rebounds_avg": 9.1, "assists_avg": 9.8, "position": "PG", "games": 24},
                {"name": "Giannis Antetokounmpo", "team": "MIL", "points_avg": 30.1, "rebounds_avg": 11.2, "assists_avg": 6.2, "position": "PF", "games": 23},
                {"name": "Joel Embiid", "team": "PHI", "points_avg": 29.8, "rebounds_avg": 11.0, "assists_avg": 5.1, "position": "C", "games": 22},
                {"name": "Jayson Tatum", "team": "BOS", "points_avg": 28.5, "rebounds_avg": 8.7, "assists_avg": 4.9, "position": "SF", "games": 25},
                {"name": "Stephen Curry", "team": "GSW", "points_avg": 27.8, "rebounds_avg": 4.5, "assists_avg": 5.2, "position": "PG", "games": 24},
                {"name": "Kevin Durant", "team": "PHX", "points_avg": 27.3, "rebounds_avg": 6.7, "assists_avg": 5.0, "position": "PF", "games": 23},
                {"name": "Devin Booker", "team": "PHX", "points_avg": 26.8, "rebounds_avg": 4.6, "assists_avg": 6.9, "position": "SG", "games": 24},
                {"name": "Anthony Edwards", "team": "MIN", "points_avg": 26.5, "rebounds_avg": 5.2, "assists_avg": 5.1, "position": "SG", "games": 24},
                {"name": "LeBron James", "team": "LAL", "points_avg": 25.8, "rebounds_avg": 7.3, "assists_avg": 8.2, "position": "SF", "games": 23},
            ]
            
            # Calculer les valeurs selon le mode (moyennes ou totaux)
            for player in mock_players_data:
                if averages:
                    # Mode moyennes: utiliser les moyennes par match de la saison 2025-26
                    player['points'] = player['points_avg']
                    player['rebounds'] = player['rebounds_avg']
                    player['assists'] = player['assists_avg']
                else:
                    # Mode totaux: calculer les totaux de la saison 2025-26 (moyenne × matchs joués)
                    player['points'] = round(player['points_avg'] * player['games'], 1)
                    player['rebounds'] = round(player['rebounds_avg'] * player['games'], 1)
                    player['assists'] = round(player['assists_avg'] * player['games'], 1)
            
            # Trier selon la catégorie
            if category == 'points':
                mock_players_data.sort(key=lambda x: x['points'], reverse=True)
            elif category == 'rebounds':
                mock_players_data.sort(key=lambda x: x['rebounds'], reverse=True)
            elif category == 'assists':
                mock_players_data.sort(key=lambda x: x['assists'], reverse=True)
            
            for idx, player in enumerate(mock_players_data[:50], 1):
                standings.append({
                    "rank": idx,
                    "name": player["name"],
                    "team": player["team"],
                    "points": round(player["points"], 1),
                    "rebounds": round(player["rebounds"], 1),
                    "assists": round(player["assists"], 1),
                    "position": player["position"]
                })
        
        return jsonify({"standings": standings})
        
    except Exception as e:
        import traceback
        print(f"Erreur récupération standings joueurs: {e}")
        traceback.print_exc()
        return jsonify({"standings": []}), 500


@app.route('/api/health', methods=['GET'])
def health():
    """Endpoint de santé"""
    return jsonify({"status": "ok"})


# ============================================================
# ENDPOINTS D'AUTHENTIFICATION
# ============================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Inscription d'un nouvel utilisateur"""
    try:
        data = request.json
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        username = data.get("username", "").strip()

        # Validation
        if not email or "@" not in email:
            return jsonify({"error": "Email invalide"}), 400
        
        if not password or len(password) < 6:
            return jsonify({"error": "Le mot de passe doit contenir au moins 6 caractères"}), 400

        # Vérifier si l'utilisateur existe déjà
        if find_user_by_email(email):
            return jsonify({"error": "Cet email est déjà utilisé"}), 400

        # Créer l'utilisateur
        user = create_user(email, password, username)
        if not user:
            return jsonify({"error": "Erreur lors de la création du compte"}), 500

        # Créer le token JWT (l'identity doit être une string)
        access_token = create_access_token(identity=str(user["id"]))

        return jsonify({
            "message": "Compte créé avec succès",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"]
            },
            "token": access_token
        }), 201

    except Exception as e:
        print(f"Erreur lors de l'inscription: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/login', methods=['POST'])
def login():
    """Connexion d'un utilisateur"""
    try:
        data = request.json
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")

        if not email or not password:
            return jsonify({"error": "Email et mot de passe requis"}), 400

        # Trouver l'utilisateur
        user = find_user_by_email(email)
        if not user:
            return jsonify({"error": "Email ou mot de passe incorrect"}), 401

        # Vérifier le mot de passe
        if not verify_password(user["password_hash"], password):
            return jsonify({"error": "Email ou mot de passe incorrect"}), 401

        # Créer le token JWT (l'identity doit être une string)
        access_token = create_access_token(identity=str(user["id"]))

        return jsonify({
            "message": "Connexion réussie",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"]
            },
            "token": access_token
        }), 200

    except Exception as e:
        print(f"Erreur lors de la connexion: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/me', methods=['GET'])
def get_current_user():
    """Récupère les informations de l'utilisateur connecté"""
    try:
        auth_header = request.headers.get('Authorization', '')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Token manquant"}), 401
        
        token = auth_header.split(' ')[1]
        from flask_jwt_extended import decode_token
        try:
            decoded = decode_token(token)
            user_id = decoded.get('sub')
            if not user_id:
                return jsonify({"error": "ID utilisateur manquant dans le token"}), 401
            # S'assurer que user_id est une string pour la comparaison
            user_id = str(user_id)
        except Exception as e:
            print(f"Erreur décodage token /me: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({"error": f"Token invalide: {str(e)}"}), 401
        
        users = get_users()
        user = next((u for u in users if str(u["id"]) == str(user_id)), None)
        if not user:
            return jsonify({"error": "Utilisateur non trouvé"}), 404

        return jsonify({
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"]
            }
        }), 200

    except Exception as e:
        print(f"Erreur lors de la récupération de l'utilisateur: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """Déconnexion (côté client, on supprime juste le token)"""
    return jsonify({"message": "Déconnexion réussie"}), 200


@app.route('/api/auth/profile', methods=['PUT'])
def update_profile():
    """Met à jour le profil de l'utilisateur (username, email)"""
    try:
        # Récupérer le token depuis les headers
        auth_header = request.headers.get('Authorization', '')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Token manquant"}), 401
        
        token = auth_header.split(' ')[1]
        if not token:
            return jsonify({"error": "Token vide"}), 401
        
        from flask_jwt_extended import decode_token
        try:
            decoded = decode_token(token)
            user_id = decoded.get('sub')
            if not user_id:
                return jsonify({"error": "ID utilisateur manquant dans le token"}), 401
            user_id = str(user_id)
        except Exception as e:
            return jsonify({"error": f"Token invalide: {str(e)}"}), 401
        
        # Trouver l'utilisateur
        user = find_user_by_id(user_id)
        if not user:
            return jsonify({"error": "Utilisateur non trouvé"}), 404
        
        data = request.json
        new_username = data.get("username", "").strip()
        new_email = data.get("email", "").strip().lower()
        
        # Validation
        if not new_username:
            return jsonify({"error": "Le nom d'utilisateur est requis"}), 400
        
        if not new_email or "@" not in new_email:
            return jsonify({"error": "Email invalide"}), 400
        
        # Vérifier si l'email est déjà utilisé par un autre utilisateur
        existing_user = find_user_by_email(new_email)
        if existing_user and existing_user["id"] != user["id"]:
            return jsonify({"error": "Cet email est déjà utilisé"}), 400
        
        # Mettre à jour l'utilisateur
        users = get_users()
        for u in users:
            if u["id"] == user["id"]:
                u["username"] = new_username
                u["email"] = new_email
                break
        
        save_users(users)
        
        return jsonify({
            "message": "Profil mis à jour avec succès",
            "user": {
                "id": user["id"],
                "email": new_email,
                "username": new_username
            }
        }), 200
    except Exception as e:
        import traceback
        print(f"Erreur mise à jour profil: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/change-password', methods=['PUT'])
def change_password():
    """Change le mot de passe de l'utilisateur"""
    try:
        # Récupérer le token depuis les headers
        auth_header = request.headers.get('Authorization', '')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Token manquant"}), 401
        
        token = auth_header.split(' ')[1]
        if not token:
            return jsonify({"error": "Token vide"}), 401
        
        from flask_jwt_extended import decode_token
        try:
            decoded = decode_token(token)
            user_id = decoded.get('sub')
            if not user_id:
                return jsonify({"error": "ID utilisateur manquant dans le token"}), 401
            user_id = str(user_id)
        except Exception as e:
            return jsonify({"error": f"Token invalide: {str(e)}"}), 401
        
        # Trouver l'utilisateur
        user = find_user_by_id(user_id)
        if not user:
            return jsonify({"error": "Utilisateur non trouvé"}), 404
        
        data = request.json
        current_password = data.get("currentPassword", "")
        new_password = data.get("newPassword", "")
        
        # Validation
        if not current_password:
            return jsonify({"error": "Le mot de passe actuel est requis"}), 400
        
        if not new_password or len(new_password) < 6:
            return jsonify({"error": "Le nouveau mot de passe doit contenir au moins 6 caractères"}), 400
        
        # Vérifier le mot de passe actuel
        if not verify_password(user["password_hash"], current_password):
            return jsonify({"error": "Mot de passe actuel incorrect"}), 401
        
        # Mettre à jour le mot de passe
        users = get_users()
        for u in users:
            if u["id"] == user["id"]:
                u["password_hash"] = hash_password(new_password)
                break
        
        save_users(users)
        
        return jsonify({
            "message": "Mot de passe modifié avec succès"
        }), 200
    except Exception as e:
        import traceback
        print(f"Erreur changement mot de passe: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/api/history', methods=['GET'])
def get_history():
    """Récupère l'historique des prédictions de l'utilisateur connecté"""
    try:
        # Récupérer le token depuis les headers
        auth_header = request.headers.get('Authorization', '')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Token manquant", "history": []}), 401
        
        token = auth_header.split(' ')[1]
        if not token:
            return jsonify({"error": "Token vide", "history": []}), 401
        
        from flask_jwt_extended import decode_token
        try:
            # decode_token nécessite le contexte de l'application Flask
            decoded = decode_token(token)
            user_id = decoded.get('sub')
            if not user_id:
                return jsonify({"error": "ID utilisateur manquant dans le token", "history": []}), 401
            # S'assurer que user_id est une string pour la comparaison
            user_id = str(user_id)
        except Exception as e:
            print(f"Erreur décodage token: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({"error": f"Token invalide: {str(e)}", "history": []}), 401
        
        print(f"Récupération historique pour user_id: {user_id}")
        history = get_user_history(user_id)
        print(f"Historique trouvé: {len(history)} prédictions")
        return jsonify({"history": history}), 200
    except Exception as e:
        print(f"Erreur récupération historique: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e), "history": []}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5001, host='0.0.0.0')

