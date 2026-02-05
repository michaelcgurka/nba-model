from nba_api.stats.endpoints import leaguegamelog
from nba_api.stats.library.parameters import SeasonTypeAllStar
import numpy as np
import pandas as pd
import time

# recent seasons to investigate, change if needed
years = ["2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
main_df = pd.DataFrame()

for year in years:
    log = leaguegamelog.LeagueGameLog(
        season=year,
        season_type_all_star=SeasonTypeAllStar.default,  
        player_or_team_abbreviation="T",  
    )

    df = log.get_data_frames()[0]
    main_df = pd.concat([main_df, df], ignore_index=True) # add to main df which will be cleaned
    time.sleep(1)

# split all stats into team specific, very important
if not main_df.empty and "MATCHUP" in main_df.columns and "TEAM_ABBREVIATION" in main_df.columns:
    main_df["is_away"] = main_df["MATCHUP"].str.contains(" @ ", na=False)
    main_df["is_home"] = main_df["MATCHUP"].str.contains(" vs. ", na=False)
    parts_at = main_df["MATCHUP"].str.split(" @ ", n=1, expand=True)
    parts_vs = main_df["MATCHUP"].str.split(" vs. ", n=1, expand=True)
    main_df["away_abbr"] = np.where(main_df["is_away"], parts_at[0], parts_vs[1])
    main_df["home_abbr"] = np.where(main_df["is_away"], parts_at[1], parts_vs[0])
    main_df["away_pts"] = main_df["PTS"].where(main_df["is_away"])
    main_df["home_pts"] = main_df["PTS"].where(main_df["is_home"])
    stat_cols = ["FGM", "FGA", "FG_PCT", "FG3M", "FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT",
                 "OREB", "DREB", "REB", "AST", "STL", "BLK", "TOV", "PF"]
    for col in stat_cols:
        if col in main_df.columns:
            main_df["away_" + col] = main_df[col].where(main_df["is_away"])
            main_df["home_" + col] = main_df[col].where(main_df["is_home"])

# add aggregate fields
agg_dict = {"total_points": ("PTS", "sum")}
if "away_pts" in main_df.columns:
    agg_dict["away_points"] = ("away_pts", "sum")
if "home_pts" in main_df.columns:
    agg_dict["home_points"] = ("home_pts", "sum")
if "away_abbr" in main_df.columns:
    agg_dict["away_team"] = ("away_abbr", "first")
if "home_abbr" in main_df.columns:
    agg_dict["home_team"] = ("home_abbr", "first")
if "GAME_DATE" in main_df.columns:
    agg_dict["game_date"] = ("GAME_DATE", "first")
if "SEASON_ID" in main_df.columns:
    agg_dict["season"] = ("SEASON_ID", "first")
for col in ["FGM", "FGA", "FG_PCT", "FG3M", "FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT",
            "OREB", "DREB", "REB", "AST", "STL", "BLK", "TOV", "PF"]:
    if "away_" + col in main_df.columns:
        agg_dict["away_" + col] = ("away_" + col, "sum")
    if "home_" + col in main_df.columns:
        agg_dict["home_" + col] = ("home_" + col, "sum")

if main_df.empty or "GAME_ID" not in main_df.columns:
    games = pd.DataFrame()
else:
    games = main_df.groupby("GAME_ID", as_index=False).agg(**agg_dict)
    games["season"] = games["season"].astype(str).str[1:]  

games["home_points"] = games["home_points"].astype(int)
games["away_points"] = games["away_points"].astype(int)


print(games.tail())
print(len(games))
print("\nColumns:", list(games.columns))

games.to_csv("../game_history.csv", index=False)
