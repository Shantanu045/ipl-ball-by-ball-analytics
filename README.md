# IPL Ball-by-Ball Analytics Dashboard (2008–2026)

An interactive full-stack analytics web application built with **FastAPI**, **Pandas**, and **Plotly.js** to explore 19 seasons of Indian Premier League (IPL) ball-by-ball data.

## Key Features

- **Multi-Dimensional Filtering:** Filter all metrics, charts, and tables dynamically by **Season**, **Franchise**, **City**, and **Venue** independently.
- **6 Analytical Views:**
  - **Overview & Trends:** Season-by-season run scoring and boundary progression.
  - **Team Performance:** Matches played vs. wins, win percentages, and a searchable franchise leaderboard.
  - **Batting Analytics:** Top run scorers, 4s vs. 6s boundary split, and a **Specific Batter Deep-Dive** (matches, runs, balls, strike rate, boundary %, and season-wise runs).
  - **Bowling Analytics:** Top bowler wicket-takers, boundaries conceded, and a **Specific Bowler Deep-Dive** (matches, wickets, economy, bowling strike rate, and season-wise wickets).
  - **City & Venue Analytics:** Independent city and stadium comparisons with searchable breakdown tables.
  - **Toss & Match Outcome:** Outcome splits, decision win rates, and per-match combined run distributions.
- **Data Cleaning & Standardization Pipeline:**
  - Imputes missing `match_winner` records using `batting_team_won` indicators.
  - Standardizes inconsistent `city` and `venue` strings via leading-word grouping.
  - Filters out non-bowler dismissals (`run out`, `retired hurt`, `retired out`, `obstructing the field`) for accurate bowling statistics.
- **Automated Insights:** Generates dynamic, filter-aware takeaway summaries on every tab.

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, Pandas, NumPy
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Plotly.js

## Project Structure

```text
├── backend/
│   ├── analytics.py
│   └── main.py
├── data/
│   └── ipl_cleaned.csv
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── .gitignore
├── README.md
└── requirements.txt