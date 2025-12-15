# espn_schedule.py

import requests
import pandas as pd
from datetime import date, timedelta


def get_espn_schedule(target_date: date):
    url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
    params = {"dates": target_date.strftime("%Y%m%d")}
    r = requests.get(url, params=params)
    if r.status_code != 200:
        return pd.DataFrame()

    data = r.json()
    games = data.get("events", [])
    rows = []

    for g in games:
        comp = g["competitions"][0]
        home = comp["competitors"][0]["team"]["abbreviation"]
        away = comp["competitors"][1]["team"]["abbreviation"]
        start = comp.get("date")
        game_id = g.get("id")

        rows.append({
            "gameId": game_id,
            "date": target_date,
            "home": home,
            "away": away,
            "start": start
        })

    return pd.DataFrame(rows)



def get_today_tomorrow():
    today = date.today()
    tomorrow = today + timedelta(days=1)

    df_today = get_espn_schedule(today)
    df_tomorrow = get_espn_schedule(tomorrow)

    return df_today, df_tomorrow