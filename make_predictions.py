#import packages
import pandas as pd
import requests
import numpy as np
import matplotlib.pyplot as plt
import datetime as dt
import seaborn as sns

# loading and merging dataframes
stats = pd.read_csv('skater_summary.csv')
skaters = pd.read_csv('skaters.csv')
nhl_bios = pd.read_csv('nhl_bios.csv')
bios = skaters[['id', 'birthDate', 'team', 'positionCode']]
bios = pd.merge(bios, nhl_bios, on = 'id', how = 'left')
stats = pd.merge(stats, bios, left_on = 'skaterId', right_on = 'id', how = 'left')

# preapring skater dataframes for prediction
stats['season'] = stats['season'].astype(str)
stats['birthDate'] = pd.to_datetime(stats['birthDate'])
stats['birthDate'] = stats['birthDate'].dt.year
stats['Age'] = stats['season'].str[:4].astype(int) - stats['birthDate']
stats = stats.dropna()
stats['Age'] = stats['Age'].astype(int)
stats = stats.drop(columns = ['id'])
stats['avgToi'] = pd.to_timedelta('00:' + stats['avgToi']).dt.total_seconds()
stats['avgToi'] = stats['avgToi'] / 60
stats['totalMin'] = stats['avgToi'] * stats['gamesPlayed']
stats['aPerMin'] = stats['assists'] / stats['totalMin']
stats['gPerMin'] = stats['goals'] / stats['totalMin']
stats['sPerMin'] = stats['shots'] / stats['totalMin']
stats['pimPerMin'] = stats['pim'] / stats['totalMin']
stats['PPRatio'] = stats['powerPlayPoints']/stats['points']
stats = stats.sort_values(by = ['skaterId', 'Age'])

#preparing goalie dataframe for prediction
g_stats = pd.read_csv('goalie_summary.csv')
goalies = pd.read_csv('goalies.csv')
g_nhl_bios = pd.read_csv('nhl_bios.csv')
g_bios = goalies[['id', 'birthDate', 'positionCode', 'team']]
g_bios = pd.merge(g_bios, g_nhl_bios, on = 'id', how = 'left')
g_stats = pd.merge(g_stats, g_bios, left_on = 'skaterId', right_on = 'id', how = 'left')
g_stats['season'] = g_stats['season'].astype(str)
g_stats['birthDate'] = pd.to_datetime(g_stats['birthDate'])
g_stats['birthDate'] = g_stats['birthDate'].dt.year
g_stats['Age'] = g_stats['season'].str[:4].astype(int) - g_stats['birthDate']
g_stats = g_stats.dropna()
g_stats['Age'] = g_stats['Age'].astype(int)
g_stats = g_stats.sort_values(by = ['skaterId', 'Age'])
g_stats['winPctg'] = g_stats['wins']/g_stats['gamesPlayed']
g_stats['SAPerGame'] = g_stats['shotsAgainst'] / g_stats['gamesPlayed']
g_stats['shutoutsPerGame'] = g_stats['shutouts'] / g_stats['gamesStarted']

#predict skaters function
def predict_skaters(ids, data, currentSeason, tail):
    data = data[data['season'] != currentSeason]
    preds = pd.DataFrame({'skaterId' : ids.tolist()})
    fnames = data.groupby('skaterId')['firstName'].last()
    preds['firstName'] = preds['skaterId'].map(fnames)
    lnames = data.groupby('skaterId')['lastName'].last()
    preds['lastName'] = preds['skaterId'].map(lnames)
    team = data.groupby('skaterId')['team'].last()
    preds['team'] = preds['skaterId'].map(team)
    pos = data.groupby('skaterId')['positionCode'].last()
    preds['position'] = preds['skaterId'].map(pos)
    preds['defense'] = np.where(preds['position'] == 'D', 1, 0)
    age = data.groupby('skaterId')['Age'].max() + 1
    preds['Age'] = preds['skaterId'].map(age)
    preds['ageMult'] = preds['Age'].apply(lambda x: 1.05 if x < 29 else 0.95)
    avg_games = data.groupby('skaterId').tail(tail).groupby('skaterId')['gamesPlayed'].mean()
    preds['pGamesPlayed'] = preds['skaterId'].map(avg_games)*preds['ageMult']
    preds['pGamesPlayed'] = preds['pGamesPlayed'].clip(upper=82)
    avg_toi = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['avgToi'], weights = x['gamesPlayed']))
    preds['pAvgToi'] = preds['skaterId'].map(avg_toi)
    preds['pTotalMins'] = preds['pGamesPlayed'] * preds['pAvgToi']
    avg_shootingPctg = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['shootingPctg'], weights = x['gamesPlayed']))
    preds['pShootingPctg'] = preds['skaterId'].map(avg_shootingPctg)
    avg_sPerMin = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['sPerMin'], weights = x['gamesPlayed']))
    preds['pSPerMin'] = preds['skaterId'].map(avg_sPerMin)
    avg_aPerMin = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['aPerMin'], weights = x['gamesPlayed']))
    preds['pAPerMin'] = preds['skaterId'].map(avg_aPerMin)
    preds['pGPerMin'] = preds['pShootingPctg']*preds['pSPerMin']
    avg_pimPerMin = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['pimPerMin'], weights = x['gamesPlayed']))
    preds['pPimPerMin'] = preds['skaterId'].map(avg_pimPerMin)
    preds['pAPerMin'] = preds['skaterId'].map(avg_aPerMin)
    avg_PPRatio = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['PPRatio'], weights = x['gamesPlayed']))
    preds['pPPRatio'] = preds['skaterId'].map(avg_PPRatio)
    preds['pGoals'] = preds['pGPerMin'] * preds['pTotalMins']
    preds['pAssists'] = preds['pAPerMin'] * preds['pTotalMins']
    preds['pPim'] = preds['pPimPerMin'] * preds['pTotalMins']
    preds['pShots'] = preds['pSPerMin'] * preds['pTotalMins']
    preds['pPPPoints'] = preds['pPPRatio'] * (preds['pGoals'] + preds['pAssists'])
    preds['fantasyPoints'] = (preds['pGoals']*4) + (preds['pAssists'] * 3) - (preds['pPim'] * 0.25) - (preds['pPPPoints'] * 1) + (preds['pShots'] * 0.25) + (((preds['pGoals'] + preds['pAssists'])*preds['defense'])*0.5)
    return preds

#predict goalies funciton
def predict_goalies(ids, data, currentSeason, tail):
    data = data[data['season'] != currentSeason]
    g_preds = pd.DataFrame({'skaterId' : ids.tolist()})
    fnames = data.groupby('skaterId')['firstName'].last()
    g_preds['firstName'] = g_preds['skaterId'].map(fnames)
    lnames = data.groupby('skaterId')['lastName'].last()
    g_preds['lastName'] = g_preds['skaterId'].map(lnames)
    team = data.groupby('skaterId')['team'].last()
    g_preds['team'] = g_preds['skaterId'].map(team)
    age = data.groupby('skaterId')['Age'].max() + 1
    g_preds['position'] = 'G'
    g_preds['Age'] = g_preds['skaterId'].map(age)
    g_preds['ageMult'] = g_preds['Age'].apply(lambda x: 1.05 if x < 29 else 0.95)
    avg_starts = data.groupby('skaterId').tail(tail).groupby('skaterId')['gamesStarted'].mean()
    g_preds['pStarts'] = g_preds['skaterId'].map(avg_starts)*g_preds['ageMult']
    avg_wins = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['winPctg'], weights = x['gamesPlayed']))
    g_preds['pWinPctg'] = g_preds['skaterId'].map(avg_wins)
    pTeamStarts = g_preds.groupby('team')['pStarts'].sum()
    g_preds['pTeamStarts'] = g_preds['team'].map(pTeamStarts)
    g_preds['competition'] = g_preds['pTeamStarts']/84
    role_cond = [g_preds['pStarts'] >= 50, g_preds['pStarts'] >= 30, g_preds['pStarts'] >= 10]
    role_choices = ['Starter', 'Tandem', 'Backup']
    role_outputs = np.select(role_cond, role_choices, default = 'Emergency')
    g_preds['role'] = role_outputs
    g_preds['adjStarts'] = g_preds['pStarts']
    starter = g_preds['role'] != 'Starter'
    g_preds.loc[starter, 'adjStarts'] = g_preds.loc[starter].apply(lambda x: x['adjStarts']/x['competition'], axis = 1)
    g_preds.loc[starter, 'adjStarts'] = g_preds.loc[starter, 'adjStarts'].clip(lower = 0, upper = 45)
    g_preds['pWins'] = g_preds['adjStarts']*g_preds['pWinPctg']
    avg_savePctg = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['savePctg'], weights = x['gamesPlayed']))
    g_preds['savePctg'] = g_preds['skaterId'].map(avg_savePctg)
    avg_SA = data['SAPerGame'].mean()
    g_preds['pSaves'] = avg_SA * g_preds['savePctg'] * g_preds['adjStarts']
    g_preds['pGA'] = avg_SA * (1-g_preds['savePctg']) * g_preds['adjStarts']
    avg_shutouts_per_game = data.groupby('skaterId').tail(tail).groupby('skaterId').apply(lambda x: np.average(x['shutoutsPerGame'], weights = x['gamesPlayed']))
    g_preds['pShutoutsPerGame'] = g_preds['skaterId'].map(avg_shutouts_per_game)
    g_preds['pShutouts'] = g_preds['pShutoutsPerGame']*g_preds['pStarts']
    g_preds['fantasyPoints'] = (g_preds['pWins']*1) - (g_preds['pGA']*1.5) + (g_preds['pSaves']*0.3) + (g_preds['pShutouts']*3)
    return g_preds

#make predictions on ids from skater and goalie lists
ids = stats['skaterId'].unique()
skater_predictions = predict_skaters(ids, stats, '20262027', 3)
g_ids = g_stats['skaterId'].unique()
goalie_predictions = predict_goalies(g_ids, g_stats, '20262027', 3)

#combine prediction dataframes. hybrid factor controls how much of an effect the zscore has on the final player score; it should be a value between 1 and 0. this attempts to capture how superior a player is to others in thier position.
def combine_predictions(skater_preds_df, goalie_preds_df, hybrid_factor):
    skaters = skater_preds_df[['skaterId', 'firstName', 'lastName', 'team', 'position', 'pGamesPlayed', 'pGoals', 'pAssists', 'fantasyPoints']]
    goalies = goalie_preds_df[['skaterId', 'firstName', 'lastName', 'team', 'position', 'adjStarts', 'pSaves', 'pGA', 'fantasyPoints']]
    centers = skaters[skaters['position'] == 'C']
    centers['zscore'] = (centers['fantasyPoints'] - centers['fantasyPoints'].mean())/centers['fantasyPoints'].std()
    lwing = skaters[skaters['position'] == 'L']
    lwing['zscore'] = (lwing['fantasyPoints'] - lwing['fantasyPoints'].mean())/lwing['fantasyPoints'].std()
    rwing = skaters[skaters['position'] == 'R']
    rwing['zscore'] = (rwing['fantasyPoints'] - rwing['fantasyPoints'].mean())/rwing['fantasyPoints'].std()
    defense = skaters[skaters['position'] == 'D']
    defense['zscore'] = (defense['fantasyPoints'] - defense['fantasyPoints'].mean())/defense['fantasyPoints'].std()
    goaltenders = goalies[goalies['position'] == 'G']
    goaltenders['zscore'] = (goaltenders['fantasyPoints'] - goaltenders['fantasyPoints'].mean())/goaltenders['fantasyPoints'].std()
    merged_preds = pd.concat([centers, lwing, rwing, defense, goaltenders])
    merged_preds['hybridScore'] = merged_preds['fantasyPoints'] * (merged_preds['zscore']* hybrid_factor)
    return merged_preds

#combine prediction dataframes with function
combined_preds = combine_predictions(skater_predictions, goalie_predictions, 0.5)

#create final prediction CSV
combined_preds.to_csv('final_predictions.csv', index=False)