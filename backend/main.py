from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from analytics import get_dashboard_payload, get_filter_options, load_df

app = FastAPI(title="IPL Portfolio Analytics API (2008–2026)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

df = load_df()


@app.get("/api/filters")
def filters():
    return get_filter_options(df)


@app.get("/api/dashboard")
def dashboard(
    season: str = Query("ALL"),
    team: str = Query("ALL"),
    city: str = Query("ALL"),
    venue: str = Query("ALL"),
    batter: str = Query("ALL"),
    bowler: str = Query("ALL"),
):
    return get_dashboard_payload(
        df,
        season=season,
        team=team,
        city=city,
        venue=venue,
        batter=batter,
        bowler=bowler,
    )