#import packages
import requests
import pandas as pd
import numpy as np

#define function to get player biographical info per team
def get_all_players(years, teams):
    rolling_df = pd.DataFrame()
    for t in teams:
        for y in years:
            try:
                response = requests.get(f'https://api-web.nhle.com/v1/roster/{t}/{y}')
                if response.status_code == 200:
                  roster = response.json()
                else:
                    print(f'error: response code {response.status_code}')
                forwards = pd.DataFrame(roster['forwards'])
                defense = pd.DataFrame(roster['defensemen'])
                goalies = pd.DataFrame(roster['goalies'])
                all_pos_roster = pd.concat([forwards, defense, goalies])
                all_pos_roster["firstName"] = all_pos_roster["firstName"].apply(lambda x: next(iter(x.values())))
                all_pos_roster["lastName"] = all_pos_roster["lastName"].apply(lambda x: next(iter(x.values())))
                all_pos_roster['season'] = y
                all_pos_roster['team'] = t
                all_pos_roster = all_pos_roster.reset_index()
                all_pos_roster = all_pos_roster.drop(columns = ['index'])
                rolling_df = pd.concat([rolling_df, all_pos_roster])
            except:
                pass
    rolling_df = rolling_df.drop(columns = ['headshot', 'birthCity', 'birthCountry', 'birthStateProvince', 'heightInInches', 'weightInPounds'])
    rolling_df = rolling_df.reindex(columns = ['id', 'season', 'birthDate', 'team', 'firstName', 'lastName','sweaterNumber', 'positionCode', 'shootsCatches','heightInCentimeters', 'weightInKilograms'])
    return rolling_df

#get player info via API for selected teams/years
all_data = get_all_players(['20262027'], ["ANA", "BOS", "BUF", "CGY", "CAR", "CHI", "COL", "CBJ",
    "DAL", "DET", "EDM", "FLA", "LAK", "MIN", "MTL", "NSH",
    "NJD", "NYI", "NYR", "OTT", "PHI", "PIT", "SJS", "SEA",
    "STL", "TBL", "TOR", "UTA", "VAN", "VGK", "WPG", "WSH"])

#create player info CSV files
all_data.drop_duplicates(subset=['id'], keep='first')
bios = all_data[['id', 'firstName', 'lastName']]
goalies = all_data[all_data['positionCode'] == 'G']
goalies = goalies.drop(columns = ['firstName', 'lastName'])
skaters = all_data[all_data['positionCode'] != 'G']
skaters = skaters.drop(columns = ['firstName', 'lastName'])
skaters.to_csv('skaters.csv', index = False)
goalies.to_csv('goalies.csv', index = False)

#define function to get skater (not goalie) regular season stats via NHL API. will omit playoff data
def get_player_stats_skater(PlayerId):
    response = requests.get(f'https://api-web.nhle.com/v1/player/{PlayerId}/landing')
    if response.status_code == 200:
        data = response.json()
    else:
        print(f'error: response code {response.status_code}')
    rolling_df = pd.DataFrame()
    for stats in data.get('seasonTotals'):
        if (stats.get('leagueAbbrev') == ('NHL')) and stats.get('gameTypeId') == 2:
            df = pd.DataFrame(stats)
            rolling_df = pd.concat([rolling_df, df])
    rolling_df = rolling_df.loc['default']
    rolling_df = rolling_df.reset_index(drop=True)
    rolling_df = rolling_df.drop(columns = ['gameTypeId', 'faceoffWinningPctg', 'gameWinningGoals', 'leagueAbbrev', 'otGoals', 'sequence', 'teamCommonName', 'teamName', 'teamPlaceNameWithPreposition'])
    rolling_df['season'] = rolling_df['season'].astype('str')
    rolling_df['skaterId'] = f'{PlayerId}'
    rolling_df = rolling_df.reindex(columns = ['skaterId', 'season', 'assists', 'avgToi', 'gamesPlayed', 'goals', 'pim', 'plusMinus', 'points', 'powerPlayGoals', 'powerPlayPoints', 'shootingPctg','shorthandedGoals', 'shorthandedPoints', 'shots'])
    return rolling_df

#define function to get goalie regular season stats via NHL API. will omit playoff data
def get_player_stats_goalie(PlayerId):
    response = requests.get(f'https://api-web.nhle.com/v1/player/{PlayerId}/landing')
    if response.status_code == 200:
        data = response.json()
    else:
        print(f'error: response code {response.status_code}')
    rolling_df = pd.DataFrame()
    for stats in data.get('seasonTotals'):
        if (stats.get('leagueAbbrev') == ('NHL')) and stats.get('gameTypeId') == 2:
            df = pd.DataFrame(stats)
            rolling_df = pd.concat([rolling_df, df])
    rolling_df = rolling_df.drop_duplicates(subset=['season'], keep='first')
    rolling_df = rolling_df.reset_index(drop=True)
    rolling_df['skaterId'] = f'{PlayerId}'
    return rolling_df

#define function to iterate through skater IDs from skaters CSV to collect data via API with the get_player_stats_skater function.
def get_all_skater_stats(skaterIds):
    summary_df = pd.DataFrame()
    for id in skaterIds:
        try:
            data = get_player_stats_skater(id)
            summary_df = pd.concat([summary_df, data])
        except:
            pass
    summary_df[['season']] = summary_df[['season']].astype(str)
    return summary_df

#define function to iterate through goalie IDs from goalie CSV to collect data via API with the get_player_stats_goalie function.
def get_all_goalie_stats(goalieIds):
    summary_df = pd.DataFrame()
    for id in goalieIds:
        try:
            data = get_player_stats_goalie(id)
            summary_df = pd.concat([summary_df, data])
        except:
            pass
    summary_df = summary_df.drop(columns = ['assists', 'gameTypeId', 'goals', 'leagueAbbrev', 'sequence', 'teamCommonName', 'teamName', 'teamPlaceNameWithPreposition'])
    summary_df['season'] = summary_df['season'].astype(str)
    summary_df['saves'] = summary_df['savePctg']*summary_df['shotsAgainst']
    summary_df['saves'] = summary_df['saves'].round()
    summary_df = summary_df.reindex(columns = ['skaterId', 'season', 'gamesPlayed', 'gamesStarted', 'goalsAgainst', 'goalsAgainstAvg', 'losses', 'otLosses', 'saves', 'savePctg', 'shotsAgainst','shutouts', 'timeOnIce', 'wins'])
    try:
        summary_df['otLosses'] = summary_df['otLosses'].fillna(0)
    except:
        pass
    try:
        summary_df['savePctg'] = summary_df['savePctg'].fillna(1)
    except:
        pass
    try:
        summary_df['saves'] = summary_df['saves'].fillna(0)
    except:
        pass
    summary_df[['season']] = summary_df[['season']].astype(float)
    summary_df[['wins', 'losses']] = summary_df[['wins', 'losses']].fillna(0)
    summary_df[['season', 'gamesPlayed', 'gamesStarted', 'goalsAgainst', 'losses', 'otLosses', 'saves', 'shotsAgainst', 'shutouts', 'wins']] = summary_df[['season', 'gamesPlayed', 'gamesStarted', 'goalsAgainst', 'losses', 'otLosses', 'saves', 'shotsAgainst', 'shutouts', 'wins']].astype(int)
    summary_df[['season']] = summary_df[['season']].astype(str)
    return summary_df

#use skater and goalie get_stats functions to collect data via API calls
skater_summary = get_all_skater_stats(skaters['id'].unique())
goalie_summary = get_all_goalie_stats(goalies['id'].unique())

#create CSV files to store stats and biographical info. data stored in CSV files are attempting to observe regularization rules for database storage (e.g., will be suitable for storage in SQL database)
skater_summary.to_csv('skater_summary.csv', index=False)
goalie_summary.to_csv('goalie_summary.csv', index=False)
bios.to_csv('nhl_bios.csv', index = False)
