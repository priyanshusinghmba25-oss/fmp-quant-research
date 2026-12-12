from pathlib import Path
import io
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# FMP Quant Research Platform V13
# UX refinement only: glossary, chart guidance, metric definitions and stock search.
# Presentation and derived visual analytics only. Audited source CSVs and V4 engine are read-only.
st.set_page_config(page_title="FMP Quant Research | Research Platform", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

BASE = Path(__file__).resolve().parent
ANALYSIS = BASE / "05_Corrected_Analysis_Outputs"
AUDIT = BASE / "06_Audit_and_Quality_Reports"
STOCK = BASE / "08_Stock_Attribution_Data"

RETURN_FILES = {
    "5 bps": ANALYSIS / "Corrected_TRI_Aligned_Daily_Returns_5bps.csv",
    "10 bps": ANALYSIS / "TRI_Aligned_Daily_Returns_10bps.csv",
    "20 bps": ANALYSIS / "Corrected_TRI_Aligned_Daily_Returns_20bps.csv",
    "30 bps": ANALYSIS / "Corrected_TRI_Aligned_Daily_Returns_30bps.csv",
}
# Preserve the exact filename used by the user's working V9 application.
RETURN_FILES["10 bps"] = ANALYSIS / "TRI_Aligned_Daily_Returns_10bps.csv"
METRICS_FILE = ANALYSIS / "Corrected_Cost_Sensitivity_Metrics.csv"
HOLM_CANDIDATES = [ANALYSIS / "Holm_Tests_10bps.csv", ANALYSIS / "FMP_V4_Corrected_Holm_Tests_10bps.csv"]
REGIME_FILE = AUDIT / "FMP_V4_Market_Regime_Analysis_10bps.csv"
STOCK_SUMMARY_FILE = STOCK / "stock_level_strategy_summary_10bps.csv"
STOCK_DAILY_FILE = STOCK / "stock_level_daily_returns_10bps.csv.gz"

SERIES = {
    "EMA 20/50": "EMA_20_50",
    "RSI 14 (30/50)": "RSI_14_30_50",
    "20-day Breakout": "BREAKOUT_20_20",
    "52-week High + Volume": "HIGH_52W_VOLUME_1_5",
    "NIFTY 200 TRI": "NIFTY_200_TRI",
}
STRATEGIES = list(SERIES.keys())[:-1]
COLORS = {
    "EMA 20/50": "#39D0B2", "RSI 14 (30/50)": "#70A9FF",
    "20-day Breakout": "#F4B860", "52-week High + Volume": "#C39BFF",
    "NIFTY 200 TRI": "#E5EDF7",
}
PERIODS = {"Full sample": "Full", "Development": "Development", "Out-of-sample": "OOS"}
PERIOD_DATES = {"Full sample": (None, None), "Development": (None, "2025-06-11"), "Out-of-sample": ("2025-06-12", None)}


# --------------------------- V15 public demo data layer ---------------------------
# Demo data are synthetic and generated locally. They are not NSE data or research findings.
DEMO_DIR = BASE / "public_demo_data"

def build_public_demo_data():
    """Create deterministic synthetic CSVs with the same schemas used by the workspaces."""
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261212)
    dates = pd.bdate_range("2022-12-15", periods=983)
    series_keys = list(SERIES.values())
    strategy_mu = {
        "EMA_20_50": 0.00042, "RSI_14_30_50": 0.00034,
        "BREAKOUT_20_20": 0.00038, "HIGH_52W_VOLUME_1_5": 0.00029,
        "NIFTY_200_TRI": 0.00031
    }
    base_returns = {}
    for key in series_keys:
        noise = rng.normal(0, 0.009 if key != "NIFTY_200_TRI" else 0.008, len(dates))
        base_returns[key] = np.clip(strategy_mu[key] + noise, -0.075, 0.075)
    base_df = pd.DataFrame({"Date": dates, **base_returns})

    # Daily return files for the four illustrative cost assumptions.
    cost_drag = {"5 bps": 0.000025, "10 bps": 0.00005, "20 bps": 0.00010, "30 bps": 0.00015}
    return_names = {
        "5 bps": "Corrected_TRI_Aligned_Daily_Returns_5bps.csv",
        "10 bps": "TRI_Aligned_Daily_Returns_10bps.csv",
        "20 bps": "Corrected_TRI_Aligned_Daily_Returns_20bps.csv",
        "30 bps": "Corrected_TRI_Aligned_Daily_Returns_30bps.csv",
    }
    for label, filename in return_names.items():
        demo = base_df.copy()
        for key in series_keys[:-1]:
            demo[key] = demo[key] - cost_drag[label]
        demo.to_csv(DEMO_DIR / filename, index=False)

    # Metrics for all cost/period/series combinations.
    metrics_rows = []
    period_masks = {
        "Full": np.ones(len(dates), dtype=bool),
        "Development": (dates <= pd.Timestamp("2025-06-11")),
        "OOS": (dates >= pd.Timestamp("2025-06-12")),
    }
    for cost, filename in return_names.items():
        daily = pd.read_csv(DEMO_DIR / filename)
        for period, mask in period_masks.items():
            part = daily.loc[mask]
            for key in series_keys:
                r = part[key].astype(float)
                wealth = (1 + r).cumprod()
                years = max(len(r) / 252, 1/252)
                total = float(wealth.iloc[-1] - 1) if len(wealth) else 0.0
                cagr = float(wealth.iloc[-1] ** (1 / years) - 1) if len(wealth) else 0.0
                vol = float(r.std() * np.sqrt(252)) if len(r) > 1 else 0.0
                sharpe = float((r.mean() * 252 - 0.0719) / vol) if vol else 0.0
                dd = float((wealth / wealth.cummax() - 1).min()) if len(wealth) else 0.0
                metrics_rows.append({
                    "Cost": cost.replace(" ", ""), "Period": period, "Series": key,
                    "Observations": len(r), "Total_Return": total, "CAGR": cagr,
                    "Annualized_Volatility": vol, "Sharpe_RF_7.19": sharpe,
                    "Max_Drawdown": dd, "Historical_VaR_95_Daily": float(r.quantile(.05)),
                    "Historical_CVaR_95_Daily": float(r[r <= r.quantile(.05)].mean()),
                    "Positive_Days_Pct": float((r > 0).mean())
                })
    pd.DataFrame(metrics_rows).to_csv(DEMO_DIR / "Corrected_Cost_Sensitivity_Metrics.csv", index=False)

    # Illustrative market regime summaries.
    regime_rows = []
    for key in series_keys:
        for regime_name, mask in [
            ("Bull", np.arange(len(dates)) % 3 == 0),
            ("Sideways", np.arange(len(dates)) % 3 == 1),
            ("Bear", np.arange(len(dates)) % 3 == 2)
        ]:
            r = base_df.loc[mask, key]
            vol = float(r.std() * np.sqrt(252)) if len(r) > 1 else 0.0
            regime_rows.append({
                "Strategy": key, "Regime": regime_name,
                "Annualised_Arithmetic_Return": float(r.mean() * 252),
                "Annualised_Volatility": vol,
                "Sharpe_Ratio": float((r.mean() * 252 - .0719) / vol) if vol else 0.0,
                "Observations": len(r)
            })
    pd.DataFrame(regime_rows).to_csv(DEMO_DIR / "FMP_V4_Market_Regime_Analysis_10bps.csv", index=False)

    # Illustrative statistical-test table; p-values are generated placeholders, not inferential results.
    holm_rows = []
    demo_p = [0.018, 0.11, 0.24, 0.39]
    for period in ["Full", "Development", "OOS"]:
        for i, key in enumerate(series_keys[:-1]):
            raw_p = min(0.99, demo_p[i] + (0.25 if period == "OOS" else 0.0))
            adjusted = min(1.0, raw_p * (4 - i))
            holm_rows.append({
                "Strategy": key, "Period": period,
                "Significant_5pct": bool(adjusted < .05),
                "Observations": int(period_masks[period].sum()),
                "Mean_Daily_Excess_vs_TRI": float(base_df[key].mean() - base_df["NIFTY_200_TRI"].mean()),
                "Newey_West_t": float((i + 1) / 2), "Raw_p": raw_p,
                "Holm_Adjusted_p": adjusted
            })
    pd.DataFrame(holm_rows).to_csv(DEMO_DIR / "FMP_V4_Corrected_Holm_Tests_10bps.csv", index=False)

    # Synthetic standalone-stock summaries and daily series.
    tickers = ["DEMOALPHA", "DEMOBETA", "DEMOGAMMA", "DEMODELT", "DEMOEPS"]
    summary_rows, daily_rows = [], []
    for ticker_i, ticker in enumerate(tickers):
        for strat_i, key in enumerate(series_keys[:-1]):
            stock_r = np.clip(base_returns[key] + rng.normal(0, .003, len(dates)), -.09, .09)
            for period, mask in period_masks.items():
                rr = stock_r[mask]
                wealth = np.cumprod(1 + rr)
                years = max(len(rr) / 252, 1/252)
                cagr = float(wealth[-1] ** (1/years) - 1) if len(wealth) else 0.0
                vol = float(np.std(rr, ddof=1) * np.sqrt(252)) if len(rr) > 1 else 0.0
                sharpe = float((np.mean(rr) * 252 - .0719) / vol) if vol else 0.0
                dd = float(np.min(wealth / np.maximum.accumulate(wealth) - 1)) if len(wealth) else 0.0
                summary_rows.append({
                    "Ticker": ticker, "Strategy": key, "Cost_bps_one_way": 10,
                    f"Strategy_{period}_CAGR": cagr,
                    f"Strategy_{period}_Sharpe": sharpe,
                    f"Strategy_{period}_Max_Drawdown": dd,
                    f"Strategy_{period}_Annualised_Volatility": vol,
                    f"Strategy_{period}_Sortino": sharpe * 1.1,
                    "Market_Exposure": float(.45 + .08 * ((ticker_i + strat_i) % 4))
                })
            buyhold = np.clip(rng.normal(.0003, .012, len(dates)), -.09, .09)
            for j, dt in enumerate(dates):
                daily_rows.append({
                    "Ticker": ticker, "Strategy": key, "Date": dt,
                    "Strategy_Return": stock_r[j], "BuyHold_Return": buyhold[j]
                })
    pd.DataFrame(summary_rows).to_csv(DEMO_DIR / "stock_level_strategy_summary_10bps.csv", index=False)
    pd.DataFrame(daily_rows).to_csv(DEMO_DIR / "stock_level_daily_returns_10bps.csv.gz", index=False, compression="gzip")

    # Minimal synthetic eligibility report for the transparency workspace.
    pd.DataFrame({
        "Ticker": tickers, "Valid_Observations": [983] * len(tickers),
        "Missing_Observations": [0] * len(tickers), "Coverage_Ratio": [1.0] * len(tickers),
        "Eligible_Primary_Sample": [True] * len(tickers),
        "Eligibility_Reason": ["Synthetic demo record"] * len(tickers)
    }).to_csv(DEMO_DIR / "universe_eligibility_report.csv", index=False)

    (DEMO_DIR / "README_DEMO_DATA.txt").write_text(
        "PUBLIC DEMO DATA — SYNTHETIC ONLY\\n"
        "All observations, tickers, returns, metrics, regimes and statistical values in this folder are artificial.\\n"
        "They are generated deterministically by app.py for interface demonstration only.\\n"
        "They are NOT NSE data, are NOT the user's audited research outputs, and must NOT be cited as research findings.\\n",
        encoding="utf-8"
    )

# Select the data environment before resolving any input files.
if "fmp_data_mode" not in st.session_state:
    st.session_state.fmp_data_mode = "Public demo (synthetic)"
data_mode = st.sidebar.radio(
    "DATA ENVIRONMENT",
    ["Public demo (synthetic)", "Audited research (local files)"],
    index=0 if st.session_state.fmp_data_mode == "Public demo (synthetic)" else 1,
    key="fmp_data_mode"
)
IS_DEMO = data_mode == "Public demo (synthetic)"
if IS_DEMO:
    build_public_demo_data()
    ANALYSIS = DEMO_DIR
    AUDIT = DEMO_DIR
    STOCK = DEMO_DIR
    RETURN_FILES = {
        "5 bps": DEMO_DIR / "Corrected_TRI_Aligned_Daily_Returns_5bps.csv",
        "10 bps": DEMO_DIR / "TRI_Aligned_Daily_Returns_10bps.csv",
        "20 bps": DEMO_DIR / "Corrected_TRI_Aligned_Daily_Returns_20bps.csv",
        "30 bps": DEMO_DIR / "Corrected_TRI_Aligned_Daily_Returns_30bps.csv",
    }
    METRICS_FILE = DEMO_DIR / "Corrected_Cost_Sensitivity_Metrics.csv"
    HOLM_CANDIDATES = [DEMO_DIR / "FMP_V4_Corrected_Holm_Tests_10bps.csv"]
    REGIME_FILE = DEMO_DIR / "FMP_V4_Market_Regime_Analysis_10bps.csv"
    STOCK_SUMMARY_FILE = DEMO_DIR / "stock_level_strategy_summary_10bps.csv"
    STOCK_DAILY_FILE = DEMO_DIR / "stock_level_daily_returns_10bps.csv.gz"


# --------------------------- Theme ---------------------------
st.markdown(r"""
<style>
:root{--bg:#081321;--panel:#101f31;--panel2:#14283d;--line:#263b52;--text:#edf4fb;--muted:#9fb1c5;--teal:#39d0b2;--blue:#70a9ff}
html,body,[data-testid="stAppViewContainer"],.stApp{background:var(--bg)!important;color:var(--text)!important}
[data-testid="stHeader"]{background:rgba(8,19,33,.96)!important}
[data-testid="stSidebar"],[data-testid="stSidebar"]>div:first-child{background:#0b1929!important;border-right:1px solid var(--line)!important}
[data-testid="stSidebar"] *{color:var(--text)}
.block-container{max-width:1580px;padding-top:1.25rem;padding-bottom:2.5rem}
h1,h2,h3,h4{color:#f5f8fc!important;letter-spacing:-.025em}
p,label,[data-testid="stWidgetLabel"] p{color:var(--text)!important}
[data-testid="stCaptionContainer"],small{color:var(--muted)!important}
/* V14.1: keep Streamlit status/notice components readable on the dark theme */
[data-testid="stAlert"]{background:#102238!important;border:1px solid #38536d!important;border-radius:10px!important;color:#edf4fb!important}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] li,
[data-testid="stAlert"] p,
[data-testid="stAlert"] span{color:#edf4fb!important;-webkit-text-fill-color:#edf4fb!important}
[data-testid="stAlert"] svg{fill:#65e0c7!important;color:#65e0c7!important}
.fmp-hero{padding:25px 29px;border:1px solid #29465c;border-radius:17px;background:linear-gradient(112deg,#12263d 0%,#102a3a 58%,#123a3a 100%);box-shadow:0 12px 32px rgba(0,0,0,.22);margin-bottom:15px}
.fmp-eyebrow{font-size:.72rem;letter-spacing:.19em;text-transform:uppercase;color:#65e0c7;font-weight:800;margin-bottom:8px}
.fmp-hero h1{font-size:2rem;margin:0 0 5px 0}.fmp-hero p{color:#b7c9db!important;margin:0;font-size:.98rem}
.fmp-strip{display:flex;gap:9px;flex-wrap:wrap;margin:12px 0 18px}
.fmp-chip{padding:6px 10px;border:1px solid #2b465d;border-radius:999px;background:#102238;color:#b9ccde;font-size:.76rem}
[data-testid="stMetric"]{background:linear-gradient(145deg,#14283d,#101e30)!important;border:1px solid #2b4057!important;padding:15px 17px!important;border-radius:13px!important;min-height:108px}
[data-testid="stMetricLabel"]{color:#aec0d3!important}[data-testid="stMetricValue"]{color:#f5f8fc!important;font-weight:750!important}[data-testid="stMetricDelta"]{color:var(--teal)!important}
[data-testid="stTabs"] button{color:#aebfd1!important;font-weight:650!important;border-radius:7px 7px 0 0!important}
[data-testid="stTabs"] button[aria-selected="true"]{color:#67e0c7!important;border-bottom:2px solid #39d0b2!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid var(--line)!important;border-radius:11px!important;overflow:hidden}
[data-testid="stPlotlyChart"]{border:1px solid var(--line)!important;border-radius:13px!important;padding:7px!important;background:#101e30!important}
[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div,[data-baseweb="select"]>div{background:#14283d!important;color:#f3f7fc!important;border-color:#38536d!important}
[data-baseweb="select"] span,[data-baseweb="select"] input,[data-baseweb="select"] svg{color:#f3f7fc!important;-webkit-text-fill-color:#f3f7fc!important;fill:#f3f7fc!important}
[data-baseweb="tag"],[data-baseweb="tag"] *{background:#126e66!important;color:white!important;border-color:#2da994!important}
[data-baseweb="popover"],[role="listbox"],[role="option"]{background:#14283d!important;color:#f3f7fc!important}
[role="option"]:hover,[role="option"][aria-selected="true"]{background:#235066!important}
input,textarea{background:#14283d!important;color:#f3f7fc!important}
.stButton>button,.stDownloadButton>button{background:#147f76!important;color:#fff!important;border:1px solid #2ba995!important;border-radius:8px!important;font-weight:700!important}
.stButton>button:hover,.stDownloadButton>button:hover{background:#1b9b8e!important;border-color:#62dfc8!important}
hr{border-color:var(--line)!important}
.fmp-section{padding:12px 15px;border-left:3px solid #39d0b2;background:#102238;border-radius:0 9px 9px 0;margin:8px 0 15px}
.fmp-note{padding:10px 13px;border:1px solid #334a61;background:#102238;border-radius:9px;color:#bdccdb;font-size:.86rem}

.fmp-home-hero{padding:38px 38px 34px;min-height:235px;display:flex;flex-direction:column;justify-content:center}
.fmp-home-hero h1{font-size:2.55rem!important;line-height:1.12;margin:4px 0 12px!important}
.fmp-home-hero p{max-width:850px;font-size:1.05rem!important;line-height:1.65}
.fmp-home-tags{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}
.fmp-home-card{height:100%;min-height:190px;padding:20px;border:1px solid #2b4057;border-radius:14px;background:linear-gradient(145deg,#14283d,#101e30);box-shadow:0 8px 22px rgba(0,0,0,.14)}
.fmp-home-card h3{font-size:1.15rem!important;margin:9px 0 8px!important}
.fmp-home-card p{color:#b6c7d8!important;font-size:.91rem;line-height:1.55}
.fmp-home-number{font-size:.75rem;letter-spacing:.15em;color:#65e0c7;font-weight:800}
.fmp-home-panel{height:100%;padding:18px 20px;border:1px solid #2b4057;border-radius:13px;background:#101e30}
.fmp-home-panel h3{font-size:1.05rem!important;margin:0 0 10px!important}
.fmp-home-panel ul{padding-left:19px;margin-bottom:0}
.fmp-home-panel li{color:#b9c9d8;line-height:1.8;margin:3px 0}
.fmp-learning-note{padding:10px 13px;margin:7px 0 13px;border:1px solid #29465c;border-left:3px solid #39d0b2;border-radius:0 9px 9px 0;background:#102238;color:#bdccdb;font-size:.86rem;line-height:1.55}
.fmp-learning-note b{color:#edf4fb}

</style>
""", unsafe_allow_html=True)

# --------------------------- Helpers ---------------------------
def first_existing(paths):
    return next((p for p in paths if p.exists()), None)

@st.cache_data(show_spinner=False)
def read_csv_cached(path_string):
    return pd.read_csv(path_string)

def load_optional(path, label):
    if path is None or not path.exists():
        return None
    try:
        return read_csv_cached(str(path))
    except Exception as exc:
        st.warning(f"Could not read {label}: {exc}")
        return None

def chart_style(fig, height=430):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#101e30", plot_bgcolor="#101e30",
        font=dict(family="Inter, Segoe UI, Arial", color="#dce7f2", size=12),
        title=dict(font=dict(size=17,color="#f4f7fb"),x=.02),
        legend=dict(bgcolor="rgba(16,30,48,.72)",font=dict(color="#c9d7e5")),
        margin=dict(l=25,r=25,t=65,b=35),height=height,
        hoverlabel=dict(bgcolor="#172b42",font_color="#f5f8fc",bordercolor="#48617a"),
    )
    fig.update_xaxes(gridcolor="#263b52",linecolor="#40566e",tickfont=dict(color="#aebfd1"),zerolinecolor="#40566e")
    fig.update_yaxes(gridcolor="#263b52",linecolor="#40566e",tickfont=dict(color="#aebfd1"),zerolinecolor="#40566e")
    return fig

def show_chart(fig, height=430):
    chart_style(fig,height)
    st.plotly_chart(fig,width="stretch",theme=None,config={"displaylogo":False,"scrollZoom":True})

def period_slice(df, period_label, date_col="Date"):
    start,end=PERIOD_DATES[period_label]
    out=df.copy()
    if start: out=out[out[date_col]>=pd.Timestamp(start)]
    if end: out=out[out[date_col]<=pd.Timestamp(end)]
    return out

def metric_value(row, col, fmt="pct"):
    if row is None or col not in row or pd.isna(row[col]): return "—"
    v=float(row[col])
    return f"{v:.2%}" if fmt=="pct" else (f"{v:.3f}" if fmt=="ratio" else f"{v:,.0f}")

def equity_curve(returns):
    return (1+returns.fillna(0)).cumprod()

def drawdown_series(returns):
    wealth=equity_curve(returns)
    return wealth/wealth.cummax()-1

def pretty_series(df):
    out=df.copy()
    out["Series"]=out["Series"].replace({v:k for k,v in SERIES.items()})
    return out

def export_csv(df, filename, label):
    st.download_button(label,df.to_csv(index=False).encode("utf-8-sig"),file_name=filename,mime="text/csv")


# --------------------------- V13 learning and interpretation helpers ---------------------------
METRIC_GLOSSARY = [
    ("CAGR", "Compound Annual Growth Rate", "The annualised growth rate that links the starting and ending portfolio values over the evaluation period. It smooths the path into one annual rate; it does not describe the volatility experienced along the way."),
    ("Sharpe ratio", "Risk-adjusted return", "Annualised excess return divided by annualised volatility, using the stated 7.19% annual risk-free rate in this project. Higher is generally better for a given methodology, but the ratio is sensitive to the period and return distribution."),
    ("Sortino ratio", "Downside-risk-adjusted return", "Like the Sharpe ratio, but uses downside deviation rather than total volatility. It focuses on harmful return variation; check the exact downside-deviation convention in the underlying analysis."),
    ("Annualised volatility", "Variability of returns", "The annualised standard deviation of periodic returns. It measures dispersion, not the direction of returns; higher volatility is not automatically evidence of a worse strategy."),
    ("Maximum drawdown", "Largest peak-to-trough decline", "The largest percentage fall from a prior cumulative-wealth peak to a subsequent trough during the selected period. It describes a historical loss path, not a maximum possible future loss."),
    ("Historical VaR 95%", "Historical Value at Risk", "The 95% historical daily VaR estimates a loss threshold based on the empirical daily-return distribution. It is a quantile, not a worst-case loss or a guarantee that losses will stay below it."),
    ("Historical CVaR 95%", "Expected shortfall beyond VaR", "The average loss in the historical tail beyond the 95% VaR threshold, subject to the sign convention used in the saved metrics. It describes tail severity in the observed sample."),
    ("Total return", "Cumulative gain or loss", "The compounded change in portfolio value over the selected evaluation window, before annualising it."),
    ("Market exposure", "Time invested", "The share of eligible observations for which the standalone stock strategy was exposed to the market, as defined in the saved stock-level output."),
    ("p-value", "Evidence against a null hypothesis", "A small p-value indicates that the observed test statistic would be unusual under the specified null model. It is not the probability that a strategy works or that the null hypothesis is true."),
    ("Newey-West t-statistic", "HAC-adjusted test statistic", "A test statistic using heteroskedasticity- and autocorrelation-consistent standard errors. It adjusts inference for certain dependence patterns in returns; it does not remove data-mining or selection bias."),
    ("Holm-adjusted p-value", "Multiple-testing correction", "A p-value adjusted to control the family-wise error rate across a set of tests. It is more conservative than reading each raw p-value in isolation."),
]

def learning_note(text):
    st.markdown(f"<div class='fmp-learning-note'>{text}</div>", unsafe_allow_html=True)

def chart_guide(text):
    st.caption("How to read this: " + text)

def metric_help(label, text):
    st.caption(f"**{label}:** {text}")

# --------------------------- Load audited inputs ---------------------------
missing=[]
for label,path in RETURN_FILES.items():
    if not path.exists(): missing.append(f"{label}: {path.relative_to(BASE)}")
for label,path in [("Corrected metrics",METRICS_FILE),("Market regimes",REGIME_FILE)]:
    if not path.exists(): missing.append(f"{label}: {path.relative_to(BASE)}")
if missing:
    st.error("Some required audited files are missing. Keep the original project folder structure.")
    for item in missing: st.write(f"- {item}")
    st.stop()

metrics=load_optional(METRICS_FILE,"corrected metrics")
regime=load_optional(REGIME_FILE,"market-regime analysis")
holm_path=first_existing(HOLM_CANDIDATES)
holm=load_optional(holm_path,"Holm statistical tests")
stock_summary=load_optional(STOCK_SUMMARY_FILE,"stock-level summary")
stock_daily=load_optional(STOCK_DAILY_FILE,"stock-level daily returns")

# --------------------------- Product home / public entry point ---------------------------
if "fmp_entered_workspace" not in st.session_state:
    st.session_state.fmp_entered_workspace = False

if not st.session_state.fmp_entered_workspace:
    if IS_DEMO:
        st.warning("PUBLIC DEMO MODE — all displayed data are synthetic examples. They are not NSE data, audited project results or investment research findings.")
    st.markdown("""
    <div class="fmp-hero fmp-home-hero">
      <div class="fmp-eyebrow">QUANTITATIVE RESEARCH & ANALYTICS</div>
      <h1>FMP Quant Research</h1>
      <p>Explore systematic strategies, understand portfolio risk and learn how historical evidence supports investment research.</p>
      <div class="fmp-home-tags">
        <span class="fmp-chip">Historical strategy research</span>
        <span class="fmp-chip">NIFTY 200 TRI benchmark</span>
        <span class="fmp-chip">Transparent assumptions</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## Research, explained clearly")
    st.markdown(
        "A learning-oriented research workspace for comparing technical strategies on historical "
        "NIFTY 200 constituent data. Explore returns, risk, transaction costs and statistical "
        "evidence in one place."
    )

    home_cards = st.columns(3)
    home_content = [
        ("01", "Compare strategies", "Examine EMA, RSI, 20-day breakout and 52-week high plus volume strategies against the NIFTY 200 TRI benchmark."),
        ("02", "Understand risk", "Explore volatility, drawdowns, historical VaR and CVaR, rolling risk and monthly return patterns."),
        ("03", "Inspect the evidence", "Review transaction-cost sensitivity, market regimes, individual-stock results and statistical tests.")
    ]
    for col, (num, title, desc) in zip(home_cards, home_content):
        with col:
            st.markdown(
                f"<div class='fmp-home-card'><div class='fmp-home-number'>{num}</div>"
                f"<h3>{title}</h3><p>{desc}</p></div>",
                unsafe_allow_html=True
            )

    st.markdown("## What you can explore")
    journey_cols = st.columns([1, 1])
    with journey_cols[0]:
        st.markdown("""
        <div class="fmp-home-panel">
          <h3>For students and learners</h3>
          <ul>
            <li>Understand common performance and risk measures.</li>
            <li>Compare in-sample and out-of-sample results.</li>
            <li>See how transaction costs affect strategy outcomes.</li>
            <li>Learn why statistical significance matters.</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)
    with journey_cols[1]:
        st.markdown("""
        <div class="fmp-home-panel">
          <h3>For research exploration</h3>
          <ul>
            <li>Filter historical results by cost and evaluation period.</li>
            <li>Inspect individual-stock strategy simulations.</li>
            <li>Compare bull, sideways and bear market behaviour.</li>
            <li>Export tables for further study.</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("## Research scope & transparency")
    scope_cols = st.columns(4)
    scope_items = [
        ("4", "Technical strategies"),
        ("NIFTY 200", "Stock universe reference"),
        ("TRI", "Total-return benchmark"),
        ("5–30 bps", "Transaction-cost scenarios"),
    ]
    for col, (value, label) in zip(scope_cols, scope_items):
        with col:
            st.metric(label, value)

    st.markdown("""
    <div class="fmp-note">
      <b>Important research note:</b> This platform presents historical backtest and research outputs.
      Historical performance is not a forecast or a guarantee of future results. Individual-stock
      simulations are not the same as diversified portfolio results. Data coverage, constituent
      selection, execution timing, transaction costs and other modelling assumptions can affect
      interpretation. This is an educational research tool, not personalised investment advice.
    </div>
    """, unsafe_allow_html=True)

    home_left, home_right = st.columns([1, 2])
    with home_left:
        if st.button("Launch Research Workspace  →", type="primary", use_container_width=True):
            st.session_state.fmp_entered_workspace = True
            st.rerun()
    with home_right:
        st.caption("Opens the existing research workspaces. The V4 backtesting engine and audited CSV outputs are not modified.")

    st.markdown("---")
    st.caption("FMP Quant Research · Educational quantitative research interface · Historical data and methodology should be reviewed before drawing conclusions.")
    st.stop()

with st.sidebar:
    if st.button("← Product Home", use_container_width=True):
        st.session_state.fmp_entered_workspace = False
        st.rerun()

with st.sidebar:
    if IS_DEMO:
        st.warning("Synthetic demo data only")
    else:
        st.info("Local audited research files selected. Do not publish this mode until data rights are confirmed.")
    st.markdown("### RESEARCH CONTROLS")
    cost_label=st.selectbox("Transaction cost",list(RETURN_FILES.keys()),index=1)
    period_label=st.selectbox("Evaluation window",list(PERIODS.keys()),index=0)
    default_strats=STRATEGIES+["NIFTY 200 TRI"]
    selected_names=st.multiselect("Display series",list(SERIES.keys()),default=default_strats)
    st.markdown("---")
    st.caption("AUDITED DATA CONFIGURATION")
    st.markdown(f"<div class='fmp-chip'>Cost assumption · <b>{cost_label}</b></div>",unsafe_allow_html=True)
    st.markdown(f"<div class='fmp-chip'>Window · <b>{period_label}</b></div>",unsafe_allow_html=True)
    st.caption("The dashboard reads saved V4 outputs. It does not rerun the backtest.")

returns=read_csv_cached(str(RETURN_FILES[cost_label]))
returns["Date"]=pd.to_datetime(returns["Date"])
returns=returns.sort_values("Date").reset_index(drop=True)
returns=period_slice(returns,period_label)
period_key=PERIODS[period_label]
cost_key=cost_label.replace(" ","")
metric_period=metrics[(metrics["Cost"].astype(str).str.replace(" ","",regex=False)==cost_key)&(metrics["Period"]==period_key)] if metrics is not None else pd.DataFrame()
metric_map={r["Series"]:r for _,r in metric_period.iterrows()} if not metric_period.empty else {}
if not selected_names: selected_names=default_strats

st.markdown("""
<div class="fmp-hero">
 <div class="fmp-eyebrow">Institutional Quant Research · Financial Markets Project</div>
 <h1>FMP Quant Strategy Analytics</h1>
 <p>Systematic strategy evaluation · Portfolio risk · Stock-level research · Statistical validation</p>
</div>
""",unsafe_allow_html=True)
if IS_DEMO:
    st.warning("DEMO DATA — Synthetic tickers, returns, metrics and statistical values are generated for interface testing only. Do not interpret or cite them as actual findings.")
st.markdown(f"<div class='fmp-strip'><span class='fmp-chip'>Window: <b>{period_label}</b></span><span class='fmp-chip'>Transaction cost: <b>{cost_label}</b></span><span class='fmp-chip'>Observations: <b>{len(returns):,}</b></span><span class='fmp-chip'>Benchmark: <b>NIFTY 200 TRI</b></span></div>",unsafe_allow_html=True)


with st.expander("Metric glossary · understand the numbers", expanded=False):
    st.markdown("Short definitions for the measures used across this workspace. Interpret every metric in the context of the selected period, transaction cost and research limitations.")
    for term, full_name, definition in METRIC_GLOSSARY:
        st.markdown(f"**{term} — {full_name}**")
        st.write(definition)

# Sidebar-driven page navigation; this avoids overcrowded horizontal tabs.
page=st.radio("RESEARCH WORKSPACES",[
    "Executive Overview","Strategy Intelligence","Risk Command Centre","Stock Intelligence",
    "Cost & Regime Analysis","Statistical Research Lab","Research Export & Methodology"
],horizontal=True,label_visibility="collapsed")

# --------------------------- 1. Executive Overview ---------------------------
if page=="Executive Overview":
    st.markdown("### Executive Overview")
    st.caption("Portfolio-level results from the corrected common-warm-up V4 analysis.")
    focus_name=next((n for n in selected_names if n!="NIFTY 200 TRI"),"NIFTY 200 TRI")
    focus_key=SERIES[focus_name]
    focus_row=metric_map.get(focus_key)
    cols=st.columns(5)
    for col,(label,key,fmt) in zip(cols,[
        ("CAGR","CAGR","pct"),("Sharpe ratio","Sharpe_RF_7.19","ratio"),
        ("Annualised volatility","Annualized_Volatility","pct"),("Maximum drawdown","Max_Drawdown","pct"),
        ("Total return","Total_Return","pct")]):
        col.metric(label,metric_value(focus_row,key,fmt))
    st.markdown(f"<div class='fmp-note'>Headline series: <b>{focus_name}</b>. Metrics shown are read directly from the corrected metrics file for {cost_label} and {period_label.lower()}.</div>",unsafe_allow_html=True)
    left,right=st.columns([1.65,1])
    with left:
        st.markdown("#### Growth of ₹1")
        fig=go.Figure()
        for name in selected_names:
            key=SERIES[name]
            if key in returns:
                fig.add_trace(go.Scatter(x=returns.Date,y=equity_curve(returns[key]),name=name,mode="lines",line=dict(color=COLORS[name],width=2.5)))
        fig.update_layout(yaxis_title="Portfolio value (₹)",xaxis_title="Date",hovermode="x unified")
        show_chart(fig,420)
    with right:
        st.markdown("#### Strategy scorecard")
        if not metric_period.empty:
            score=metric_period[metric_period.Series.isin([SERIES[n] for n in selected_names])][["Series","CAGR","Sharpe_RF_7.19","Max_Drawdown"]].copy()
            score["Series"]=score.Series.replace({v:k for k,v in SERIES.items()})
            score=score.rename(columns={"Series":"Strategy","Sharpe_RF_7.19":"Sharpe","Max_Drawdown":"Max DD"})
            st.dataframe(score.style.format({"CAGR":"{:.2%}","Sharpe":"{:.3f}","Max DD":"{:.2%}"}),width="stretch",hide_index=True,height=350)
        else: st.info("No matching metric rows for this filter.")
    st.markdown("#### Performance metrics")
    learning_note("<b>Reading the scorecard:</b> CAGR summarises annualised growth, Sharpe relates excess return to volatility, and maximum drawdown captures the deepest historical peak-to-trough fall. No single measure is sufficient to rank strategies.")
    display=["Series","Observations","Total_Return","CAGR","Annualized_Volatility","Sharpe_RF_7.19","Max_Drawdown","Historical_VaR_95_Daily","Historical_CVaR_95_Daily","Positive_Days_Pct"]
    table=metric_period[metric_period.Series.isin([SERIES[n] for n in selected_names])][display].copy() if not metric_period.empty else pd.DataFrame()
    if not table.empty:
        table=pretty_series(table).rename(columns={"Series":"Series / benchmark","Total_Return":"Total return","Annualized_Volatility":"Annualised volatility","Sharpe_RF_7.19":"Sharpe (RF 7.19%)","Max_Drawdown":"Max drawdown","Historical_VaR_95_Daily":"Daily VaR 95%","Historical_CVaR_95_Daily":"Daily CVaR 95%","Positive_Days_Pct":"Positive days"})
        st.dataframe(table.style.format({c:"{:.2%}" for c in ["Total return","CAGR","Annualised volatility","Max drawdown","Daily VaR 95%","Daily CVaR 95%","Positive days"]}|{"Sharpe (RF 7.19%)":"{:.3f}"}),width="stretch",hide_index=True)
        export_csv(table,"fmp_performance_metrics.csv","Download performance table")

# --------------------------- 2. Strategy Intelligence ---------------------------
elif page=="Strategy Intelligence":
    st.markdown("### Strategy Intelligence")
    st.caption("Compare systematic strategy behaviour against the NIFTY 200 TRI benchmark.")
    selected_strategy_names=[n for n in selected_names if n!="NIFTY 200 TRI"]
    col1,col2=st.columns(2)
    with col1:
        st.markdown("#### Cumulative wealth comparison")
        chart_guide("The chart compounds daily returns for each selected strategy and the benchmark. A higher ending value indicates greater cumulative growth over this window, but does not show the risk taken along the way.")
        fig=go.Figure()
        for name in selected_names:
            key=SERIES[name]
            if key in returns: fig.add_trace(go.Scatter(x=returns.Date,y=equity_curve(returns[key]),name=name,line=dict(color=COLORS[name],width=2.4)))
        fig.update_layout(yaxis_title="Growth of ₹1",hovermode="x unified")
        show_chart(fig,440)
    with col2:
        st.markdown("#### CAGR comparison")
        chart_guide("CAGR annualises the compounded return over the selected window. It is useful for comparing growth rates, but should be read alongside drawdown, volatility and out-of-sample evidence.")
        df=metric_period[metric_period.Series.isin([SERIES[n] for n in selected_names])].copy()
        if not df.empty:
            df["Display"]=df.Series.replace({v:k for k,v in SERIES.items()})
            fig=px.bar(df,x="Display",y="CAGR",color="Display",color_discrete_map=COLORS,text_auto=".1%")
            fig.update_layout(showlegend=False,yaxis_tickformat=".0%",xaxis_title="",yaxis_title="CAGR")
            show_chart(fig,440)
    st.markdown("#### Daily return distribution")
    chart_guide("The violin shape summarises the distribution of daily returns. Wider sections indicate return values that occurred more frequently; the box overlay helps show the central range.")
    cols=[SERIES[n] for n in selected_names if SERIES[n] in returns]
    if cols:
        long=returns[["Date"]+cols].melt(id_vars="Date",var_name="Series",value_name="Daily return")
        long["Series"]=long.Series.replace({v:k for k,v in SERIES.items()})
        fig=px.violin(long,x="Series",y="Daily return",color="Series",color_discrete_map=COLORS,box=True,points=False)
        fig.update_layout(showlegend=False)
        show_chart(fig,390)

# --------------------------- 3. Risk Command Centre ---------------------------
elif page=="Risk Command Centre":
    st.markdown("### Risk Command Centre")
    st.caption("Risk visualisations are derived from the saved daily portfolio-return series; headline performance metrics remain sourced from the corrected metrics CSV.")
    risk_names=[n for n in selected_names if SERIES[n] in returns]
    left,right=st.columns(2)
    with left:
        st.markdown("#### Drawdown profile")
        chart_guide("Drawdown measures the percentage decline from the previous cumulative-wealth peak. Values below zero show how far the strategy was below its prior high at each date.")
        fig=go.Figure()
        for n in risk_names: fig.add_trace(go.Scatter(x=returns.Date,y=drawdown_series(returns[SERIES[n]]),name=n,line=dict(color=COLORS[n],width=2)))
        fig.update_layout(yaxis_tickformat=".0%",yaxis_title="Drawdown",hovermode="x unified")
        show_chart(fig,410)
    with right:
        st.markdown("#### Rolling 63-session volatility")
        chart_guide("This is the annualised standard deviation of the previous 63 trading-session returns. It shows how realised variability changed over time; it is not a forecast of future risk.")
        fig=go.Figure()
        for n in risk_names:
            rolling=returns[SERIES[n]].rolling(63).std()*np.sqrt(252)
            fig.add_trace(go.Scatter(x=returns.Date,y=rolling,name=n,line=dict(color=COLORS[n],width=2)))
        fig.update_layout(yaxis_tickformat=".0%",yaxis_title="Annualised volatility",hovermode="x unified")
        show_chart(fig,410)
    st.markdown("#### Rolling 63-session Sharpe ratio (7.19% annual risk-free rate)")
    chart_guide("The rolling estimate compares annualised excess return with annualised volatility over the previous 63 sessions. Short windows can produce noisy values, especially when volatility is low.")
    fig=go.Figure()
    rf_daily=(1+0.0719)**(1/252)-1
    for n in risk_names:
        r=returns[SERIES[n]]
        roll_mean=r.rolling(63).mean()*252
        roll_vol=r.rolling(63).std()*np.sqrt(252)
        roll_sharpe=(roll_mean-0.0719)/roll_vol.replace(0,np.nan)
        fig.add_trace(go.Scatter(x=returns.Date,y=roll_sharpe,name=n,line=dict(color=COLORS[n],width=2)))
    fig.update_layout(yaxis_title="Rolling Sharpe",hovermode="x unified")
    show_chart(fig,390)
    st.markdown("#### Monthly return heatmap")
    chart_guide("Each cell is the compounded return for one calendar month. The shared colour scale allows visual comparison across strategies; read the printed percentage in the cell for the exact return.")
    st.caption("A common colour scale is calculated from the combined monthly returns of all four strategies and the NIFTY 200 TRI benchmark at the selected transaction cost. This keeps colour intensity comparable when you switch strategies.")
    heat_name=st.selectbox("Select series for monthly heatmap",risk_names,index=0 if risk_names else None)
    if heat_name:
        # Selected series is shown in the heatmap, but the scale is calibrated
        # across the complete strategy set plus benchmark to preserve comparability.
        month_order=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
        monthly_by_series={}
        for series_name in STRATEGIES+["NIFTY 200 TRI"]:
            series_key=SERIES[series_name]
            if series_key not in returns.columns:
                continue
            monthly_by_series[series_name]=returns.set_index("Date")[series_key].resample("ME").apply(lambda x:(1+x).prod()-1).dropna()
        if not monthly_by_series:
            st.info("Monthly return data is unavailable for the selected cost assumption.")
        else:
            combined_monthly=pd.concat(monthly_by_series,axis=1)
            finite_abs=combined_monthly.to_numpy(dtype=float)
            finite_abs=np.abs(finite_abs[np.isfinite(finite_abs)])
            max_abs=float(finite_abs.max()) if finite_abs.size else 0.01
            # Round the symmetric limit up to a whole percentage point.
            scale_limit=max(0.01, np.ceil(max_abs*100)/100)
            selected_monthly=monthly_by_series.get(heat_name)
            if selected_monthly is None:
                st.info("Monthly return data is unavailable for this series.")
            else:
                temp=selected_monthly.to_frame("Monthly return")
                temp["Year"]=temp.index.year;temp["Month"]=temp.index.strftime("%b")
                pivot=temp.pivot(index="Year",columns="Month",values="Monthly return")
                pivot=pivot.reindex(columns=month_order)
                tickvals=np.linspace(-scale_limit,scale_limit,5)
                ticktext=[f"{v:.0%}" for v in tickvals]
                fig=px.imshow(
                    pivot,x=pivot.columns,y=pivot.index,
                    color_continuous_scale=[[0,"#b94b58"],[.5,"#182b40"],[1,"#27b69c"]],
                    zmin=-scale_limit,zmax=scale_limit,aspect="auto",text_auto=".1%",
                    labels={"color":"Monthly return"}
                )
                fig.update_layout(
                    coloraxis_colorbar=dict(title="Monthly return",tickmode="array",tickvals=tickvals,ticktext=ticktext),
                    title=dict(text=f"{heat_name} · monthly returns",x=.02),
                    yaxis_title="Year",xaxis_title="Month"
                )
                st.markdown(f"<div class='fmp-note'>Common colour range across all strategies and NIFTY 200 TRI: <b>{-scale_limit:.0%} to +{scale_limit:.0%}</b>. Exact monthly returns are printed in each cell.</div>",unsafe_allow_html=True)
                show_chart(fig,320)

# --------------------------- 4. Stock Intelligence ---------------------------
elif page=="Stock Intelligence":
    st.markdown("### Stock Intelligence")
    st.caption("Standalone single-stock simulations at 10 bps. These are not additive contributions to the equal-weight portfolio.")
    if stock_summary is None:
        st.error("Stock summary is missing. Place stock_level_strategy_summary_10bps.csv in 08_Stock_Attribution_Data.")
    else:
        sdf=stock_summary[stock_summary["Cost_bps_one_way"]==10].copy()
        sdf["Strategy_Name"]=sdf.Strategy.replace({v:k for k,v in SERIES.items()})
        a,b=st.columns([1,1])
        with a: stock_strategy=st.selectbox("Strategy",STRATEGIES,key="v10_stock_strategy")
        sub=sdf[sdf.Strategy_Name==stock_strategy].copy()
        tickers=sorted(sub.Ticker.dropna().unique().tolist())
        with b:
            ticker_query=st.text_input("Find a ticker",placeholder="Type part of a ticker, e.g. RELI",key="v13_ticker_search").strip().upper()
            matching_tickers=[t for t in tickers if ticker_query in str(t).upper()] if ticker_query else tickers
            if not matching_tickers:
                st.warning("No ticker matches that search. Try a shorter ticker name.")
                matching_tickers=tickers
            ticker=st.selectbox("NIFTY 200 ticker",matching_tickers,key="v13_stock_ticker")
        row=sub[sub.Ticker==ticker].iloc[0]
        colmap={"Full sample":("Strategy_Full_CAGR","Strategy_Full_Sharpe","Strategy_Full_Max_Drawdown","Strategy_Full_Annualised_Volatility","Strategy_Full_Sortino"),"Development":("Strategy_Development_CAGR","Strategy_Development_Sharpe","Strategy_Development_Max_Drawdown",None,None),"Out-of-sample":("Strategy_OutOfSample_CAGR","Strategy_OutOfSample_Sharpe","Strategy_OutOfSample_Max_Drawdown",None,None)}
        cagr_col,sharpe_col,dd_col,vol_col,sort_col=colmap[period_label]
        k=st.columns(5 if vol_col else 4)
        k[0].metric("Standalone CAGR",metric_value(row,cagr_col))
        k[1].metric("Standalone Sharpe",metric_value(row,sharpe_col,"ratio"))
        k[2].metric("Maximum drawdown",metric_value(row,dd_col))
        k[3].metric("Market exposure",metric_value(row,"Market_Exposure"))
        if vol_col: k[4].metric("Annualised volatility",metric_value(row,vol_col))
        metric_help("Standalone results", "These figures describe one stock's isolated historical simulation. They are not portfolio-level performance or additive stock contributions.")
        if stock_daily is not None:
            daily=stock_daily[(stock_daily.Ticker==ticker)&(stock_daily.Strategy==SERIES[stock_strategy])].copy()
            daily["Date"]=pd.to_datetime(daily.Date);daily=daily.sort_values("Date")
            daily=period_slice(daily,period_label)
            if not daily.empty:
                daily["Strategy equity"]=equity_curve(daily.Strategy_Return)
                daily["Buy & Hold equity"]=equity_curve(daily.BuyHold_Return)
                fig=go.Figure()
                fig.add_trace(go.Scatter(x=daily.Date,y=daily["Strategy equity"],name="Strategy",line=dict(color="#39d0b2",width=2.5)))
                fig.add_trace(go.Scatter(x=daily.Date,y=daily["Buy & Hold equity"],name="Buy & Hold",line=dict(color="#e5edf7",width=2)))
                fig.update_layout(title=f"{ticker} · Standalone strategy versus Buy & Hold",yaxis_title="Growth of ₹1",hovermode="x unified")
                show_chart(fig,410)
                chart_guide("This compares the selected stock's standalone strategy simulation with holding the stock throughout the same window. It is not a contribution to the equal-weight portfolio.")
                daily["Drawdown"]=drawdown_series(daily.Strategy_Return)
                fig=px.area(daily,x="Date",y="Drawdown",title="Standalone strategy drawdown",color_discrete_sequence=["#39d0b2"])
                fig.update_layout(yaxis_tickformat=".0%")
                show_chart(fig,300)
                chart_guide("The area shows the standalone stock strategy's decline from its own prior wealth peak. Deeper negative values represent larger historical drawdowns.")
            else: st.info("No daily observations available for this ticker and selected window.")
        else: st.info("Daily stock file not found; standalone summary metrics and rankings remain available.")
        st.markdown("#### Universe ranking")
        rank_col={"Full sample":"Strategy_Full_CAGR","Development":"Strategy_Development_CAGR","Out-of-sample":"Strategy_OutOfSample_CAGR"}[period_label]
        n=st.slider("Number of stocks per ranking",5,25,10)
        l,r=st.columns(2)
        with l: st.dataframe(sub.nlargest(n,rank_col)[["Ticker",rank_col]].rename(columns={rank_col:"CAGR"}).style.format({"CAGR":"{:.2%}"}),width="stretch",hide_index=True)
        with r: st.dataframe(sub.nsmallest(n,rank_col)[["Ticker",rank_col]].rename(columns={rank_col:"CAGR"}).style.format({"CAGR":"{:.2%}"}),width="stretch",hide_index=True)
        export_csv(sub,"fmp_stock_universe_ranking.csv","Download stock universe ranking")
        st.info("The stock-level file covers the eligible sample, not every current NIFTY 200 constituent. The original eligibility screen and survivorship limitations should be disclosed.")

# --------------------------- 5. Cost & Regime Analysis ---------------------------
elif page=="Cost & Regime Analysis":
    st.markdown("### Cost & Regime Analysis")
    st.markdown("#### Transaction-cost sensitivity")
    chart_guide("This compares saved CAGR estimates across the four one-way cost assumptions. A downward slope indicates that higher assumed trading costs reduce the strategy's historical growth.")
    sens=metrics[metrics.Period==period_key].copy() if metrics is not None else pd.DataFrame()
    if not sens.empty:
        sens["Cost_bps"]=sens.Cost.astype(str).str.replace("bps","",regex=False).astype(int)
        sens["Strategy_Name"]=sens.Series.replace({v:k for k,v in SERIES.items()})
        sens=sens[sens.Strategy_Name.isin(selected_names)]
        fig=px.line(sens,x="Cost_bps",y="CAGR",color="Strategy_Name",color_discrete_map=COLORS,markers=True)
        fig.update_layout(xaxis_title="One-way transaction cost (bps)",yaxis_title="CAGR",yaxis_tickformat=".0%",hovermode="x unified")
        show_chart(fig,390)
        st.dataframe(sens[["Cost","Strategy_Name","CAGR","Sharpe_RF_7.19","Max_Drawdown"]].rename(columns={"Strategy_Name":"Strategy","Sharpe_RF_7.19":"Sharpe","Max_Drawdown":"Max drawdown"}).style.format({"CAGR":"{:.2%}","Sharpe":"{:.3f}","Max drawdown":"{:.2%}"}),width="stretch",hide_index=True)
        export_csv(sens,"fmp_transaction_cost_sensitivity.csv","Download cost sensitivity data")
    st.markdown("#### Performance across market regimes")
    chart_guide("Regime results are descriptive annualised arithmetic returns within the labelled market conditions. Sample sizes differ, so compare them cautiously and do not treat them as causal evidence.")
    if regime is not None:
        reg=regime[regime.Strategy.isin([SERIES[n] for n in selected_names])].copy()
        reg["Strategy_Name"]=reg.Strategy.replace({v:k for k,v in SERIES.items()})
        fig=px.bar(reg,x="Regime",y="Annualised_Arithmetic_Return",color="Strategy_Name",color_discrete_map=COLORS,barmode="group")
        fig.update_layout(yaxis_tickformat=".0%",yaxis_title="Annualised arithmetic return")
        show_chart(fig,390)
        st.dataframe(reg.drop(columns=["Strategy"]).rename(columns={"Strategy_Name":"Strategy","Annualised_Arithmetic_Return":"Annualised arithmetic return","Annualised_Volatility":"Annualised volatility","Sharpe_Ratio":"Sharpe"}).style.format({"Annualised arithmetic return":"{:.2%}","Annualised volatility":"{:.2%}","Sharpe":"{:.3f}"}),width="stretch",hide_index=True)
        st.warning("Market-regime results are descriptive. The Bear regime has only 58 observations; interpret those estimates cautiously. Regime results are supplied at 10 bps.")

# --------------------------- 6. Statistical Research Lab ---------------------------
elif page=="Statistical Research Lab":
    st.markdown("### Statistical Research Lab")
    learning_note("<b>What significance means:</b> These are saved Newey-West HAC and Holm-adjusted results. A result below the 5% threshold is statistically significant under the specified test assumptions; it does not prove future profitability or out-of-sample robustness.")
    st.caption("Displays the saved Newey-West HAC and Holm multiple-testing results; no tests are recalculated by this dashboard.")
    if holm is not None:
        h=holm.copy();h["Strategy_Name"]=h.Strategy.replace({v:k for k,v in SERIES.items()})
        h=h[h.Period==period_key]
        h["Significance"] = np.where(h.Significant_5pct,"Significant at 5%","Not significant at 5%")
        a,b,c=st.columns(3)
        a.metric("Tests displayed",f"{len(h):,}")
        b.metric("Significant after Holm",f"{int(h.Significant_5pct.sum())}")
        c.metric("Adjustment", "Holm")
        fig=px.bar(h,x="Strategy_Name",y="Holm_Adjusted_p",color="Significance",color_discrete_map={"Significant at 5%":"#39d0b2","Not significant at 5%":"#71839a"},text_auto=".3f")
        fig.add_hline(y=.05,line_dash="dash",line_color="#f4b860",annotation_text="5% threshold")
        fig.update_layout(yaxis_title="Holm-adjusted p-value",xaxis_title="")
        show_chart(fig,380)
        st.dataframe(h[["Strategy_Name","Observations","Mean_Daily_Excess_vs_TRI","Newey_West_t","Raw_p","Holm_Adjusted_p","Significance"]].rename(columns={"Strategy_Name":"Strategy","Mean_Daily_Excess_vs_TRI":"Mean daily excess vs TRI","Newey_West_t":"Newey-West t-statistic","Raw_p":"Raw p-value","Holm_Adjusted_p":"Holm-adjusted p-value"}).style.format({"Mean daily excess vs TRI":"{:.5%}","Newey-West t-statistic":"{:.3f}","Raw p-value":"{:.4f}","Holm-adjusted p-value":"{:.4f}"}),width="stretch",hide_index=True)
        export_csv(h,"fmp_holm_statistical_tests.csv","Download statistical test results")
        st.info("Interpretation: statistical significance in the full or development sample does not establish out-of-sample robustness. Use the OOS results as a separate validation check.")
    else:
        st.warning("Holm-adjusted statistical test CSV not found. Place FMP_V4_Corrected_Holm_Tests_10bps.csv or Holm_Tests_10bps.csv in 05_Corrected_Analysis_Outputs.")

# --------------------------- 7. Research Export & Methodology ---------------------------
elif page=="Research Export & Methodology":
    st.markdown("### Research Export & Methodology")
    st.markdown("#### Download current portfolio daily returns")
    export_csv(returns,"fmp_daily_portfolio_returns.csv","Download selected daily returns")
    st.markdown("#### Download corrected performance metrics")
    export_csv(metric_period,"fmp_corrected_performance_metrics.csv","Download corrected metrics")
    if regime is not None: export_csv(regime,"fmp_market_regime_analysis_10bps.csv","Download market-regime data")
    if holm is not None: export_csv(holm,"fmp_holm_tests_10bps.csv","Download Holm test data")
    st.markdown("#### Methodology reference")
    learning_note("<b>Signal timing:</b> A signal is formed using information available at the completed session and is applied from the next session. This avoids assuming execution at the same close that generated the signal.")
    st.markdown("""
**Research universe:** current NIFTY 200 constituents, subject to the documented eligibility screen (182 eligible stocks).

**Strategies:** EMA 20/50 crossover; RSI(14), entry below 30 and exit above 50; 20-session breakout; 52-week high proximity (within 5%) with volume at least 1.5 times the prior 20-session average.

**Execution convention:** signals use completed-session information and positions are applied from the next session.

**Portfolio construction:** equal weight across active signals; cash when no eligible stock has an active signal.

**Benchmark:** NIFTY 200 Total Returns Index (TRI). Transaction-cost scenarios: 5, 10, 20 and 30 bps one-way.

**Evaluation window:** common aligned sample 15 December 2022–10 December 2026; development through 11 June 2025; out-of-sample from 12 June 2025. Risk-free rate used in saved performance metrics: 7.19%.
""")
    st.markdown("#### Research limitations to disclose")
    st.markdown("- The universe is based on current constituents, creating survivorship/selection limitations.\n- The eligibility screen uses sample endpoint information.\n- The 52-week strategy was added after examining earlier results; disclose strategy-selection bias.\n- The Bear regime contains only 58 observations.\n- Standalone stock simulations are not portfolio P&L attribution.\n- The dashboard displays audited outputs and derived visualisations; it does not establish causal effects or guarantee future performance.")

    st.markdown("---")
    st.markdown("### Research transparency & data governance")
    st.caption("This section documents what the current research package supports, what has been independently reconciled, and what still requires confirmation before public distribution.")

    with st.expander("1. Data provenance and coverage", expanded=True):
        st.markdown("""
**Research universe:** NIFTY 200 historical constituent data, screened to 182 eligible stocks; 18 stocks were excluded by the documented eligibility screen.

**Underlying collection window:** 10 December 2021–10 December 2026, as recorded in the project data-collection and audit materials.

**Common evaluation window:** 15 December 2022–10 December 2026, after the common warm-up/alignment procedure; 983 aligned observations.

**Benchmark:** NIFTY 200 Total Returns Index (TRI).

**Source-file traceability:** The project submission package contains the combined NIFTY 200 historical TRI input and the derived/audited return datasets. The exact upstream market-data vendor, retrieval timestamp, redistribution rights and licence terms must be confirmed from the original data-source records before public deployment. This dashboard does not infer or invent those details.
""")
        st.markdown("<div class='fmp-note'><b>Public-release action:</b> add the exact provider name, source URL or terminal/database reference, retrieval date, and applicable data-use/redistribution terms to the project’s source register. Do not publish raw market data unless its licence permits redistribution.</div>", unsafe_allow_html=True)

    with st.expander("2. Eligibility and data-quality checks"):
        st.markdown("""
The final reproducibility audit records 1,236 dates, 182 eligible stocks and 18 excluded stocks. The universe-eligibility report contains one row for each of the 200 tickers and records valid/missing observations, coverage, endpoint presence and the eligibility reason.

Eligibility is based on full-sample endpoint availability and permits at most one isolated missing observation. The 360ONE.NS row in the supplied eligibility report records 1,235 valid observations and one missing observation. The eligibility rule and any treatment/imputation of that observation should be disclosed when presenting results.

**Important:** Eligibility is not a neutral pre-selection. Requiring current/full-period coverage can exclude delisted, newly listed or incomplete securities and creates survivorship/selection bias.
""")
        elig_candidates = [
            AUDIT / "universe_eligibility_report.csv",
            AUDIT / "Universe_Eligibility_Report.csv",
            BASE / "universe_eligibility_report.csv",
            BASE / "FMP_V4_Repro_Audit_10bps" / "universe_eligibility_report.csv",
        ]
        elig_path = next((p for p in elig_candidates if p.exists()), None)
        if elig_path:
            try:
                elig_df = pd.read_csv(elig_path)
                st.caption(f"Eligibility report detected: {elig_path.name} · {len(elig_df):,} ticker records")
                cols = [c for c in ["Ticker","Valid_Observations","Missing_Observations","Coverage_Ratio","Eligible_Primary_Sample","Eligibility_Reason"] if c in elig_df.columns]
                if cols:
                    st.dataframe(elig_df[cols].head(12), width="stretch", hide_index=True)
                export_csv(elig_df, "fmp_universe_eligibility_report.csv", "Download eligibility report")
            except Exception as exc:
                st.warning(f"Eligibility report exists but could not be read: {exc}")
        else:
            st.warning("Universe-eligibility CSV was not found in the expected audit locations. The summary above reflects the final audit note; place the report in 06_Audit_and_Quality_Reports to display and export it here.")

    with st.expander("3. Backtest protocol and reproducibility"):
        st.markdown("""
| Item | Documented protocol |
|---|---|
| Strategies | EMA 20/50; RSI(14) entry below 30 / exit above 50; 20-session breakout; 52-week high proximity within 5% plus volume ≥1.5× prior 20-session average |
| Signal timing | Signal uses completed-session information; execution is shifted to the next session |
| Portfolio construction | Equal weight across active signals; cash when no eligible signal is active |
| Benchmark | NIFTY 200 TRI |
| Risk-free rate | 7.19% annual rate in saved performance metrics |
| Common sample | 15-Dec-2022 to 10-Dec-2026; 983 observations |
| Development | 613 observations through 11-Jun-2025 |
| Out-of-sample | 370 observations from 12-Jun-2025 |
| Cost scenarios | 5, 10, 20 and 30 bps one-way in the dashboard inputs |

The dashboard reads saved V4 outputs and derives presentation-level summaries/visualisations. It does not rerun the V4 engine or rewrite audited source files.
""")
        st.caption("Reproducibility requires retaining the exact input data, engine version, configuration, output files and audit notes together. Keep the V4 engine and audited data read-only.")

    with st.expander("4. Independent audit status and reconciliation"):
        st.markdown("""
**10 bps baseline:** The final reproducibility audit independently reran the raw V4 engine at 10 bps and reconciled the corrected 983-date strategy/TRI-aligned return series, corrected performance metrics and corrected Holm-adjusted statistical tests.

**Documented alignment correction:** The original common-date aligned file omitted the stock-only session return from 15-Jan-2026. The corrected 16-Jan-2026 common-date return compounds the 15-Jan and 16-Jan stock returns. This affected one date; the maximum difference was 0.00014255 (approximately 1.43 bps) for the 52-week-high + volume strategy. TRI alignment was already correct.

**Cost-scenario qualification:** The final audit note explicitly states that the 5, 20 and 30 bps sensitivity scenarios had not yet been independently rerun and reconciled in that audit. Therefore, do not describe all four cost scenarios as independently audited. The 10 bps baseline is the independently reconciled baseline documented in the final audit note.
""")
        audit_readme = AUDIT / "README_Final_Audit.txt"
        if audit_readme.exists():
            st.markdown("<div class='fmp-note'><b>Audit file detected:</b> Final audit README found in 06_Audit_and_Quality_Reports.</div>", unsafe_allow_html=True)
        else:
            st.warning("Final audit README not detected at the expected location. Keep the final audit note with the submitted package for a complete audit trail.")

    with st.expander("5. Statistical interpretation and limitations"):
        st.markdown("""
- Development-period performance is model-development evidence, not independent validation.
- Out-of-sample performance is reported separately and should not be merged with development results when assessing robustness.
- Newey-West HAC inference in the final 10 bps audit uses 5 lags; Holm adjustment addresses multiple testing within the specified test family.
- Statistical significance does not establish economic significance, causal effectiveness or future profitability.
- The fourth strategy was added after earlier results had been examined; strategy-selection/data-mining bias should be disclosed.
- The current-constituent universe and endpoint-based eligibility create survivorship/selection limitations.
- Transaction costs are simplified assumptions and may not capture market impact, taxes, slippage, liquidity constraints or all brokerage/exchange charges.
- Standalone stock simulations are not portfolio P&L attribution.
- Historical results are not live trading results, investment recommendations or guarantees.
""")

    with st.expander("6. Public-release checklist"):
        st.markdown("""
Before making the platform publicly accessible, complete and document:
""")
        release_items = [
            "Confirm the exact market-data provider/source and retrieval dates.",
            "Verify redistribution/licensing rights for raw data and derived datasets.",
            "Reconcile the 5, 20 and 30 bps scenarios independently or label their audit status clearly.",
            "Retain the V4 engine version, configuration, audit notes and source files in a versioned archive.",
            "Document missing-value handling, zero-volume observations and any imputation rules in the final report.",
            "Publish the methodology, limitations and non-advisory disclaimer alongside the platform.",
            "Test the deployed app with a clean environment and confirm that no local-only paths or private files are exposed.",
        ]
        for item in release_items:
            st.markdown(f"- [ ] {item}")
    st.markdown("#### Data package status")
    if IS_DEMO:
        st.caption("The files listed below are generated synthetic demo files, not audited research datasets.")
    status_rows=[]
    for label,path in [("5 bps daily returns",RETURN_FILES["5 bps"]),("10 bps daily returns",RETURN_FILES["10 bps"]),("20 bps daily returns",RETURN_FILES["20 bps"]),("30 bps daily returns",RETURN_FILES["30 bps"]),("Corrected metrics",METRICS_FILE),("Market regime data",REGIME_FILE),("Stock summary",STOCK_SUMMARY_FILE),("Stock daily returns",STOCK_DAILY_FILE)]:
        status_rows.append({"Dataset":label,"Status":"Available" if path.exists() else "Missing","Size (MB)":round(path.stat().st_size/1e6,2) if path.exists() else None})
    st.dataframe(pd.DataFrame(status_rows),width="stretch",hide_index=True)

st.markdown("---")
st.caption("FMP Quant Research Platform V15 · Separate public synthetic demo and local audited-research environment · V4 engine and audited source files remain unchanged.")
