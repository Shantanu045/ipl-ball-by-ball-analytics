from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ipl_cleaned.csv"

NON_BOWLER_WICKETS = [
    "NOT OUT",
    "run out",
    "retired hurt",
    "retired out",
    "obstructing the field",
]


def _standardize_names(series: pd.Series) -> pd.Series:
    cleaned = series.dropna().astype(str).str.strip()
    non_empty = []
    for val in cleaned.unique():
        if val and val.lower() != "nan":
            non_empty.append(val)
    unique_items = sorted(non_empty)

    grouped = defaultdict(list)
    for item_name in unique_items:
        parts = item_name.split()
        first_word = parts[0] if len(parts) > 0 else item_name
        grouped[first_word].append(item_name)

    standard_grp = {}
    for first_word, item_list in grouped.items():
        standard_grp[item_list[0]] = item_list

    name_map = {}
    for standard_name, item_list in standard_grp.items():
        for original_name in item_list:
            name_map[original_name] = standard_name

    return series.astype(str).str.strip().map(name_map).fillna(series)


def load_df() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)

    if "is_boundary" not in df.columns and "batter_runs" in df.columns:
        df["is_boundary"] = df["batter_runs"].isin([4, 6]).astype(int)

    if "match_winner" in df.columns and "batting_team_won" in df.columns:
        mask = df["match_winner"].isna() & df["batting_team_won"].notnull()
        df.loc[mask, "match_winner"] = np.where(
            df.loc[mask, "batting_team_won"] == 1,
            df.loc[mask, "batting_team"],
            df.loc[mask, "bowling_team"],
        )

    if "season" in df.columns:
        df["season_str"] = df["season"].astype(str).str.strip()
    else:
        df["season_str"] = "Unknown"

    if "venue" in df.columns:
        df["venue"] = _standardize_names(df["venue"])

    if "city" in df.columns:
        df["city"] = _standardize_names(df["city"])

    return df


def _find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for col in candidates:
        if col in df.columns:
            return col
    return None


def filter_df(
    df: pd.DataFrame,
    season: str | None = None,
    team: str | None = None,
    city: str | None = None,
    venue: str | None = None,
) -> pd.DataFrame:
    sub = df
    if season and season != "ALL":
        sub = sub[sub["season_str"] == str(season)]
    if team and team != "ALL":
        sub = sub[(sub["batting_team"] == team) | (sub["bowling_team"] == team)]
    if city and city != "ALL" and "city" in sub.columns:
        sub = sub[sub["city"] == city]
    if venue and venue != "ALL" and "venue" in sub.columns:
        sub = sub[sub["venue"] == venue]
    return sub


def get_filter_options(df: pd.DataFrame) -> dict:
    seasons = sorted(df["season_str"].dropna().unique().tolist())
    teams = sorted(df["batting_team"].dropna().unique().tolist()) if "batting_team" in df.columns else []
    cities = sorted(df["city"].dropna().unique().tolist()) if "city" in df.columns else []
    venues = sorted(df["venue"].dropna().unique().tolist()) if "venue" in df.columns else []
    batters = sorted(df["batter"].dropna().unique().tolist()) if "batter" in df.columns else []
    bowlers = sorted(df["bowler"].dropna().unique().tolist()) if "bowler" in df.columns else []
    return {
        "seasons": seasons,
        "teams": teams,
        "cities": cities,
        "venues": venues,
        "batters": batters,
        "bowlers": bowlers,
    }


def _count_bowler_wickets(sub: pd.DataFrame) -> pd.DataFrame:
    if sub.empty or "wicket_kind" not in sub.columns:
        return sub.iloc[0:0]
    mask = sub["wicket_kind"].notna() & (~sub["wicket_kind"].isin(NON_BOWLER_WICKETS))
    return sub[mask]


def _compute_kpis(sub: pd.DataFrame) -> dict:
    valid_wickets = _count_bowler_wickets(sub)
    matches = int(sub["match_id"].nunique()) if ("match_id" in sub.columns and not sub.empty) else 0
    total_runs = int(sub["total_runs"].sum()) if (not sub.empty and "total_runs" in sub.columns) else 0
    fours = int((sub["batter_runs"] == 4).sum()) if (not sub.empty and "batter_runs" in sub.columns) else 0
    sixes = int((sub["batter_runs"] == 6).sum()) if (not sub.empty and "batter_runs" in sub.columns) else 0
    avg_runs = round(total_runs / matches, 1) if matches > 0 else 0.0
    return {
        "matches": matches,
        "total_runs": total_runs,
        "avg_runs_per_match": avg_runs,
        "total_wickets": int(len(valid_wickets)),
        "total_boundaries": fours + sixes,
        "sixes": sixes,
        "fours": fours,
    }


def _compute_batter_profile(sub: pd.DataFrame, batter_name: str | None) -> dict:
    empty = {
        "batter": None,
        "innings": 0,
        "runs": 0,
        "balls": 0,
        "strike_rate": 0.0,
        "fours": 0,
        "sixes": 0,
        "boundary_run_pct": 0.0,
        "season_labels": [],
        "season_runs": [],
    }
    if sub.empty or not batter_name or batter_name == "ALL" or "batter" not in sub.columns:
        return empty

    b_df = sub[sub["batter"] == batter_name]
    if b_df.empty:
        return {**empty, "batter": batter_name}

    runs = int(b_df["batter_runs"].sum())
    balls = int(len(b_df))
    innings = int(b_df["match_id"].nunique()) if "match_id" in b_df.columns else 0
    fours = int((b_df["batter_runs"] == 4).sum())
    sixes = int((b_df["batter_runs"] == 6).sum())
    sr = round((runs / balls) * 100, 1) if balls > 0 else 0.0
    b_runs = fours * 4 + sixes * 6
    b_pct = round((b_runs / runs) * 100, 1) if runs > 0 else 0.0

    s_grp = b_df.groupby("season_str")["batter_runs"].sum().sort_index()
    season_labels = []
    season_runs = []
    for idx, val in s_grp.items():
        season_labels.append(str(idx))
        season_runs.append(int(val))

    return {
        "batter": batter_name,
        "innings": innings,
        "runs": runs,
        "balls": balls,
        "strike_rate": sr,
        "fours": fours,
        "sixes": sixes,
        "boundary_run_pct": b_pct,
        "season_labels": season_labels,
        "season_runs": season_runs,
    }


def _compute_bowler_profile(sub: pd.DataFrame, bowler_name: str | None) -> dict:
    empty = {
        "bowler": None,
        "matches": 0,
        "wickets": 0,
        "balls": 0,
        "runs_conceded": 0,
        "economy": 0.0,
        "bowling_sr": 0.0,
        "season_labels": [],
        "season_wickets": [],
    }
    if sub.empty or not bowler_name or bowler_name == "ALL" or "bowler" not in sub.columns:
        return empty

    bw_df = sub[sub["bowler"] == bowler_name]
    if bw_df.empty:
        return {**empty, "bowler": bowler_name}

    matches = int(bw_df["match_id"].nunique()) if "match_id" in bw_df.columns else 0
    balls = int(len(bw_df))
    runs_conceded = int(bw_df["total_runs"].sum()) if "total_runs" in bw_df.columns else 0
    wickets_df = _count_bowler_wickets(bw_df)
    wickets = int(len(wickets_df))

    overs = balls / 6.0
    economy = round(runs_conceded / overs, 2) if overs > 0 else 0.0
    bowling_sr = round(balls / wickets, 1) if wickets > 0 else 0.0

    s_w_grp = wickets_df.groupby("season_str")["wicket_kind"].count()
    all_seasons = sorted(bw_df["season_str"].dropna().unique().tolist())
    season_labels = []
    season_wickets = []
    for s in all_seasons:
        season_labels.append(str(s))
        season_wickets.append(int(s_w_grp.get(s, 0)))

    return {
        "bowler": bowler_name,
        "matches": matches,
        "wickets": wickets,
        "balls": balls,
        "runs_conceded": runs_conceded,
        "economy": economy,
        "bowling_sr": bowling_sr,
        "season_labels": season_labels,
        "season_wickets": season_wickets,
    }


def _compute_toss_analysis(sub: pd.DataFrame) -> dict:
    empty = {
        "available": False,
        "mode": "none",
        "toss_win_match_win_pct": 0.0,
        "toss_won_count": 0,
        "toss_lost_count": 0,
        "decisions": {"labels": [], "total_matches": [], "won_after_toss": [], "win_pct": []},
    }
    if sub.empty or "match_id" not in sub.columns:
        return empty

    toss_col = _find_column(sub, ["toss_winner", "toss_won_by", "toss_win"])
    win_col = _find_column(sub, ["match_winner", "winner", "winning_team"])
    dec_col = _find_column(sub, ["toss_decision", "decision"])

    if toss_col and win_col:
        cols = ["match_id", toss_col, win_col]
        if dec_col:
            cols.append(dec_col)

        m_df = sub[cols].drop_duplicates("match_id").dropna(subset=[toss_col, win_col])
        if not m_df.empty:
            m_df = m_df.copy()
            toss_series = m_df[toss_col].astype(str).str.strip()
            win_series = m_df[win_col].astype(str).str.strip()
            won_mask = toss_series == win_series

            won_cnt = int(won_mask.sum())
            total_cnt = int(len(m_df))
            lost_cnt = total_cnt - won_cnt
            overall_pct = round((won_cnt / total_cnt) * 100, 1) if total_cnt > 0 else 0.0

            m_df["won_match"] = won_mask.astype(int)
            if dec_col:
                m_df["decision_clean"] = m_df[dec_col].astype(str).str.strip().str.title()
            else:
                m_df["decision_clean"] = "All Tosses"

            dec_grp = m_df.groupby("decision_clean").agg(
                total_matches=("match_id", "count"),
                won_after_toss=("won_match", "sum"),
            )

            labels = []
            total_matches = []
            won_after_toss = []
            win_pct = []
            for idx, row in dec_grp.iterrows():
                tot = int(row["total_matches"])
                won = int(row["won_after_toss"])
                pct = round((won / tot) * 100, 1) if tot > 0 else 0.0
                labels.append(str(idx))
                total_matches.append(tot)
                won_after_toss.append(won)
                win_pct.append(pct)

            return {
                "available": True,
                "mode": "toss",
                "toss_win_match_win_pct": overall_pct,
                "toss_won_count": won_cnt,
                "toss_lost_count": lost_cnt,
                "decisions": {
                    "labels": labels,
                    "total_matches": total_matches,
                    "won_after_toss": won_after_toss,
                    "win_pct": win_pct,
                },
            }

    if "batting_team_won" in sub.columns and "batting_team" in sub.columns and "match_winner" in sub.columns:
        m_df = (
            sub[["match_id", "batting_team", "match_winner", "batting_team_won"]]
            .drop_duplicates("match_id")
            .dropna(subset=["match_winner"])
        )
        if not m_df.empty:
            bat_won = int((m_df["batting_team_won"] == 1).sum())
            total_cnt = int(len(m_df))
            bat_lost = total_cnt - bat_won
            pct = round((bat_won / total_cnt) * 100, 1) if total_cnt > 0 else 0.0
            return {
                "available": True,
                "mode": "batting_team_won",
                "toss_win_match_win_pct": pct,
                "toss_won_count": bat_won,
                "toss_lost_count": bat_lost,
                "decisions": {
                    "labels": ["Batting Team Won", "Bowling Team Won"],
                    "total_matches": [total_cnt, total_cnt],
                    "won_after_toss": [bat_won, bat_lost],
                    "win_pct": [pct, round(100.0 - pct, 1)],
                },
            }

    return empty


def _compute_runs_distribution(sub: pd.DataFrame) -> dict:
    if sub.empty or "match_id" not in sub.columns or "total_runs" not in sub.columns:
        return {"labels": [], "counts": [], "mean_match_runs": 0.0, "median_match_runs": 0.0}

    match_runs = sub.groupby("match_id")["total_runs"].sum()
    if match_runs.empty:
        return {"labels": [], "counts": [], "mean_match_runs": 0.0, "median_match_runs": 0.0}

    bucket_ranges = [
        ("<250", 0, 249),
        ("250–299", 250, 299),
        ("300–349", 300, 349),
        ("350–399", 350, 399),
        ("400–449", 400, 449),
        ("450+", 450, None),
    ]

    labels = []
    counts = []
    for label, low, high in bucket_ranges:
        if high is not None:
            cnt = int(((match_runs >= low) & (match_runs <= high)).sum())
        else:
            cnt = int((match_runs >= low).sum())
        labels.append(label)
        counts.append(cnt)

    return {
        "labels": labels,
        "counts": counts,
        "mean_match_runs": round(float(match_runs.mean()), 1),
        "median_match_runs": round(float(match_runs.median()), 1),
    }


def _compute_group_metrics(sub: pd.DataFrame, group_col: str, key_name: str, valid_wickets: pd.DataFrame) -> dict:
    empty = {
        "available": False,
        "top": {
            "labels": [],
            "matches": [],
            "total_runs": [],
            "avg_runs": [],
            "boundaries": [],
            "wickets": [],
        },
        "rows": [],
    }
    if sub.empty or group_col not in sub.columns or sub[group_col].dropna().empty:
        return empty

    wicket_set = set(valid_wickets.index) if not valid_wickets.empty else set()
    rows = []
    for name, grp_sub in sub.groupby(group_col):
        label_str = str(name).strip()
        if not label_str or label_str.lower() == "nan":
            continue
        m_cnt = int(grp_sub["match_id"].nunique())
        r_sum = int(grp_sub["total_runs"].sum())
        b_sum = int(grp_sub["is_boundary"].sum())
        w_cnt = 0
        for idx in grp_sub.index:
            if idx in wicket_set:
                w_cnt += 1
        avg_r = round(r_sum / m_cnt, 1) if m_cnt > 0 else 0.0
        row_obj = {
            key_name: label_str,
            "matches": m_cnt,
            "total_runs": r_sum,
            "avg_runs": avg_r,
            "boundaries": b_sum,
            "wickets": w_cnt,
        }
        if key_name == "venue":
            row_obj["city"] = str(grp_sub["city"].iloc[0]).strip() if "city" in grp_sub.columns else "—"
        rows.append(row_obj)

    if len(rows) == 0:
        return empty

    rows.sort(key=lambda item: item["matches"], reverse=True)
    top_10 = rows[:10]

    return {
        "available": True,
        "top": {
            "labels": [x[key_name] for x in top_10],
            "matches": [x["matches"] for x in top_10],
            "total_runs": [x["total_runs"] for x in top_10],
            "avg_runs": [x["avg_runs"] for x in top_10],
            "boundaries": [x["boundaries"] for x in top_10],
            "wickets": [x["wickets"] for x in top_10],
        },
        "rows": rows,
    }


def _generate_insights(
    sub: pd.DataFrame,
    kpis: dict,
    season_grp: pd.DataFrame,
    top_runs_s: pd.Series,
    top_wickets_s: pd.Series,
    team_rows: list[dict],
    city_rows: list[dict],
    venue_rows: list[dict],
    toss_analysis: dict,
    runs_distribution: dict,
    batter_profile: dict,
    bowler_profile: dict,
    selected_city: str | None,
    selected_venue: str | None,
) -> dict:
    if sub.empty:
        empty_msg = ["No match records match the selected filters."]
        return {
            "overview": empty_msg,
            "teams": empty_msg,
            "batting": empty_msg,
            "bowling": empty_msg,
            "city_venue": empty_msg,
            "toss_dist": empty_msg,
        }

    overview_msgs = [
        f"Covers {kpis['matches']:,} matches, {kpis['total_runs']:,} runs ({kpis['avg_runs_per_match']} runs/match), and {kpis['total_boundaries']:,} boundaries ({kpis['fours']:,} fours, {kpis['sixes']:,} sixes).",
        "Data cleaning imputes missing match_winner values via batting_team_won and standardizes city and venue names separately via first-word grouping.",
    ]
    if len(season_grp) >= 2:
        peak_season = season_grp["runs"].idxmax()
        peak_runs = int(season_grp.loc[peak_season, "runs"])
        latest_s = season_grp.index[-1]
        prev_s = season_grp.index[-2]
        prev_runs = max(int(season_grp.loc[prev_s, "runs"]), 1)
        diff_pct = round(((int(season_grp.loc[latest_s, "runs"]) - prev_runs) / prev_runs) * 100, 1)
        direction = "rose" if diff_pct >= 0 else "dropped"
        overview_msgs.append(
            f"Peak run-scoring season in view is {peak_season} ({peak_runs:,} runs); from {prev_s} to {latest_s}, total runs {direction} by {abs(diff_pct)}%."
        )

    team_msgs = []
    if len(team_rows) > 0:
        leader = team_rows[0]
        team_msgs.append(
            f"{leader['team']} leads with {leader['wins']} wins from {leader['played']} matches ({leader['win_pct']}% win rate)."
        )
        qualified = []
        for r in team_rows:
            if r["played"] >= 10:
                qualified.append(r)
        if len(qualified) > 0:
            best_pct = qualified[0]
            for r in qualified:
                if r["win_pct"] > best_pct["win_pct"]:
                    best_pct = r
            team_msgs.append(
                f"Best win percentage (min 10 matches): {best_pct['team']} at {best_pct['win_pct']}% ({best_pct['wins']}/{best_pct['played']})."
            )

    batting_msgs = []
    if not top_runs_s.empty:
        b_top = top_runs_s.index[0]
        b_val = int(top_runs_s.iloc[0])
        runner_info = ""
        if len(top_runs_s) > 1:
            gap = b_val - int(top_runs_s.iloc[1])
            runner_info = f" ({gap:,} runs ahead of #{2} {top_runs_s.index[1]})"
        batting_msgs.append(f"Top run scorer: {b_top} with {b_val:,} runs{runner_info}.")

    total_runs_safe = max(kpis["total_runs"], 1)
    boundary_share = round(((kpis["fours"] * 4 + kpis["sixes"] * 6) / total_runs_safe) * 100, 1)
    batting_msgs.append(
        f"Boundaries generate {boundary_share}% of all runs ({kpis['fours']:,} fours and {kpis['sixes']:,} sixes)."
    )
    if batter_profile and batter_profile.get("batter"):
        batting_msgs.append(
            f"Batter focus — {batter_profile['batter']}: {batter_profile['runs']:,} runs across {batter_profile['innings']} matches ({batter_profile['balls']:,} balls, SR {batter_profile['strike_rate']}, {batter_profile['boundary_run_pct']}% runs in boundaries)."
        )

    bowling_msgs = []
    if not top_wickets_s.empty:
        w_top = top_wickets_s.index[0]
        w_val = int(top_wickets_s.iloc[0])
        bowling_msgs.append(
            f"Top wicket-taker: {w_top} with {w_val:,} bowler wickets (excluding run-outs, retired hurt/out, and obstructing the field)."
        )
    bowler_bound_s = sub.groupby("bowler")["is_boundary"].sum().sort_values(ascending=False)
    if not bowler_bound_s.empty:
        bowling_msgs.append(
            f"Most boundaries conceded: {bowler_bound_s.index[0]} ({int(bowler_bound_s.iloc[0]):,} 4s + 6s)."
        )
    if bowler_profile and bowler_profile.get("bowler"):
        bowling_msgs.append(
            f"Bowler focus — {bowler_profile['bowler']}: {bowler_profile['wickets']} wickets in {bowler_profile['matches']} matches ({bowler_profile['balls']:,} balls, Econ {bowler_profile['economy']}, SR {bowler_profile['bowling_sr']})."
        )

    city_venue_msgs = []
    if len(city_rows) > 0:
        top_c = city_rows[0]
        city_venue_msgs.append(
            f"Most active city: {top_c['city']} with {top_c['matches']} matches ({top_c['avg_runs']} runs/match)."
        )
    if len(venue_rows) > 0:
        top_v = venue_rows[0]
        sample_v = []
        for v in venue_rows:
            if v["matches"] >= 5:
                sample_v.append(v)
        if len(sample_v) == 0:
            sample_v = venue_rows
        high_v = sample_v[0]
        for v in sample_v:
            if v["avg_runs"] > high_v["avg_runs"]:
                high_v = v
        city_venue_msgs.append(
            f"Most hosted venue: {top_v['venue']} ({top_v['matches']} matches); highest scoring venue (min 5 matches): {high_v['venue']} ({high_v['avg_runs']} runs/match)."
        )
    if selected_city and selected_city != "ALL":
        for c in city_rows:
            if c["city"] == selected_city:
                city_venue_msgs.append(
                    f"Filtered city ({selected_city}): {c['matches']} matches, {c['total_runs']:,} runs ({c['avg_runs']}/match), {c['boundaries']:,} boundaries, {c['wickets']:,} wickets."
                )
                break
    if selected_venue and selected_venue != "ALL":
        for v in venue_rows:
            if v["venue"] == selected_venue:
                city_venue_msgs.append(
                    f"Filtered venue ({selected_venue}): {v['matches']} matches, {v['total_runs']:,} runs ({v['avg_runs']}/match), {v['boundaries']:,} boundaries, {v['wickets']:,} wickets."
                )
                break

    toss_dist_msgs = []
    if toss_analysis.get("available"):
        if toss_analysis.get("mode") == "toss":
            toss_dist_msgs.append(
                f"Toss winners also won the match in {toss_analysis['toss_win_match_win_pct']}% of matches ({toss_analysis['toss_won_count']:,} won vs {toss_analysis['toss_lost_count']:,} lost)."
            )
            dec = toss_analysis.get("decisions", {})
            dec_labels = dec.get("labels", [])
            if len(dec_labels) > 0:
                parts = []
                for i in range(len(dec_labels)):
                    parts.append(
                        f"{dec_labels[i]}: {dec['win_pct'][i]}% win ({dec['won_after_toss'][i]}/{dec['total_matches'][i]})"
                    )
                toss_dist_msgs.append("By toss decision — " + " | ".join(parts) + ".")
        else:
            toss_dist_msgs.append(
                f"Toss columns are not in this CSV; showing match outcome split where batting_team_won == 1 occurred in {toss_analysis['toss_win_match_win_pct']}% of matches ({toss_analysis['toss_won_count']:,} vs {toss_analysis['toss_lost_count']:,})."
            )
    else:
        toss_dist_msgs.append("Match outcome and toss columns not found in this selection.")

    dist_labels = runs_distribution.get("labels", [])
    dist_counts = runs_distribution.get("counts", [])
    if len(dist_labels) > 0:
        peak_idx = 0
        for i in range(1, len(dist_counts)):
            if dist_counts[i] > dist_counts[peak_idx]:
                peak_idx = i
        toss_dist_msgs.append(
            f"Combined per-match runs average {runs_distribution['mean_match_runs']} (median {runs_distribution['median_match_runs']}), peaking in {dist_labels[peak_idx]} with {dist_counts[peak_idx]:,} matches."
        )

    return {
        "overview": overview_msgs,
        "teams": team_msgs,
        "batting": batting_msgs,
        "bowling": bowling_msgs,
        "city_venue": city_venue_msgs,
        "toss_dist": toss_dist_msgs,
    }


def get_dashboard_payload(
    df: pd.DataFrame,
    season: str | None = None,
    team: str | None = None,
    city: str | None = None,
    venue: str | None = None,
    batter: str | None = None,
    bowler: str | None = None,
) -> dict:
    sub = filter_df(df, season=season, team=team, city=city, venue=venue)
    kpis = _compute_kpis(sub)

    season_grp = (
        sub.groupby("season_str")
        .agg(
            runs=("total_runs", "sum"),
            boundaries=("is_boundary", "sum"),
            matches=("match_id", "nunique"),
        )
        .sort_index()
    )
    season_trends = {
        "labels": season_grp.index.tolist(),
        "runs": season_grp["runs"].astype(int).tolist(),
        "boundaries": season_grp["boundaries"].astype(int).tolist(),
    }

    top_runs_s = sub.groupby("batter")["batter_runs"].sum().sort_values(ascending=False).head(10)
    top_runs = {
        "labels": top_runs_s.index.tolist(),
        "values": top_runs_s.astype(int).tolist(),
    }

    top_bound_idx = (
        sub.groupby("batter")["is_boundary"].sum().sort_values(ascending=False).head(10).index
    )
    split_df = (
        sub[sub["batter"].isin(top_bound_idx) & sub["batter_runs"].isin([4, 6])]
        .groupby(["batter", "batter_runs"])
        .size()
        .unstack(fill_value=0)
        .reindex(top_bound_idx, fill_value=0)
    )
    boundary_split = {
        "labels": split_df.index.tolist(),
        "fours": split_df[4].astype(int).tolist() if 4 in split_df.columns else [0] * len(split_df),
        "sixes": split_df[6].astype(int).tolist() if 6 in split_df.columns else [0] * len(split_df),
    }

    valid_wickets = _count_bowler_wickets(sub)
    top_wickets_s = (
        valid_wickets.groupby("bowler")["wicket_kind"].count().sort_values(ascending=False).head(10)
    )
    top_wickets = {
        "labels": top_wickets_s.index.tolist(),
        "values": top_wickets_s.astype(int).tolist(),
    }

    bowler_bound_s = (
        sub.groupby("bowler")["is_boundary"].sum().sort_values(ascending=False).head(10)
    )
    bowler_boundaries = {
        "labels": bowler_bound_s.index.tolist(),
        "values": bowler_bound_s.astype(int).tolist(),
    }

    team_summary = {"labels": [], "played": [], "wins": [], "win_pct": [], "rows": []}
    if {"team1", "team2", "match_winner"}.issubset(sub.columns) and not sub.empty:
        matches_df = sub[["match_id", "team1", "team2", "match_winner"]].drop_duplicates("match_id")
        played = pd.concat([matches_df["team1"], matches_df["team2"]]).value_counts()
        wins = matches_df["match_winner"].value_counts()
        t_df = pd.DataFrame({"played": played, "wins": wins}).fillna(0).astype(int)
        t_df["win_pct"] = ((t_df["wins"] / t_df["played"].replace(0, 1)) * 100).round(1)
        t_df = t_df.sort_values(["wins", "win_pct"], ascending=False)

        team_rows = []
        for idx, row in t_df.iterrows():
            team_rows.append(
                {
                    "team": idx,
                    "played": int(row["played"]),
                    "wins": int(row["wins"]),
                    "win_pct": float(row["win_pct"]),
                }
            )

        team_summary = {
            "labels": t_df.index.tolist(),
            "played": t_df["played"].tolist(),
            "wins": t_df["wins"].tolist(),
            "win_pct": t_df["win_pct"].tolist(),
            "rows": team_rows,
        }

    city_block = _compute_group_metrics(sub, "city", "city", valid_wickets)
    venue_block = _compute_group_metrics(sub, "venue", "venue", valid_wickets)

    default_batter = (
        batter
        if (batter and batter != "ALL")
        else (top_runs_s.index[0] if not top_runs_s.empty else None)
    )
    default_bowler = (
        bowler
        if (bowler and bowler != "ALL")
        else (top_wickets_s.index[0] if not top_wickets_s.empty else None)
    )

    batter_profile = _compute_batter_profile(sub, default_batter)
    bowler_profile = _compute_bowler_profile(sub, default_bowler)
    toss_analysis = _compute_toss_analysis(sub)
    runs_distribution = _compute_runs_distribution(sub)

    insights = _generate_insights(
        sub=sub,
        kpis=kpis,
        season_grp=season_grp,
        top_runs_s=top_runs_s,
        top_wickets_s=top_wickets_s,
        team_rows=team_summary["rows"],
        city_rows=city_block["rows"],
        venue_rows=venue_block["rows"],
        toss_analysis=toss_analysis,
        runs_distribution=runs_distribution,
        batter_profile=batter_profile,
        bowler_profile=bowler_profile,
        selected_city=city,
        selected_venue=venue,
    )

    return {
        "kpis": kpis,
        "season_trends": season_trends,
        "top_runs": top_runs,
        "boundary_split": boundary_split,
        "top_wickets": top_wickets,
        "bowler_boundaries": bowler_boundaries,
        "teams": team_summary,
        "cities": city_block,
        "venues": venue_block,
        "batter_profile": batter_profile,
        "bowler_profile": bowler_profile,
        "toss_analysis": toss_analysis,
        "runs_distribution": runs_distribution,
        "insights": insights,
    }