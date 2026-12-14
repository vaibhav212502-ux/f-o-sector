import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import requests
import gzip
import json
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="F&O Sector RVOL Scanner", layout="wide")

APP_PASSWORD = "trading2026"

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🔒 प्राइवेट F&O सेक्टर स्कैनर")
    pwd = st.text_input("टूल खोलने के लिए अपना पासवर्ड डालें:", type="password")
    if st.button("लॉगिन करें"):
        if pwd == APP_PASSWORD:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("ग़लत पासवर्ड! कृपया सही पासवर्ड डालें।")
    st.stop()

SECTORS_FNO = {
    "AUTO": ["MARUTI", "TATAMOTORS", "M&M", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR", "ASHOKLEY", "BHARATFORG", "MOTHERSON", "BOSCHLTD", "BALKRISIND", "MRF", "APOLLOTYRE", "EXIDEIND"],
    "PVT BANK": ["HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "BANDHANBNK", "RBLBANK"],
    "FINNIFTY": ["HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "SBIN", "BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "CHOLAFIN", "MUTHOOTFIN", "JIOFIN", "SBILIFE", "HDFCLIFE", "ICICIGI", "ICICIPRULI", "RECLTD", "PFC", "LICHSGFIN", "ABCAPITAL", "LTF"],
    "REALTY": ["DLF", "LODHA", "GODREJPROP", "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD"],
    "BANKNIFTY": ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "PNB", "BANKBARODA", "CANBK", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "BANDHANBNK", "RBLBANK"],
    "CONSUMPTION": ["ITC", "HINDUNILVR", "BHARTIARTL", "M&M", "MARUTI", "TITAN", "ASIANPAINT", "TRENT", "NESTLEIND", "BRITANNIA", "TATACONSUM", "VBL", "DMART", "INDIGO", "ZOMATO", "APOLLOHOSP", "DLF", "HAVELLS", "DIXON"],
    "NIFTY": ["RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "BHARTIARTL", "INFY", "SBIN", "LICI", "ITC", "HINDUNILVR", "LT", "BAJFINANCE", "HCLTECH", "MARUTI", "SUNPHARMA", "ADANIENT", "KOTAKBANK", "TITAN", "ONGC", "TATAMOTORS", "NTPC", "AXISBANK", "ADANIPORTS", "ULTRACEMCO", "ASIANPAINT", "COALINDIA", "BAJAJFINSV", "BAJAJ-AUTO", "POWERGRID", "NESTLEIND", "WIPRO", "M&M", "IOC", "JIOFIN", "HAL", "DLF", "BEL", "VBL", "TRENT", "ZOMATO", "JSWSTEEL", "TATASTEEL", "SIEMENS", "GRASIM", "TECHM", "HINDALCO", "SBILIFE", "HDFCLIFE", "DRREDDY", "CIPLA"],
    "INFRA": ["LT", "RELIANCE", "BHARTIARTL", "NTPC", "POWERGRID", "ULTRACEMCO", "ONGC", "ADANIPORTS", "GRASIM", "INDIGO", "IOC", "BPCL", "GAIL", "TATAPOWER", "SIEMENS", "ABB", "CUMMINSIND", "DLF", "GODREJPROP", "CONCOR", "BHEL"],
    "PSU BANK": ["SBIN", "PNB", "BANKBARODA", "CANBK", "UNIONBANK", "INDIANB"],
    "OIL & GAS": ["RELIANCE", "ONGC", "IOC", "BPCL", "HPCL", "GAIL", "PETRONET", "IGL", "MGL", "GUJGASLTD", "OIL"],
    "MIDCAP": ["PERSISTENT", "COFORGE", "MPHASIS", "DIXON", "POLYCAB", "ASTRAL", "SUPREMEIND", "VOLTAS", "CUMMINSIND", "BHEL", "ASHOKLEY", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "LUPIN", "AUROPHARMA", "MAXHEALTH", "OBEROIRLTY", "PRESTIGE", "PETRONET", "PIIND", "SRF", "UPL", "CONCOR", "IRCTC"],
    "SERVICES": ["HDFCBANK", "ICICIBANK", "TCS", "INFY", "BHARTIARTL", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE", "HCLTECH", "ADANIPORTS", "INDIGO", "ZOMATO", "IRCTC", "CONCOR", "NAUKRI", "DMART", "TRENT"],
    "CAPITAL MRKT": ["BSE", "MCX", "CDSL", "ANGELONE", "CAMS", "HDFCAMC", "IEX"],
    "FMCG": ["ITC", "HINDUNILVR", "NESTLEIND", "BRITANNIA", "TATACONSUM", "GODREJCP", "DABUR", "MARICO", "COLPAL", "UNITDSPR", "UBL", "VBL", "JUBLFOOD"],
    "COMMODITIES": ["RELIANCE", "ULTRACEMCO", "JSWSTEEL", "TATASTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "COALINDIA", "GRASIM", "AMBUJACEM", "ACC", "SHREECEM", "SRF", "PIIND", "UPL", "ONGC", "NMDC"],
    "HEALTHCARE": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ZYDUSLIFE", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "APOLLOHOSP", "MAXHEALTH", "SYNGENE", "LALPATHLAB"],
    "DEFENCE": ["HAL", "BEL", "MAZDOCK", "BDL", "SOLARINDS", "BHARATFORG", "ASTRAMICRO"],
    "CONSR DURBL": ["TITAN", "DIXON", "HAVELLS", "VOLTAS", "CROMPTON", "BATAINDIA", "KALYANKJIL", "BLUESTARCO", "WHIRLPOOL"],
    "ENERGY": ["RELIANCE", "NTPC", "POWERGRID", "ONGC", "COALINDIA", "IOC", "BPCL", "HPCL", "GAIL", "TATAPOWER", "ADANIPOWER", "ADANIGREEN", "JSWENERGY", "NHPC", "TORNTPOWER"],
    "PHARMA": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ZYDUSLIFE", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "GRANULES", "IPCALAB", "ABBOTINDIA"],
    "CHEMICALS": ["SRF", "DEEPAKNTR", "PIIND", "UPL", "NAVINFLUOR", "ATUL", "AARTIIND", "TATACHEM", "COROMANDEL", "CHAMBLFERT", "GNFC", "FLUOROCHEM"],
    "METAL": ["TATASTEEL", "JSWSTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "SAIL", "NMDC", "NATIONALUM", "HINDCOPPER", "COALINDIA"],
    "IT": ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT", "COFORGE", "MPHASIS", "LTTS", "OFSS", "BSOFT"]
}

st.sidebar.header("⚙️ डेटा और API सेटिंग्स")
mode = st.sidebar.radio("डेटा मोड चुनें:", ["Live Upstox API", "Demo Mode (टेस्टिंग के लिए)"])
access_token = st.sidebar.text_input("Upstox Analytics Access Token डालें:", type="password")

if st.sidebar.button("🔄 डेटा रिफ्रेश करें"):
    st.cache_data.clear()
    st.rerun()

@st.cache_data(ttl=3600)
def get_upstox_fno_instruments():
    inst_url = "https://" + "https://upstox.com"
    try:
        res = requests.get(inst_url, timeout=20)
        data = json.loads(gzip.decompress(res.content))
        df = pd.DataFrame(data)
        fno_symbols = set(df[df['segment'] == 'NSE_FO']['underlying_symbol'].dropna().unique())
        eq_df = df[(df['segment'] == 'NSE_EQ') & (df['trading_symbol'].isin(fno_symbols))]
        return dict(zip(eq_df['trading_symbol'], eq_df['instrument_key']))
    except Exception:
        return {}

@st.cache_data(ttl=60)
def fetch_market_data(mode_selected, token):
    all_symbols = sorted(list(set(sym for syms in SECTORS_FNO.values() for sym in syms)))
    if mode_selected == "Demo Mode (टेस्टिंग के लिए)" or not token:
        np.random.seed(42)
        rows = []
        for sym in all_symbols:
            pct_chg = round(np.random.uniform(-3.5, 4.5), 2)
            rvol = round(np.random.uniform(0.6, 5.2), 2)
            net_rvol = round(pct_chg * rvol, 2)
            rows.append({"Stock": sym, "LTP": round(np.random.uniform(200, 4500), 1), "% Change": pct_chg, "RVOL": rvol, "Net RVOL": net_rvol})
        return pd.DataFrame(rows), True

    inst_map = get_upstox_fno_instruments()
    valid_symbols = [s for s in all_symbols if s in inst_map]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    end_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=38)).strftime("%Y-%m-%d")
    keys_list = [inst_map[s] for s in valid_symbols]
    live_data = {}
    base_api = "https://" + "https://upstox.com"
    for i in range(0, len(keys_list), 50):
        batch = ",".join(keys_list[i:i+50])
        q_url = f"{base_api}/market-quote/quotes?instrument_key={batch}"
        r = requests.get(q_url, headers=headers).json()
        if r.get("status") == "success":
            live_data.update(r.get("data", {}))

    rows = []
    for sym in valid_symbols:
        ikey = inst_map[sym]
        q_info = live_data.get(ikey) or live_data.get(ikey.replace("|", ":"))
        if not q_info:
            continue
        ltp = q_info.get("last_price", 0)
        prev_close = q_info.get("ohlc", {}).get("close", ltp)
        today_vol = q_info.get("volume", 0)
        pct_chg = round(((ltp - prev_close) / prev_close) * 100, 2) if prev_close else 0.0
        h_url = f"{base_api}/historical-candle/{ikey}/day/{end_date}/{start_date}"
        h_res = requests.get(h_url, headers=headers).json()
        candles = h_res.get("data", {}).get("candles", [])
        if len(candles) >= 5:
            last_20_vols = [c[5] for c in candles[:20]]
            avg_20d_vol = np.mean(last_20_vols)
            rvol = round(today_vol / avg_20d_vol, 2) if avg_20d_vol > 0 else 0.0
        else:
            rvol = 0.0
        net_rvol = round(pct_chg * rvol, 2)
        rows.append({"Stock": sym, "LTP": ltp, "% Change": pct_chg, "RVOL": rvol, "Net RVOL": net_rvol})
    return pd.DataFrame(rows), False

df_stocks, is_demo = fetch_market_data(mode, access_token)

st.title("📊 F&O Sector Momentum Scanner (20-Day RVOL Engine)")
if is_demo:
    st.warning("⚠️ अभी *Demo Mode* चल रहा है। असली लाइव बाज़ार डेटा देखने के लिए बाईं ओर अपना *Upstox Access Token* डालें।")

if df_stocks.empty:
    st.error("डेटा लोड नहीं हो पाया। कृपया अपना Upstox Token जांचें।")
    st.stop()

sector_records = []
for sec_name, sym_list in SECTORS_FNO.items():
    sec_df = df_stocks[df_stocks["Stock"].isin(sym_list)]
    if not sec_df.empty:
        avg_net_rvol = round(sec_df["Net RVOL"].mean(), 2)
        up_count = int((sec_df["% Change"] > 0).sum())
        down_count = int((sec_df["% Change"] < 0).sum())
        sector_records.append({"Sector": sec_name, "Avg Net RVOL": avg_net_rvol, "Up": up_count, "Down": down_count, "Total F&O": len(sec_df)})

df_sectors = pd.DataFrame(sector_records).sort_values(by="Avg Net RVOL", ascending=False).reset_index(drop=True)
colors = ["#00C853" if val >= 0 else "#FF1744" for val in df_sectors["Avg Net RVOL"]]

fig_sec = go.Figure(data=[go.Bar(x=df_sectors["Sector"], y=df_sectors["Avg Net RVOL"], marker_color=colors, text=df_sectors["Avg Net RVOL"], textposition="outside")])
fig_sec.update_layout(title="सभी 23 सेक्टर्स की रैंकिंग (Average Net RVOL के आधार पर)", xaxis_tickangle=-45, height=400)
st.plotly_chart(fig_sec, use_container_width=True)

st.markdown("---")
st.subheader("🔍 सेक्टर के अंदर के शुद्ध F&O स्टॉक्स देखें")
selected_sector = st.selectbox("जिस सेक्टर के स्टॉक्स देखने हैं उसे चुनें (सबसे मज़बूत सेक्टर सबसे ऊपर है):", options=df_sectors["Sector"].tolist(), index=0)

sec_info = df_sectors[df_sectors["Sector"] == selected_sector].iloc[0]
sec_symbols = SECTORS_FNO[selected_sector]
sub_df = df_stocks[df_stocks["Stock"].isin(sec_symbols)].sort_values(by="Net RVOL", ascending=False).reset_index(drop=True)

col1, col2, col3 = st.columns(3)
col1.metric("चुना गया सेक्टर", selected_sector)
col2.metric("सेक्टर Avg Net RVOL", f"{sec_info['Avg Net RVOL']:+.2f}")
col3.metric("F&O स्टॉक्स स्थिति", f"{sec_info['Up']} ↑  |  {sec_info['Down']} ↓  (कुल {sec_info['Total F&O']})")

sub_sorted_chart = sub_df.sort_values(by="Net RVOL", ascending=True)
bar_colors = ["#00C853" if v >= 0 else "#FF1744" for v in sub_sorted_chart["Net RVOL"]]

fig_sub = go.Figure(data=[go.Bar(y=sub_sorted_chart["Stock"], x=sub_sorted_chart["Net RVOL"], orientation="h", marker_color=bar_colors, text=[f"{nr:+.2f} ({pc:+.2f}% | {rv}x)" for nr, pc, rv in zip(sub_sorted_chart["Net RVOL"], sub_sorted_chart["% Change"], sub_sorted_chart["RVOL"])], textposition="outside")])
fig_sub.update_layout(title=f"{selected_sector} — शुद्ध F&O स्टॉक्स (Net RVOL के घटते क्रम में)", xaxis_title="Net RVOL (% Change × RVOL)", height=max(320, len(sub_df) * 28))
st.plotly_chart(fig_sub, use_container_width=True)

st.markdown(f"### 📋 {selected_sector} के स्टॉक्स (नाम पर माउस ले जाएं — बगल में 5-Min चार्ट खुलेगा)")

rows_html = ""
for idx, row in sub_df.iterrows():
    sym = row["Stock"]
    ltp = row["LTP"]
    pct = row["% Change"]
    rvol = row["RVOL"]
    net_rvol = row["Net RVOL"]
    c_clr = "#00C853" if net_rvol >= 0 else "#FF1744"
    rows_html += f'<tr onmouseover="showChart(\'{sym}\')" style="cursor:pointer; border-bottom:1px solid #333;"><td style="padding:8px; font-weight:bold; color:#4FC3F7;">{idx+1}. {sym} 📈</td><td style="padding:8px;">₹{ltp:.1f}</td><td style="padding:8px; color:{c_clr}; font-weight:bold;">{pct:+.2f}%</td><td style="padding:8px;">{rvol:.2f}x</td><td style="padding:8px; color:{c_clr}; font-weight:bold;">{net_rvol:+.2f}</td></tr>'

tv_src = "https://s3." + "tradingview" + ".com/tv.js"

html_code = f"""
<div style="display:flex; gap:12px; font-family:sans-serif; color:white; background:#0E1117; padding:10px; border-radius:8px;">
  <div style="width:45%; max-height:500px; overflow-y:auto; border:1px solid #333; border-radius:6px;">
    <table style="width:100%; border-collapse:collapse; text-align:left; font-size:13px;">
      <thead style="background:#1E222D; position:sticky; top:0;">
        <tr><th style="padding:8px;">Stock</th><th style="padding:8px;">LTP</th><th style="padding:8px;">% Chg</th><th style="padding:8px;">RVOL</th><th style="padding:8px;">Net RVOL</th></tr>
      </thead>
      <tbody>{rows_html}</tbody>
    </table>
  </div>
  <div style="width:55%; height:500px; border:1px solid #333; border-radius:6px; overflow:hidden; background:#131722;">
    <div id="chart-header" style="padding:8px; background:#1E222D; font-weight:bold; font-size:13px; color:#00C853;">📊 किसी भी स्टॉक पर माउस ले जाएं (5-Min Live Chart)</div>
    <div id="tv-chart-box" style="width:100%; height:460px;"></div>
  </div>
</div>
<script type="text/javascript" src="{tv_src}"></script>
<script>
let currentSym = "";
function showChart(symbol) {{
  if (currentSym === symbol) return;
  currentSym = symbol;
  document.getElementById("chart-header").innerText = "📊 NSE:" + symbol + " — 5 Minute Live Chart";
  document.getElementById("tv-chart-box").innerHTML = "";
  new TradingView.widget({{
    "autosize": true, "symbol": "NSE:" + symbol, "interval": "5",
    "timezone": "Asia/Kolkata", "theme": "dark", "style": "1",
    "locale": "in", "toolbar_bg": "#131722", "enable_publishing": false,
    "hide_side_toolbar": false, "allow_symbol_change": true, "container_id": "tv-chart-box"
  }});
}}
</script>
"""
components.html(html_code, height=530)
