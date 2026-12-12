import calendar
from html import escape
from pathlib import Path

import pandas as pd
import re
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Ibibo Weather Intelligence", page_icon="🌍",
                   layout="wide", initial_sidebar_state="expanded")

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "results"
PAGES = ["🏠 Overview", "🌡️ Temperature", "🌧️ Rainfall", "✈️ Travel Insights",
         "🛡️ Travel Risk Alerts", "🏆 Weather Comfort",
         "🗂️ Data Quality", "⚡ Optimization", "🏁 Summary"]
CYAN, BLUE, VIOLET, ORANGE = "#35e6ff", "#3d6bff", "#a566ff", "#ff9f43"
# Verified project figures for the optimization section
OPT = dict(total=44, used=4, rows=1200, seconds=11.9)

st.session_state.setdefault("page", PAGES[0])
st.session_state.setdefault("present", False)
present = st.session_state.present

st.markdown("""<style>
.stApp{background:radial-gradient(900px 500px at 85% -5%,#3b1d78aa,transparent),radial-gradient(900px 600px at 0% 30%,#0b4a9a99,transparent),#040a1c;color:#eef4ff}
[data-testid="stHeader"]{background:transparent}.block-container{max-width:1600px;padding-top:2.5rem}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#06112a,#0b1944);border-right:1px solid #35e6ff44}
[data-testid="stSidebar"] *{color:#eef4ff}
[data-testid="stSidebar"] [role=radiogroup] label{width:100%;padding:11px 14px;border-radius:12px;border-left:3px solid transparent;transition:.25s}
[data-testid="stSidebar"] [role=radiogroup] label:hover{transform:translateX(6px);background:#35e6ff18}
[data-testid="stSidebar"] [role=radiogroup] label:has(input:checked){background:linear-gradient(90deg,#3d6bff88,#a566ff33);border-left-color:#35e6ff;animation:glow 2.4s infinite}
.hero{position:relative;overflow:hidden;border-radius:24px;padding:46px 20px;text-align:center;margin-bottom:14px;border:1px solid #35e6ff55;background:linear-gradient(110deg,#0b1d51,#3a2a8a,#0e6f9e,#4b1f77,#0b1d51);background-size:300% 100%;animation:sky 16s ease-in-out infinite}
.hero h1,.hero p{position:relative;z-index:2;margin:0;color:#fff;text-shadow:0 3px 18px #000a}
.hero i{position:absolute;font-style:normal}.cl{left:0;font-size:3.2rem;opacity:.5;animation:drift 30s linear infinite}
.pl{font-size:2rem;animation:fly 11s linear infinite}.sun{right:4%;top:14%;font-size:3rem;animation:spin 14s linear infinite}
.rain{position:absolute;inset:0;opacity:.2;background:linear-gradient(104deg,transparent 48%,#bfe6ff 50%,transparent 52%) 0 0/40px 80px;animation:rain 1.1s linear infinite}
.banner{display:flex;gap:18px;align-items:center;padding:20px 24px;border-radius:20px;margin-bottom:14px;border:1px solid #35e6ff55;background:linear-gradient(100deg,#12306f,#35206f,#0d4a6e);background-size:200% 100%;animation:sky 10s infinite}
.banner span{font-size:3rem;animation:bob 2.6s ease-in-out infinite}.banner b{font-size:1.7rem;display:block}
[class*="st-key-panel"]{background:#0c1a4099;backdrop-filter:blur(10px);border:1px solid #35e6ff40!important;border-radius:18px;padding:16px;animation:rise .7s both;transition:box-shadow .3s,border-color .3s}
[class*="st-key-panel"]:hover{box-shadow:0 12px 40px #35e6ff33;border-color:#35e6ffaa!important}
.card{position:relative;overflow:hidden;border-radius:18px;padding:20px;border:1px solid #a566ff88;background:linear-gradient(135deg,#3d6bff33,#a566ff33);margin-bottom:10px}
.card:after{content:"";position:absolute;top:0;bottom:0;width:60px;background:#ffffff18;transform:skewX(-20deg);animation:shine 4s infinite}
.card b{font-size:2rem;display:block}
.thermo{height:170px;width:34px;border:2px solid #eef4ff88;border-radius:20px;display:flex;align-items:flex-end;overflow:hidden;margin:auto}
.thermo div{width:100%;background:linear-gradient(0deg,#3d6bff,#35e6ff,#ff9f43);animation:fill 1.6s both}
@property --p{syntax:"<number>";inherits:false;initial-value:0}
.ring{width:200px;height:200px;border-radius:50%;margin:auto;display:grid;place-items:center;--p:0;background:radial-gradient(#0a1535 62%,transparent 63%),conic-gradient(#35e6ff calc(var(--p)*1%),#ffffff18 0);animation:ring 2s ease-out forwards;font-size:1.8rem;font-weight:700}
.bar{height:10px;background:#ffffff18;border-radius:8px;margin:4px 0 12px;overflow:hidden}.bar div{height:100%;background:linear-gradient(90deg,#ff9f43,#a566ff);animation:grow 1.5s both}
.cols{display:grid;grid-template-columns:repeat(11,1fr);gap:7px}.cols div{aspect-ratio:1;border-radius:6px;background:#ffffff1c;animation:pop .5s both}.cols div.on{background:#35e6ff;animation:pop .5s both,glow 1.6s 1s infinite}
.fx{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:0}.fx i{position:absolute;font-style:normal;opacity:.22}
.js-plotly-plot .barlayer path{transform-box:fill-box;transform-origin:bottom;animation:up 1.2s both}
.js-plotly-plot .scatterlayer .point{animation:fade 1.5s both}
@keyframes rise{from{opacity:0;translate:0 22px}}@keyframes sky{50%{background-position:100% 50%}}
@keyframes drift{from{transform:translateX(-200px)}to{transform:translateX(1600px)}}
@keyframes fly{from{left:-8%;top:65%}to{left:108%;top:8%}}@keyframes spin{to{transform:rotate(360deg)}}
@keyframes rain{to{background-position:-40px 160px}}@keyframes bob{50%{transform:translateY(-9px)}}
@keyframes glow{50%{box-shadow:0 0 20px #35e6ff88}}@keyframes shine{from{left:-30%}60%,to{left:130%}}
@keyframes fill{from{height:0}}@keyframes ring{to{--p:var(--to)}}@keyframes grow{from{width:0}}
@keyframes pop{from{transform:scale(0)}}@keyframes up{from{transform:scaleY(0)}}@keyframes fade{from{opacity:0}}
@keyframes fall{from{top:-5%}to{top:105%}}@keyframes float{from{top:105%}to{top:-5%}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.fx,.pl,.cl,.rain{display:none}.ring{--p:var(--to)}}
</style>""", unsafe_allow_html=True)

if present:
    st.markdown("""<style>[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stHeader"]{display:none}
html{font-size:19px}.block-container{max-width:100%;padding-top:1rem}</style>""", unsafe_allow_html=True)


# ---------- data ----------
@st.cache_data
def load(path):
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def load_cities():
    """Load city coordinates from normal CSV or a Markdown pipe-table export."""
    from io import StringIO

    candidates = [BASE / "data" / "raw" / "cities.csv", BASE / "cities.csv"]
    path = next((p for p in candidates if p.exists()), None)
    if path is None:
        return pd.DataFrame(columns=["city", "latitude", "longitude"])

    raw = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    if not raw:
        return pd.DataFrame(columns=["city", "latitude", "longitude"])

    # Markdown tables contain leading/trailing pipes and a separator row.
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    pipe_table = lines and "|" in lines[0]
    if pipe_table:
        cleaned_lines = []
        for line in lines:
            line = line.strip().strip("|")
            # Skip Markdown separator rows such as | --- | ---: |
            cells = [cell.strip() for cell in line.split("|")]
            if cells and all(re.fullmatch(r":?-{2,}:?", cell or "-") for cell in cells):
                continue
            cleaned_lines.append(",".join('"' + cell.replace('"', '""') + '"' for cell in cells))
        frame = pd.read_csv(StringIO("\n".join(cleaned_lines)), skipinitialspace=True)
    else:
        frame = pd.read_csv(path, skipinitialspace=True, encoding="utf-8-sig")

    def clean_header(value):
        value = str(value).replace("\ufeff", "").strip().strip("|").strip().lower()
        return re.sub(r"[^a-z0-9]+", "_", value).strip("_")

    frame.columns = [clean_header(c) for c in frame.columns]
    aliases = {
        "city": {"city", "city_name", "name"},
        "latitude": {"latitude", "lat"},
        "longitude": {"longitude", "lon", "lng", "long"},
    }
    rename = {}
    for target, choices in aliases.items():
        found = next((c for c in frame.columns if c in choices), None)
        if found is not None:
            rename[found] = target
    frame = frame.rename(columns=rename)

    required = {"city", "latitude", "longitude"}
    if not required.issubset(frame.columns):
        return pd.DataFrame(columns=["city", "latitude", "longitude"])

    frame = frame[["city", "latitude", "longitude"]].copy()
    frame["city"] = frame["city"].astype(str).str.strip().str.strip("|")
    frame["latitude"] = pd.to_numeric(frame["latitude"], errors="coerce")
    frame["longitude"] = pd.to_numeric(frame["longitude"], errors="coerce")
    frame = frame.dropna(subset=["latitude", "longitude"])
    frame = frame[
        frame["city"].str.lower().ne("city")
        & frame["city"].str.len().gt(0)
        & frame["latitude"].between(-90, 90)
        & frame["longitude"].between(-180, 180)
    ]
    return frame.reset_index(drop=True)


# Load all project result files after defining the loaders.
temp = load(RESULTS / "requirement_A" / "coolest_timeslot_by_city.csv")
dry = load(RESULTS / "requirement_B" / "consecutive_dry_months_details.csv")
dry_cities = load(RESULTS / "requirement_B" / "cities_with_consecutive_dry_months.csv")
travel = load(RESULTS / "industry_analysis" / "best_travel_month_by_city.csv")
monthly = load(RESULTS / "industry_analysis" / "monthly_city_weather_analysis.csv")
fill = load(RESULTS / "fill_rate" / "fill_rate_report.csv")
cleaning = load(RESULTS / "data_cleaning" / "data_cleaning_report.csv")
optim = load(RESULTS / "optimization" / "optimization_report.csv")
risk = load(RESULTS / "advanced_insights" / "travel_risk_alerts.csv")
comfort = load(RESULTS / "advanced_insights" / "weather_comfort_scores.csv")
best_comfort = load(RESULTS / "advanced_insights" / "best_comfort_month_by_city.csv")
cities = load_cities()


def col(df, *words):
    return next((c for w in words for c in df.columns if w in c.lower()), None)


def report_value(df, word):
    """Find a value in a long (name, value) or wide report."""
    c = col(df, word)
    if c and len(df):
        return df[c].iloc[0]
    if df.shape[1] >= 2:
        hit = df[df.iloc[:, 0].astype(str).str.lower().str.contains(word)]
        if len(hit):
            return hit.iloc[0, 1]
    return None


has_fill = {"Column_Name", "Fill_Rate_Percentage", "Missing_Records", "Total_Records"} <= set(fill.columns)
records = int(fill["Total_Records"].max()) if has_fill else None
fill_avg = float(fill["Fill_Rate_Percentage"].mean()) if has_fill else None
missing = int(fill["Missing_Records"].sum()) if has_fill else None
clean = report_value(cleaning, "cleanliness")
clean = float(str(clean).replace("%", "")) if clean is not None else None


# ---------- helpers ----------
def html(s):
    st.markdown(s, unsafe_allow_html=True)


def panel(key, title):
    box = st.container(border=True, key=f"panel_{key}")
    box.subheader(title)
    return box


def table(df):
    st.dataframe(df, hide_index=True, width="stretch")


def show(fig, key, height=340):
    fig.update_layout(template="plotly_dark", height=height * (1.2 if present else 1),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=10, r=10, t=10, b=10),
                      font=dict(size=16 if present else 12))
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})


def counters(items):
    """Count-up cards. Each value animates once per browser tab."""
    cards = ""
    for icon, value, label, suffix in items:
        if value is None:
            value, suffix = "N/A", ""
        number = isinstance(value, (int, float))
        decimals = 2 if isinstance(value, float) and not value.is_integer() else 0
        data = f'data-v="{value}" data-d="{decimals}" data-s="{suffix}" data-k="{label}"' if number else ""
        text = f"{value:,.{decimals}f}{suffix}" if number else value
        cards += f'<div class="k"><i>{icon}</i><b {data}>{text}</b><small>{label}</small></div>'
    st.iframe("""<style>body{margin:0;font-family:Segoe UI,sans-serif;color:#eef4ff;background:transparent}
.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;padding:8px 2px}
.k{padding:16px;border-radius:18px;border:1px solid #35e6ff55;background:linear-gradient(135deg,#17306fcc,#321d6ecc);transition:.25s}
.k:hover{transform:translateY(-6px);box-shadow:0 0 20px #35e6ff99}i{font-style:normal;font-size:1.6rem;display:inline-block;animation:b 2.4s ease-in-out infinite}
b{display:block;font-size:1.9rem}small{color:#bdd0f5}@keyframes b{50%{transform:translateY(-5px) rotate(8deg)}}</style>
<div class="g">""" + cards + """</div><script>
document.querySelectorAll('b[data-v]').forEach(e=>{const d=e.dataset,key='ib-'+d.k;
try{if(sessionStorage.getItem(key))return;sessionStorage.setItem(key,1)}catch(x){}
let t0;const f=t=>{t0=t0||t;const p=Math.min((t-t0)/1600,1);
e.textContent=(d.v*(1-Math.pow(1-p,3))).toLocaleString('en-US',{minimumFractionDigits:+d.d,maximumFractionDigits:+d.d})+d.s;
if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)})</script>""", height=150)


def effects(symbol, motion, n=18):
    bits = "".join(f'<i style="left:{(i*37)%100}%;animation:{motion} {5+i%7}s linear -{i%9}s infinite">{symbol}</i>'
                   for i in range(n))
    html(f'<div class="fx">{bits}</div>')


def banner(icon, title, text):
    html(f'<div class="banner"><span>{icon}</span><div><b>{title}</b>{text}</div></div>')


# ---------- charts ----------
def city_map():
    required = {"city", "latitude", "longitude"}
    if cities.empty or not required <= set(cities.columns):
        st.info(
            "City coordinates could not be loaded. Check that data/raw/cities.csv "
            "contains city, latitude and longitude columns."
        )
        if not cities.empty:
            st.caption("Columns detected: " + ", ".join(map(str, cities.columns)))
        return

    pts = cities.dropna(subset=["latitude", "longitude"]).copy()
    if pts.empty:
        st.warning("No valid latitude/longitude coordinates were found.")
        return

    globe = st.toggle("Rotating globe", key="globe")
    fig = go.Figure([
        go.Scattergeo(lat=pts["latitude"], lon=pts["longitude"], hoverinfo="skip",
                      marker=dict(size=14, color=CYAN, opacity=.2)),
        go.Scattergeo(lat=pts["latitude"], lon=pts["longitude"], text=pts["city"].astype(str),
                      hovertemplate="<b>%{text}</b><br>%{lat:.2f}, %{lon:.2f}<extra></extra>",
                      marker=dict(size=6, color=CYAN, line=dict(width=1, color="white")))])
    fig.update_geos(bgcolor="rgba(0,0,0,0)", showland=True, landcolor="#14284f",
                    showocean=True, oceancolor="#06102a", showcountries=True,
                    countrycolor="#2f6fb8", coastlinecolor="#4fa8e8",
                    projection_type="orthographic" if globe else "natural earth")
    fig.update_layout(height=470, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)")
    body = fig.to_html(include_plotlyjs="cdn", full_html=False, config={"displayModeBar": False})
    radar = "" if globe else '<div class="radar"></div>'
    spin = "let a=75,on=1;g.onmousedown=()=>on=0;setInterval(()=>{if(on){a=(a+1)%360;Plotly.relayout(g,{'geo.projection.rotation.lon':a})}},90);" if globe else ""
    st.iframe("""<style>body{margin:0;overflow:hidden;position:relative}
.radar{position:absolute;left:50%;top:50%;width:420px;height:420px;margin:-210px;border-radius:50%;pointer-events:none;border:1px solid #35e6ff55;
background:conic-gradient(#35e6ff55,transparent 70deg),repeating-radial-gradient(transparent 0 69px,#35e6ff33 70px);animation:s 6s linear infinite}
@keyframes s{to{transform:rotate(-360deg)}}</style>""" + body + radar +
              "<script>const g=document.querySelector('.plotly-graph-div');let t=0;"
              "setInterval(()=>{t+=.35;Plotly.restyle(g,{'marker.size':13+6*Math.sin(t)},[0])},200);" + spin + "</script>",
              height=475)



def temperature(full=True):
    city, value = col(temp, "city"), col(temp, "temp")
    if not (city and value):
        st.warning("Temperature results not found in results/requirement_A.")
        return
    pick = None
    data = temp.sort_values(value)
    if full:
        pick = st.selectbox("Select city", sorted(data[city].astype(str)), key="t_city")
        row = data[data[city].astype(str) == pick].iloc[0]
        slot = col(temp, "hour", "slot", "time")
        low, high = data[value].min(), data[value].max()
        level = 10 + 90 * (row[value] - low) / ((high - low) or 1)
        a, b = st.columns([3, 1])
        a.markdown(f'<div class="card">January coolest timeslot in {escape(pick)}<b>{escape(str(row[slot])) if slot else "N/A"}</b>'
                   f'Average temperature<b>{row[value]:.2f} °C</b></div>', unsafe_allow_html=True)
        b.markdown(f'<div class="thermo"><div style="height:{level:.0f}%"></div></div>', unsafe_allow_html=True)
    fig = px.bar(data, x=city, y=value, color=value, color_continuous_scale=[BLUE, CYAN, VIOLET, ORANGE],
                 labels={value: "Average temperature (°C)", city: ""})
    if pick:
        r = data[data[city].astype(str) == pick].iloc[0]
        fig.add_scatter(x=[r[city]], y=[r[value]], mode="markers", showlegend=False, hoverinfo="skip",
                        marker=dict(size=22, color="white", symbol="star", line=dict(color=ORANGE, width=3)))
    fig.update_layout(coloraxis_showscale=False)
    show(fig, f"temp_{full}", 430 if full else 280)


def rainfall(full=True):
    if "City" not in dry.columns:
        st.warning("Dry-month details not found in results/requirement_B.")
        return
    counts = dry["City"].value_counts().rename_axis("City").reset_index(name="Pairs")
    top = counts["Pairs"].max()
    fig = go.Figure(go.Bar(x=counts["City"], y=counts["Pairs"], text=counts["Pairs"],
                           marker_color=[ORANGE if v == top else BLUE for v in counts["Pairs"]]))
    fig.update_yaxes(title="Dry-month pairs")
    if full:
        leaders = ", ".join(counts.loc[counts["Pairs"] == top, "City"].astype(str))
        html(f'<div class="card">Most qualifying pairs<b>{escape(leaders)}: {top}</b></div>')
    show(fig, f"dry_{full}", 400 if full else 280)


def travel_view(full=True):
    x, y, m = "Average Temperature (C)", "Average Monthly Rainfall (mm)", "Recommended Month"
    if not {"City", m, x, y} <= set(travel.columns):
        st.warning("Travel recommendation columns not found.")
        return
    data = travel.copy()
    data[m] = data[m].map(lambda v: calendar.month_name[int(v)] if str(v).replace(".0", "").isdigit() else str(v))
    pick = None
    if full:
        pick = st.selectbox("Select city", sorted(data["City"].astype(str)), key="v_city")
        r = data[data["City"].astype(str) == pick].iloc[0]
        extra = [c for c in data.columns if "basis" in c.lower() or "year" in c.lower()]
        notes = "".join(f"<br>{escape(c)}: {escape(str(r[c]))}" for c in extra)
        html(f'<div class="card">✈️ Best month to visit {escape(pick)}<b>{escape(r[m])}</b>'
             f'{r[x]:.1f} °C average, {r[y]:.1f} mm average monthly rainfall{notes}</div>')
    fig = px.scatter(data, x=x, y=y, color=m, hover_name="City",
                     category_orders={m: list(calendar.month_name)[1:]})
    fig.update_traces(marker=dict(size=11, line=dict(width=1, color="white")))
    if pick:
        fig.add_scatter(x=[r[x]], y=[r[y]], mode="markers", name=pick, hoverinfo="skip",
                        marker=dict(size=26, symbol="circle-open", color="white", line=dict(width=4)))
    show(fig, f"travel_{full}", 450 if full else 280)


def ring():
    if fill_avg is None:
        st.warning("Fill-rate report not found.")
        return
    html(f'<div class="ring" style="--to:{fill_avg:.2f}">{fill_avg:.2f}%</div><p style="text-align:center">Average fill rate</p>')


# ---------- pages ----------
def overview():
    effects("✦", "float")
    html('<div class="hero"><div class="rain"></div><i class="cl">☁️</i><i class="cl" style="top:60%;animation-delay:-13s">⛅</i>'
         '<i class="sun">☀️</i><i class="pl">✈️</i><h1>IBIBO WEATHER INTELLIGENCE</h1>'
         '<p>Big Data Analytics | Team 4 | Historical Weather Analysis (2010–2019)</p></div>')
    counters([("🏙️", len(temp) or None, "Cities analysed", ""), ("🗄️", records, "Weather records", ""),
              ("🏅", clean, "Data cleanliness", "%"), ("📅", "2010–2019", "Analysis period", "")])
    with panel("map", "🌍 Global city coverage"):
        city_map()
    a, b, c = st.columns(3)
    with a, panel("ot", "🌡️ January coolest temperatures"):
        temperature(False)
    with b, panel("or", "🌧️ Dry-month pairs"):
        rainfall(False)
    with c, panel("ov", "✈️ Travel climate"):
        travel_view(False)


def temp_page():
    effects("❄", "fall")
    banner("🌡️", "Temperature analytics", "The coolest January timeslot for every city")
    with panel("t", "City explorer"):
        temperature()


def rain_page():
    effects("💧", "fall", 30)
    banner("🌧️", "Rainfall analytics", "Consecutive calendar months with zero recorded rainfall")
    counters([("🏜️", len(dry_cities), "Qualifying cities", ""), ("🔗", len(dry), "Consecutive dry-month pairs", "")])
    with panel("r", "Dry-month pairs by city"):
        rainfall()
        table(dry)


def travel_page():
    effects("✈️", "float", 10)
    banner("✈️", "Travel intelligence",
           "A project heuristic: prefer months from 18 °C to 30 °C, then lower rainfall. It is not a forecast.")
    with panel("v", "Find a city's recommended month"):
        travel_view()
        table(travel)
        with st.expander("Monthly weather analysis"):
            table(monthly)



def risk_page():
    effects("⚠️", "fall", 22)
    banner("🛡️", "Travel risk intelligence",
           "Historical monthly indicators using project-defined thresholds — not a live forecast or official safety warning.")
    if risk.empty:
        st.error("Travel risk results not found. Run src/advanced_weather_insights.py first.")
        return

    city_col, month_col = col(risk, "city_name", "city"), col(risk, "month")
    level_col, points_col = col(risk, "risk_level"), col(risk, "risk_points")
    reason_col = col(risk, "alert_reason")
    if not all([city_col, month_col, level_col, points_col]):
        st.error("Unexpected columns in travel_risk_alerts.csv.")
        table(risk.head(20))
        return

    data = risk.copy()
    data[month_col] = pd.to_numeric(data[month_col], errors="coerce")
    data["Month Name"] = data[month_col].map(
        lambda v: calendar.month_name[int(v)] if pd.notna(v) and 1 <= int(v) <= 12 else "Unknown"
    )
    high = int((data[level_col] == "High").sum())
    moderate = int((data[level_col] == "Moderate").sum())
    low = int((data[level_col] == "Low").sum())
    counters([
        ("🔴", high, "High-risk city-months", ""),
        ("🟠", moderate, "Moderate-risk city-months", ""),
        ("🟢", low, "Low-risk city-months", ""),
        ("📍", data[city_col].nunique(), "Cities analysed", "")
    ])

    left, right = st.columns(2)
    with left, panel("risk_distribution", "Risk level distribution"):
        dist = data[level_col].value_counts().reindex(
            ["High", "Moderate", "Low"], fill_value=0
        ).rename_axis("Risk Level").reset_index(name="City-month records")
        fig = px.bar(
            dist, x="Risk Level", y="City-month records", color="Risk Level",
            color_discrete_map={"High": "#ff5b6e", "Moderate": ORANGE, "Low": "#35d6a0"},
            text="City-month records"
        )
        fig.update_traces(textposition="outside")
        show(fig, "risk_distribution_chart", 330)

    with right, panel("risk_top_cities", "Cities with highest risk points"):
        top = data.groupby(city_col, as_index=False)[points_col].sum()
        top = top.sort_values(points_col, ascending=False).head(12).sort_values(points_col)
        fig = px.bar(top, x=points_col, y=city_col, orientation="h",
                     color=points_col, color_continuous_scale=["#3d6bff", ORANGE, "#ff5368"])
        fig.update_layout(coloraxis_showscale=False)
        show(fig, "risk_top_cities_chart", 330)

    with panel("risk_explorer", "Explore historical risk indicators"):
        city_options = ["All cities"] + sorted(data[city_col].dropna().astype(str).unique())
        chosen_city = st.selectbox("City", city_options, key="risk_city")
        chosen_level = st.selectbox(
            "Risk level", ["All levels", "High", "Moderate", "Low"], key="risk_level_filter"
        )
        chosen_month = st.selectbox(
            "Month", ["All months"] + [calendar.month_name[i] for i in range(1, 13)],
            key="risk_month"
        )
        view = data.copy()
        if chosen_city != "All cities":
            view = view[view[city_col].astype(str) == chosen_city]
        if chosen_level != "All levels":
            view = view[view[level_col].astype(str) == chosen_level]
        if chosen_month != "All months":
            view = view[view["Month Name"] == chosen_month]
        view = view.rename(columns={
            city_col: "City", month_col: "Month Number",
            level_col: "Risk Level", points_col: "Risk Points"
        })
        if reason_col:
            view = view.rename(columns={reason_col: "Alert Reason"})
        st.caption(f"Showing {len(view):,} historical city-month records.")
        table(view)


def comfort_page():
    effects("🏆", "float", 18)
    banner("🏆", "Weather comfort intelligence",
           "A project-defined 0–100 score using temperature, rainfall, humidity and wind.")
    if comfort.empty or best_comfort.empty:
        st.error("Comfort results not found. Run src/advanced_weather_insights.py first.")
        return

    city_col = col(best_comfort, "city_name", "city")
    score_col = col(best_comfort, "comfort_score", "score")
    month_col = col(best_comfort, "month")
    category_col = col(best_comfort, "comfort_category", "category")
    if not all([city_col, score_col, month_col]):
        st.error("Unexpected columns in the comfort score CSV.")
        table(best_comfort.head(20))
        return

    ranked = best_comfort.copy()
    ranked[score_col] = pd.to_numeric(ranked[score_col], errors="coerce")
    ranked = ranked.dropna(subset=[score_col]).sort_values(score_col, ascending=False)
    excellent = int((ranked[category_col] == "Excellent").sum()) if category_col else 0
    good = int((ranked[category_col] == "Good").sum()) if category_col else 0
    counters([
        ("🌍", ranked[city_col].nunique(), "Cities ranked", ""),
        ("⭐", round(float(ranked[score_col].mean()), 2), "Average best-month score", ""),
        ("🥇", excellent, "Excellent-score cities", ""),
        ("👍", good, "Good-score cities", "")
    ])

    left, right = st.columns([1.25, 1])
    with left, panel("comfort_top10", "Top 10 cities by best monthly comfort"):
        top10 = ranked.head(10).sort_values(score_col)
        fig = px.bar(top10, x=score_col, y=city_col, orientation="h",
                     color=score_col, text=score_col,
                     color_continuous_scale=["#3d6bff", CYAN, VIOLET])
        fig.update_traces(textposition="outside")
        fig.update_layout(coloraxis_showscale=False, xaxis_title="Comfort score / 100")
        show(fig, "comfort_top10_chart", 390)

    with right, panel("comfort_gauge", "City comfort explorer"):
        choices = sorted(ranked[city_col].dropna().astype(str).unique())
        selected = st.selectbox("Select city", choices, key="comfort_city")
        row = ranked[ranked[city_col].astype(str) == selected].iloc[0]
        score = float(row[score_col])
        mv = row[month_col]
        month_name = (
            calendar.month_name[int(float(mv))]
            if pd.notna(mv) and str(mv).replace(".0", "").isdigit()
            and 1 <= int(float(mv)) <= 12 else str(mv)
        )
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=score, number={"suffix": " / 100"},
            title={"text": f"{escape(selected)} · Best month: {escape(month_name)}"},
            gauge={
                "axis": {"range": [0, 100]}, "bar": {"color": CYAN},
                "bgcolor": "rgba(255,255,255,.08)",
                "steps": [
                    {"range": [0, 50], "color": "#542d4b"},
                    {"range": [50, 65], "color": "#59472e"},
                    {"range": [65, 80], "color": "#254b70"},
                    {"range": [80, 100], "color": "#145b59"}
                ]
            }
        ))
        show(fig, "comfort_gauge_chart", 300)
        if category_col:
            st.markdown(f"**Comfort category:** {escape(str(row[category_col]))}")
        details = [c for c in ranked.columns if any(
            k in c.lower() for k in ["temperature", "rainfall", "humidity", "wind_speed", "years_available"]
        )]
        if details:
            st.dataframe(row[details].to_frame("Value"), use_container_width=True)

    with panel("comfort_rankings", "All city comfort rankings"):
        table(ranked)
    with st.expander("View all city-month comfort scores"):
        table(comfort.sort_values(score_col, ascending=False))


def quality_page():
    effects("✔", "float")
    banner("🗂️", "Data quality", "Cleanliness and fill rate are separate measures")
    valid = report_value(cleaning, "valid")
    valid = pd.to_numeric(str(valid).replace(",", ""), errors="coerce")
    counters([("🏅", clean, "Data cleanliness", "%"), ("❓", missing, "Missing values", ""),
              ("✅", None if pd.isna(valid) else int(valid), "Valid records", ""),
              ("🧱", len(fill) if has_fill else None, "Columns", "")])
    if not has_fill:
        st.warning("Fill-rate report not found.")
        return
    a, b = st.columns([1, 2])
    with a, panel("q1", "Fill-rate gauge"):
        ring()
    with b, panel("q2", "Columns with missing values"):
        for _, r in fill[fill["Missing_Records"] > 0].sort_values("Fill_Rate_Percentage").iterrows():
            html(f'{escape(str(r["Column_Name"]))}: {r["Fill_Rate_Percentage"]:.2f}% filled, {int(r["Missing_Records"]):,} missing'
                 f'<div class="bar"><div style="width:{r["Fill_Rate_Percentage"]}%"></div></div>')
    with panel("q3", "Fill rate for every column"):
        fig = go.Figure(go.Bar(x=fill["Column_Name"], y=fill["Fill_Rate_Percentage"],
                               marker_color=[ORANGE if v > 0 else CYAN for v in fill["Missing_Records"]]))
        fig.update_yaxes(title="Fill rate (%)", range=[0, 101])
        fig.update_xaxes(tickangle=-60, dtick=1)
        show(fig, "q_bar", 450)
        table(fill)
        table(cleaning)


def optim_page():
    effects("⚡", "float", 12)
    banner("⚡", "Spark optimization", "Read only the columns the query needs")
    counters([("🧱", OPT["total"], "Original columns", ""), ("🎯", OPT["used"], "Selected columns", ""),
              ("🧹", OPT["total"] - OPT["used"], "Columns avoided", ""), ("📦", OPT["rows"], "Aggregated rows", ""),
              ("⏱️", OPT["seconds"], "Recorded seconds", " s")])
    a, b = st.columns(2)
    with a, panel("p1", "4 of 44 columns read"):
        html('<div class="cols">' + "".join(
            f'<div class="{"on" if i < OPT["used"] else ""}" style="animation-delay:{i*.03:.2f}s"></div>'
            for i in range(OPT["total"])) + "</div>")
    with b, panel("p2", "Optimization summary"):
        html('<div class="card">Adaptive Query Execution<b>Enabled</b>Column selection and aggregation. '
             '11.9 s is one recorded run, with no before-and-after benchmark.</div>')
    with panel("p3", "Full optimization report"):
        if optim.empty:
            st.warning("Optimization report not found.")
        else:
            table(optim.T.reset_index().astype(str) if len(optim) == 1 else optim)


def summary():
    effects("🎉", "fall", 14)
    banner("🏁", "Project summary", "Team 4, Managing Big Data, 2010–2019")
    counters([("🗄️", records, "Weather records", ""), ("🌡️", len(temp), "Requirement A cities", ""),
              ("🌧️", len(dry), "Requirement B pairs", ""), ("✈️", len(travel), "Travel recommendations", "")])
    html(f'<div class="card">Dry months<b>{len(dry_cities)} cities qualify</b></div>'
         f'<div class="card">Travel risk intelligence<b>{len(risk):,} city-month records</b></div>'
         f'<div class="card">Weather comfort<b>{len(best_comfort):,} city recommendations</b></div>'
         '<div class="card">Optimization<b>4 of 44 columns selected</b></div>'
         '<div class="card"><b>Thank you. Questions?</b></div>')


# ---------- navigation ----------
def step(n):
    i = PAGES.index(st.session_state.page)
    st.session_state.page = PAGES[(i + n) % len(PAGES)]


def leave():
    st.session_state.present = False


st.sidebar.title("🌦️ ibibo weather")
st.sidebar.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
st.sidebar.toggle("🎬 Presentation mode", key="present")

if present:
    a, b, c, _ = st.columns([1, 1, 1, 5])
    a.button("◀ Previous", on_click=step, args=(-1,))
    b.button("Next ▶", on_click=step, args=(1,))
    c.button("✖ Exit", on_click=leave)

dict(zip(PAGES, [overview, temp_page, rain_page, travel_page,
                 risk_page, comfort_page, quality_page, optim_page, summary]))[st.session_state.page]()

st.caption("Team 4 | Managing Big Data | PySpark, Pandas, Plotly, Streamlit")
