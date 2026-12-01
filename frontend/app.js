const API_BASE = "http://127.0.0.1:8000/api";
let cachedTeamRows = [];
let cachedCityRows = [];
let cachedVenueRows = [];

const PALETTE = {
  blue: "#0284c7",
  amber: "#d97706",
  green: "#059669",
  purple: "#7c3aed",
  red: "#dc2626",
};

const baseLayout = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { color: "#334155", family: "Inter, system-ui, -apple-system, sans-serif", size: 12 },
  margin: { t: 32, r: 20, b: 105, l: 55 },
  xaxis: { gridcolor: "#e2e8f0", linecolor: "#cbd5e1", tickangle: -32 },
  yaxis: { gridcolor: "#e2e8f0", linecolor: "#cbd5e1" },
};

const plotConfig = { responsive: true, displayModeBar: true };

function getMaxValue(values) {
  if (!values || values.length === 0) {
    return 10;
  }
  let maxVal = 0;
  for (let i = 0; i < values.length; i++) {
    const num = Number(values[i]);
    if (!Number.isNaN(num) && num > maxVal) {
      maxVal = num;
    }
  }
  return maxVal > 0 ? maxVal : 10;
}

function yHeadroomLayout(values, extra = {}) {
  const maxVal = getMaxValue(values);
  return {
    ...baseLayout,
    ...extra,
    yaxis: {
      ...baseLayout.yaxis,
      ...(extra.yaxis || {}),
      range: [0, maxVal * 1.15],
    },
  };
}

function safeRender(label, fn) {
  try {
    fn();
  } catch (err) {
    console.error("Render error in " + label + ":", err);
  }
}

function populateSelect(id, items) {
  const select = document.getElementById(id);
  if (!select || !items) {
    return;
  }
  for (let i = 0; i < items.length; i++) {
    const opt = document.createElement("option");
    opt.value = items[i];
    opt.textContent = items[i];
    select.appendChild(opt);
  }
}

async function initFilters() {
  try {
    const res = await fetch(`${API_BASE}/filters`);
    if (!res.ok) {
      throw new Error(`Filters API failed: ${res.status}`);
    }
    const data = await res.json();

    populateSelect("seasonFilter", data.seasons || []);
    populateSelect("teamFilter", data.teams || []);
    populateSelect("cityFilter", data.cities || []);
    populateSelect("venueFilter", data.venues || []);
    populateSelect("batterSelect", data.batters || []);
    populateSelect("bowlerSelect", data.bowlers || []);
  } catch (err) {
    console.error("Failed to load filters:", err);
  }
}

function renderInsightList(elementId, messages) {
  const ul = document.getElementById(elementId);
  if (!ul) {
    return;
  }
  const list = messages && messages.length > 0 ? messages : ["No insights available for this filter."];
  let html = "";
  for (let i = 0; i < list.length; i++) {
    html += `<li>${list[i]}</li>`;
  }
  ul.innerHTML = html;
}

function renderTeamTable(rows) {
  const tbody = document.querySelector("#teamTable tbody");
  if (!tbody) {
    return;
  }
  const safeRows = rows || [];
  let html = "";
  for (let i = 0; i < safeRows.length; i++) {
    const r = safeRows[i];
    html += `<tr><td>${r.team}</td><td>${r.played}</td><td>${r.wins}</td><td>${r.win_pct}%</td></tr>`;
  }
  tbody.innerHTML = html;
}

function renderCityTable(rows) {
  const tbody = document.querySelector("#cityTable tbody");
  if (!tbody) {
    return;
  }
  const safeRows = rows || [];
  let html = "";
  for (let i = 0; i < safeRows.length; i++) {
    const r = safeRows[i];
    html += `<tr><td>${r.city}</td><td>${r.matches}</td><td>${Number(r.total_runs).toLocaleString()}</td><td>${r.avg_runs}</td><td>${Number(r.boundaries).toLocaleString()}</td><td>${Number(r.wickets).toLocaleString()}</td></tr>`;
  }
  tbody.innerHTML = html;
}

function renderVenueTable(rows) {
  const tbody = document.querySelector("#venueTable tbody");
  if (!tbody) {
    return;
  }
  const safeRows = rows || [];
  let html = "";
  for (let i = 0; i < safeRows.length; i++) {
    const r = safeRows[i];
    html += `<tr><td>${r.venue}</td><td>${r.city || "—"}</td><td>${r.matches}</td><td>${Number(r.total_runs).toLocaleString()}</td><td>${r.avg_runs}</td><td>${Number(r.boundaries).toLocaleString()}</td><td>${Number(r.wickets).toLocaleString()}</td></tr>`;
  }
  tbody.innerHTML = html;
}

function renderBatterProfile(bp) {
  if (!bp) {
    return;
  }
  document.getElementById("batStatInnings").textContent = Number(bp.innings || 0).toLocaleString();
  document.getElementById("batStatRuns").textContent = Number(bp.runs || 0).toLocaleString();
  document.getElementById("batStatBalls").textContent = Number(bp.balls || 0).toLocaleString();
  document.getElementById("batStatSR").textContent = bp.strike_rate || 0;
  document.getElementById("batStatBounds").textContent = `${bp.fours || 0} / ${bp.sixes || 0}`;
  document.getElementById("batStatPct").textContent = `${bp.boundary_run_pct || 0}%`;

  const sLabels = bp.season_labels || [];
  const sRuns = bp.season_runs || [];
  Plotly.newPlot(
    "batterSeasonPlot",
    [{
      x: sLabels,
      y: sRuns,
      type: "scatter",
      mode: "lines+markers+text",
      text: sRuns,
      textposition: "top center",
      line: { color: PALETTE.blue, width: 3 },
      marker: { size: 7 },
    }],
    yHeadroomLayout(sRuns, {
      xaxis: { ...baseLayout.xaxis, type: "category" },
    }),
    plotConfig
  );
}

function renderBowlerProfile(bwp) {
  if (!bwp) {
    return;
  }
  document.getElementById("bowlStatMatches").textContent = Number(bwp.matches || 0).toLocaleString();
  document.getElementById("bowlStatWickets").textContent = Number(bwp.wickets || 0).toLocaleString();
  document.getElementById("bowlStatBalls").textContent = Number(bwp.balls || 0).toLocaleString();
  document.getElementById("bowlStatRuns").textContent = Number(bwp.runs_conceded || 0).toLocaleString();
  document.getElementById("bowlStatEcon").textContent = bwp.economy || 0;
  document.getElementById("bowlStatSR").textContent = bwp.bowling_sr || 0;

  const sLabels = bwp.season_labels || [];
  const sWickets = bwp.season_wickets || [];
  Plotly.newPlot(
    "bowlerSeasonPlot",
    [{
      x: sLabels,
      y: sWickets,
      text: sWickets,
      textposition: "outside",
      type: "bar",
      marker: { color: PALETTE.purple },
    }],
    yHeadroomLayout(sWickets, {
      xaxis: { ...baseLayout.xaxis, type: "category" },
    }),
    plotConfig
  );
}

function renderCityAndVenueSection(citiesData, venuesData) {
  const tc = citiesData && citiesData.top ? citiesData.top : null;
  if (!citiesData || !citiesData.available || !tc || !tc.labels || tc.labels.length === 0) {
    cachedCityRows = [];
    renderCityTable([]);
    const msg = "<p style='padding:16px;color:#64748b'>City column not found in dataset for this selection.</p>";
    for (const id of ["cityMatchesPlot", "cityAvgRunsPlot"]) {
      const el = document.getElementById(id);
      if (el) {
        el.innerHTML = msg;
      }
    }
  } else {
    Plotly.newPlot(
      "cityMatchesPlot",
      [{
        x: tc.labels,
        y: tc.matches,
        text: tc.matches,
        textposition: "outside",
        type: "bar",
        marker: { color: PALETTE.blue },
      }],
      yHeadroomLayout(tc.matches),
      plotConfig
    );

    const cityAvgLabels = [];
    for (let i = 0; i < tc.avg_runs.length; i++) {
      cityAvgLabels.push(Number(tc.avg_runs[i]).toFixed(1));
    }

    Plotly.newPlot(
      "cityAvgRunsPlot",
      [{
        x: tc.labels,
        y: tc.avg_runs,
        text: cityAvgLabels,
        textposition: "outside",
        type: "bar",
        marker: { color: PALETTE.green },
      }],
      yHeadroomLayout(tc.avg_runs),
      plotConfig
    );

    cachedCityRows = citiesData.rows || [];
    renderCityTable(cachedCityRows);
  }

  const tv = venuesData && venuesData.top ? venuesData.top : null;
  if (!venuesData || !venuesData.available || !tv || !tv.labels || tv.labels.length === 0) {
    cachedVenueRows = [];
    renderVenueTable([]);
    const msg = "<p style='padding:16px;color:#64748b'>Venue column not found in dataset for this selection.</p>";
    for (const id of ["venueMatchesPlot", "venueAvgRunsPlot"]) {
      const el = document.getElementById(id);
      if (el) {
        el.innerHTML = msg;
      }
    }
  } else {
    Plotly.newPlot(
      "venueMatchesPlot",
      [{
        x: tv.labels,
        y: tv.matches,
        text: tv.matches,
        textposition: "outside",
        type: "bar",
        marker: { color: PALETTE.amber },
      }],
      yHeadroomLayout(tv.matches),
      plotConfig
    );

    const venueAvgLabels = [];
    for (let i = 0; i < tv.avg_runs.length; i++) {
      venueAvgLabels.push(Number(tv.avg_runs[i]).toFixed(1));
    }

    Plotly.newPlot(
      "venueAvgRunsPlot",
      [{
        x: tv.labels,
        y: tv.avg_runs,
        text: venueAvgLabels,
        textposition: "outside",
        type: "bar",
        marker: { color: PALETTE.purple },
      }],
      yHeadroomLayout(tv.avg_runs),
      plotConfig
    );

    cachedVenueRows = venuesData.rows || [];
    renderVenueTable(cachedVenueRows);
  }
}

function renderTossAndDistribution(data) {
  const distMsgs = data && data.insights ? data.insights.toss_dist : [];
  renderInsightList("insightTossDist", distMsgs);

  const ta = data ? data.toss_analysis : null;
  const outcomeEl = document.getElementById("tossOutcomePlot");
  const decisionEl = document.getElementById("tossDecisionPlot");

  if (ta && ta.available) {
    const firstLabel = ta.mode === "toss" ? "Toss Winner Won Match" : "Batting Team Won";
    const secondLabel = ta.mode === "toss" ? "Toss Winner Lost Match" : "Bowling Team Won";

    if (outcomeEl) {
      Plotly.newPlot(
        outcomeEl,
        [{
          labels: [firstLabel, secondLabel],
          values: [ta.toss_won_count, ta.toss_lost_count],
          type: "pie",
          hole: 0.42,
          marker: { colors: [PALETTE.green, PALETTE.amber] },
          textinfo: "label+percent+value",
        }],
        {
          ...baseLayout,
          margin: { t: 24, r: 20, b: 30, l: 20 },
          xaxis: { showgrid: false, zeroline: false, showticklabels: false },
          yaxis: { showgrid: false, zeroline: false, showticklabels: false },
        },
        plotConfig
      );
    }

    if (decisionEl) {
      const dec = ta.decisions || { labels: [], win_pct: [] };
      const pctTexts = [];
      for (let i = 0; i < dec.win_pct.length; i++) {
        pctTexts.push(`${dec.win_pct[i]}%`);
      }
      Plotly.newPlot(
        decisionEl,
        [{
          x: dec.labels,
          y: dec.win_pct,
          text: pctTexts,
          textposition: "outside",
          type: "bar",
          marker: { color: PALETTE.blue },
        }],
        {
          ...baseLayout,
          xaxis: { ...baseLayout.xaxis, tickangle: 0 },
          yaxis: { ...baseLayout.yaxis, range: [0, 112] },
        },
        plotConfig
      );
    }
  } else {
    if (outcomeEl) {
      outcomeEl.innerHTML =
        "<p style='padding:16px;color:#64748b'>Outcome columns not found in dataset for this selection.</p>";
    }
    if (decisionEl) {
      decisionEl.innerHTML =
        "<p style='padding:16px;color:#64748b'>Decision outcome data not available for this selection.</p>";
    }
  }

  const rd = data ? data.runs_distribution : null;
  const distEl = document.getElementById("runsDistPlot");
  if (distEl) {
    if (rd && rd.labels && rd.labels.length > 0) {
      Plotly.newPlot(
        distEl,
        [{
          x: rd.labels,
          y: rd.counts,
          text: rd.counts,
          textposition: "outside",
          type: "bar",
          marker: { color: PALETTE.purple },
        }],
        yHeadroomLayout(rd.counts, {
          xaxis: { ...baseLayout.xaxis, tickangle: 0 },
        }),
        plotConfig
      );
    } else {
      distEl.innerHTML =
        "<p style='padding:16px;color:#64748b'>No per-match run distribution data for this selection.</p>";
    }
  }
}

function resizeActiveTabPlots() {
  const activePanel = document.querySelector(".tab-panel.active");
  if (!activePanel) {
    return;
  }
  const boxes = activePanel.querySelectorAll(".plot-box");
  for (let i = 0; i < boxes.length; i++) {
    if (boxes[i].data) {
      Plotly.Plots.resize(boxes[i]);
    }
  }
}

async function refreshDashboard() {
  try {
    const season = document.getElementById("seasonFilter").value;
    const team = document.getElementById("teamFilter").value;
    const city = document.getElementById("cityFilter").value;
    const venue = document.getElementById("venueFilter").value;
    const batter = document.getElementById("batterSelect").value;
    const bowler = document.getElementById("bowlerSelect").value;

    const params = new URLSearchParams({ season, team, city, venue, batter, bowler });
    const res = await fetch(`${API_BASE}/dashboard?${params}`);
    if (!res.ok) {
      throw new Error(`Dashboard API failed: ${res.status}`);
    }
    const data = await res.json();

    safeRender("kpis", () => {
      document.getElementById("kpiMatches").textContent = Number(data.kpis.matches).toLocaleString();
      document.getElementById("kpiRuns").textContent = Number(data.kpis.total_runs).toLocaleString();
      document.getElementById("kpiAvgRuns").textContent = `${data.kpis.avg_runs_per_match} avg / match`;
      document.getElementById("kpiWickets").textContent = Number(data.kpis.total_wickets).toLocaleString();
      document.getElementById("kpiBoundaries").textContent = Number(data.kpis.total_boundaries).toLocaleString();
      document.getElementById("kpiSplit").textContent =
        `${Number(data.kpis.fours).toLocaleString()} Fours • ${Number(data.kpis.sixes).toLocaleString()} Sixes`;
    });

    safeRender("insights", () => {
      renderInsightList("insightOverview", data.insights ? data.insights.overview : []);
      renderInsightList("insightTeams", data.insights ? data.insights.teams : []);
      renderInsightList("insightBatting", data.insights ? data.insights.batting : []);
      renderInsightList("insightBowling", data.insights ? data.insights.bowling : []);
      renderInsightList("insightCityVenue", data.insights ? data.insights.city_venue : []);
    });

    safeRender("overview", () => {
      Plotly.newPlot(
        "seasonRunsPlot",
        [{
          x: data.season_trends.labels,
          y: data.season_trends.runs,
          type: "scatter",
          mode: "lines+markers+text",
          text: data.season_trends.runs,
          textposition: "top center",
          line: { color: PALETTE.blue, width: 3 },
          marker: { size: 7 },
        }],
        yHeadroomLayout(data.season_trends.runs, {
          xaxis: { ...baseLayout.xaxis, type: "category" },
        }),
        plotConfig
      );

      Plotly.newPlot(
        "seasonBoundPlot",
        [{
          x: data.season_trends.labels,
          y: data.season_trends.boundaries,
          type: "scatter",
          mode: "lines+markers+text",
          text: data.season_trends.boundaries,
          textposition: "top center",
          line: { color: PALETTE.amber, width: 3 },
          marker: { size: 7 },
        }],
        yHeadroomLayout(data.season_trends.boundaries, {
          xaxis: { ...baseLayout.xaxis, type: "category" },
        }),
        plotConfig
      );
    });

    safeRender("teams", () => {
      const maxPlayed = getMaxValue(data.teams ? data.teams.played : []);
      Plotly.newPlot(
        "teamPlayedWinPlot",
        [
          { x: data.teams.labels, y: data.teams.played, name: "Played", type: "bar", marker: { color: PALETTE.blue } },
          { x: data.teams.labels, y: data.teams.wins, name: "Wins", type: "bar", marker: { color: PALETTE.amber } },
        ],
        {
          ...baseLayout,
          barmode: "group",
          legend: { orientation: "h", y: 1.14 },
          yaxis: { ...baseLayout.yaxis, range: [0, maxPlayed * 1.15] },
        },
        plotConfig
      );

      const winPctLabels = [];
      for (let i = 0; i < data.teams.win_pct.length; i++) {
        winPctLabels.push(`${data.teams.win_pct[i]}%`);
      }

      Plotly.newPlot(
        "teamWinPctPlot",
        [{
          x: data.teams.labels,
          y: data.teams.win_pct,
          text: winPctLabels,
          textposition: "outside",
          type: "bar",
          marker: { color: PALETTE.green },
        }],
        { ...baseLayout, yaxis: { ...baseLayout.yaxis, range: [0, 112] } },
        plotConfig
      );

      cachedTeamRows = data.teams.rows || [];
      renderTeamTable(cachedTeamRows);
    });

    safeRender("batting", () => {
      Plotly.newPlot(
        "topRunsPlot",
        [{
          x: data.top_runs.labels,
          y: data.top_runs.values,
          text: data.top_runs.values,
          textposition: "outside",
          type: "bar",
          marker: { color: PALETTE.blue },
        }],
        yHeadroomLayout(data.top_runs.values),
        plotConfig
      );

      const combinedBoundaries = [];
      for (let i = 0; i < data.boundary_split.labels.length; i++) {
        const f = data.boundary_split.fours[i] || 0;
        const s = data.boundary_split.sixes[i] || 0;
        combinedBoundaries.push(f + s);
      }

      Plotly.newPlot(
        "boundarySplitPlot",
        [
          { x: data.boundary_split.labels, y: data.boundary_split.fours, name: "Fours (4s)", type: "bar", marker: { color: PALETTE.blue } },
          { x: data.boundary_split.labels, y: data.boundary_split.sixes, name: "Sixes (6s)", type: "bar", marker: { color: PALETTE.amber } },
        ],
        yHeadroomLayout(combinedBoundaries, {
          barmode: "stack",
          legend: { orientation: "h", y: 1.14 },
        }),
        plotConfig
      );

      renderBatterProfile(data.batter_profile);
    });

    safeRender("bowling", () => {
      Plotly.newPlot(
        "topWicketsPlot",
        [{
          x: data.top_wickets.labels,
          y: data.top_wickets.values,
          text: data.top_wickets.values,
          textposition: "outside",
          type: "bar",
          marker: { color: PALETTE.purple },
        }],
        yHeadroomLayout(data.top_wickets.values),
        plotConfig
      );

      Plotly.newPlot(
        "bowlerBoundPlot",
        [{
          x: data.bowler_boundaries.labels,
          y: data.bowler_boundaries.values,
          text: data.bowler_boundaries.values,
          textposition: "outside",
          type: "bar",
          marker: { color: PALETTE.red },
        }],
        yHeadroomLayout(data.bowler_boundaries.values),
        plotConfig
      );

      renderBowlerProfile(data.bowler_profile);
    });

    safeRender("city-venue", () => renderCityAndVenueSection(data.cities, data.venues));
    safeRender("toss-dist", () => renderTossAndDistribution(data));

    resizeActiveTabPlots();
  } catch (err) {
    console.error("Dashboard fetch failed:", err);
    renderInsightList("insightTossDist", [
      `Could not load data from ${API_BASE}. Check that uvicorn is running on port 8000.`,
    ]);
  }
}

const changeIds = ["seasonFilter", "teamFilter", "cityFilter", "venueFilter", "batterSelect", "bowlerSelect"];
for (let i = 0; i < changeIds.length; i++) {
  const el = document.getElementById(changeIds[i]);
  if (el) {
    el.addEventListener("change", refreshDashboard);
  }
}

const resetBtn = document.getElementById("resetBtn");
if (resetBtn) {
  resetBtn.addEventListener("click", () => {
    document.getElementById("seasonFilter").value = "ALL";
    document.getElementById("teamFilter").value = "ALL";
    document.getElementById("cityFilter").value = "ALL";
    document.getElementById("venueFilter").value = "ALL";
    document.getElementById("batterSelect").value = "ALL";
    document.getElementById("bowlerSelect").value = "ALL";
    refreshDashboard();
  });
}

const teamSearch = document.getElementById("teamSearch");
if (teamSearch) {
  teamSearch.addEventListener("input", (e) => {
    const q = e.target.value.toLowerCase();
    const filtered = [];
    for (let i = 0; i < cachedTeamRows.length; i++) {
      if (cachedTeamRows[i].team.toLowerCase().includes(q)) {
        filtered.push(cachedTeamRows[i]);
      }
    }
    renderTeamTable(filtered);
  });
}

const citySearch = document.getElementById("citySearch");
if (citySearch) {
  citySearch.addEventListener("input", (e) => {
    const q = e.target.value.toLowerCase();
    const filtered = [];
    for (let i = 0; i < cachedCityRows.length; i++) {
      if (cachedCityRows[i].city.toLowerCase().includes(q)) {
        filtered.push(cachedCityRows[i]);
      }
    }
    renderCityTable(filtered);
  });
}

const venueSearch = document.getElementById("venueSearch");
if (venueSearch) {
  venueSearch.addEventListener("input", (e) => {
    const q = e.target.value.toLowerCase();
    const filtered = [];
    for (let i = 0; i < cachedVenueRows.length; i++) {
      const vMatch = cachedVenueRows[i].venue.toLowerCase().includes(q);
      const cMatch = (cachedVenueRows[i].city || "").toLowerCase().includes(q);
      if (vMatch || cMatch) {
        filtered.push(cachedVenueRows[i]);
      }
    }
    renderVenueTable(filtered);
  });
}

const tabButtons = document.querySelectorAll(".tab-btn");
for (let i = 0; i < tabButtons.length; i++) {
  tabButtons[i].addEventListener("click", () => {
    for (let j = 0; j < tabButtons.length; j++) {
      tabButtons[j].classList.remove("active");
    }
    const panels = document.querySelectorAll(".tab-panel");
    for (let j = 0; j < panels.length; j++) {
      panels[j].classList.remove("active");
    }
    tabButtons[i].classList.add("active");
    const targetPanel = document.getElementById(`tab-${tabButtons[i].dataset.tab}`);
    if (targetPanel) {
      targetPanel.classList.add("active");
    }
    resizeActiveTabPlots();
  });
}

(async () => {
  await initFilters();
  await refreshDashboard();
})();