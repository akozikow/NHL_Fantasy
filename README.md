**Hello and welcome to the repository for my NHL draft aid. **

This draft aid pulls information from the NHL API to collect data on all active players at the start of a season; the code is currently written for the 2026-2027 NHL season, but the functions can be changed to suit any year.
The information was compiled in a series of CSV files, with the intention that they would be regularized appropriately for conversion into an SQL database schema if desired.
Statistics from previous NHL seasons via the NHL API were used to generate predictions for the 2026-2027 season; in most cases, this was simply a weighted average of the last three seasons (if available) for a given statistic, with some having more nuance (e.g., goalie predicted starts).
The predictions were compiled in a final CSV file, which the draft aid Streamlit app pulls from the Github repository to function.

The Streamlit app can be reached at the following link https://nhlfantasy-kncouw9xwbcwfuvawab9xu.streamlit.app/, and the python file with the code for the app is also included in the repository.
All the work in this repository was done without the help of an agentic AI agent (e.g., Claude Code) as a learning exercise; as a follow up to this project, I will build another version of this repository/Streamlit App using Claude Code to gain experience with Agentic AI tools, to see how its output compares to mine, and see how I can improve based on its output.
