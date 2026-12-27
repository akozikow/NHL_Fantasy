import streamlit as st
import requests
import pandas as pd

st.set_page_config(layout="wide")

@st.cache_data
def load_data(url):
    df = pd.read_csv(url, sep=',')
    return df

url = "https://raw.githubusercontent.com/akozikow/NHL_Fantasy/main/final_predictions.csv"
data = load_data(url)
data = data.sort_values(by = 'hybridScore', ascending = False)
data['rank'] = data['hybridScore'].rank(ascending=False)
data['fullId'] = data['firstName'] + ' ' + data['lastName'] + ', ' + data['team']
data = data[['rank', 'skaterId', 'fullId', 'position', 'team', 'fantasyPoints', 'hybridScore', 'pGoals', 'pAssists', 'adjStarts']].reset_index(drop=True)
col1, col2, col3 = st.columns(3)
with col1:
    st.title('NHL Draft Aid: 2026-2027 Season')
with col3:
    with st.container():
        col1, col2 = st.columns(2)
        with col1:
            st.write('Alexander Kozikowski')
            st.write('Project Github Repository: https://github.com/akozikow/NHL_Fantasy')
        with col2:
            st.image('https://avatars.githubusercontent.com/u/212772400?s=400&u=cd3e9eb1bf2d8021baad40e40fa4f778096f7ebb&v=4', width=100)
st.divider()

if 'draftable_df' not in st.session_state:
    st.session_state.draftable_df = data.copy()

if 'user_drafted_df' not in st.session_state:
    st.session_state.user_drafted_df = pd.DataFrame(columns = st.session_state.draftable_df.columns)

col1, col2, col3 = st.columns(3)
with col1:
    with st.container(border=True):
        st.subheader("Draft Players")
        selected_player = st.selectbox('Select a Player to Draft', st.session_state.draftable_df['fullId'])
        col4, col5 = st.columns(2)
        with col4:
            with col4:
                if st.button('Draft Player'):
                    player_row = st.session_state.draftable_df[st.session_state.draftable_df['fullId'] == selected_player]
                    st.session_state.user_drafted_df = pd.concat([st.session_state.user_drafted_df, player_row], ignore_index=True)
                    st.session_state.draftable_df = st.session_state.draftable_df[st.session_state.draftable_df['fullId'] != selected_player]
            with col5:
                if st.button('Player Drafted by Other Team'):
                    player_row = st.session_state.draftable_df[st.session_state.draftable_df['fullId'] == selected_player]
                    st.session_state.draftable_df = st.session_state.draftable_df[st.session_state.draftable_df['fullId'] != selected_player]
with col2:
    st.subheader("Overview")
    st.write('Hello and welcome to my NHL Draft Aid. This Streamlit application is the culmination of my project to make my own fantasy hockey draft rankings and to create a tool to help me draft my fantasy hockey team. '
             'Use the buttons to follow along with your fantasy hockey draft and keep track of players as they are drafted. My repository contains the code and data used to create this application.')
st.subheader("Available Players")
st.dataframe(st.session_state.draftable_df, hide_index=True, height = 200)
st.write('Legend: pGoals and pAssists are predicted goals and assists respectively. adjStarts is the predicted number of starts a goalie will earn.')
st.write("Note: Hybrid Score is a metric that multiplies a player's predicted fantasy points total by a fraction of their fantasy points Z-score. "
         "The Z-score is caculated for each player by comparing them to their peers in the same position; this informs us how far from the position mean a player's predicted fantasy points total is. "
         "This represents an attempt to account not only for the raw predicted fantasy points total, but also how much better or worse a player is than the average for that position.")

st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    with st.container(border=True):
        st.subheader("Player Search")
        searched_player = st.selectbox('Search for Player Details', data['fullId'])
if st.button('Search for Player'):
    searched_player_row = data[data['fullId'] == searched_player]
    st.dataframe(searched_player_row, hide_index=True)


st.divider()
st.subheader("Your Drafted Players")
position_counts = st.session_state.user_drafted_df["position"].value_counts()
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric('Centers', position_counts.get('C', 0))
col2.metric("Left Wings", position_counts.get("L", 0))
col3.metric("Right Wings", position_counts.get("R", 0))
col4.metric("Defensemen", position_counts.get("D", 0))
col5.metric("Goalies", position_counts.get("G", 0))

st.dataframe(st.session_state.user_drafted_df, hide_index=True)

if st.button('Reset Draft'):
    st.session_state.draftable_df = data.copy()
    st.session_state.user_drafted_df = pd.DataFrame(
        columns=data.columns
    )

    st.rerun()