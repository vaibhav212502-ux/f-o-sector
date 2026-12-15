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

st.markdown("""
<style>
[data-testid="stAppViewContainer"] * { opacity: 1 !important; transition: none !important; }
[data-testid="stStatusWidget"] { visibility: hidden !important; }
</style>
""", unsafe_allow_html=True)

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

import io

NSE_INDEX_EXACT = {
    "AUTO": ["ind_niftyautolist.csv"],
    "PVT BANK": ["ind_nifty_privatebanklist.csv"],
    "FINNIFTY": ["ind_niftyfinancelist.csv"],
    "REALTY": ["ind_niftyrealtylist.csv"],
    "BANKNIFTY": ["ind_niftybanklist.csv"],
    "CONSUMPTION": ["ind_niftyconsumptionlist.csv"],
    "NIFTY": ["ind_nifty50list.csv"],
    "INFRA": ["ind_niftyinfralist.csv"],
    "PSU BANK": ["ind_niftypsubanklist.csv"],
    "OIL & GAS": ["ind_niftyoilgaslist.csv"],
    "MIDCAP": ["ind_niftymidcapselectlist.csv"],
    "SERVICES": ["ind_niftyservicelist.csv"],
    "CAPITAL MRKT": ["ind_niftycapitalmarketslist.csv"],
    "FMCG": ["ind_niftyfmcglist.csv"],
    "COMMODITIES": ["ind_niftycommoditieslist.csv"],
    "HEALTHCARE": ["ind_niftyhealthcarelist.csv"],
    "DEFENCE": ["ind_niftyindiadefencelist.csv"],
    "CONSR DURBL": ["ind_niftyconsumerdurableslist.csv"],
    "ENERGY": ["ind_niftyenergylist.csv"],
    "PHARMA": ["ind_niftypharmalist.csv"],
    "CHEMICALS": ["ind_niftychemicalslist.csv"],
    "METAL": ["ind_niftymetallist.csv"],
    "IT": ["ind_niftyitlist.csv"]
}

FALLBACK_SECTORS = {
    "AUTO": ["M&M", "MARUTI", "BAJAJ-AUTO", "TATAMOTORS", "EICHERMOT", "TVSMOTOR", "HEROMOTOCO", "ASHOKLEY", "BHARATFORG", "MOTHERSON", "BALKRISIND", "MRF", "BOSCHLTD", "EXIDEIND", "TIINDIA"],
    "PVT BANK": ["HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "FEDERALBNK", "IDFCFIRSTB", "BANDHANBNK", "RBLBANK", "CUB"],
    "FINNIFTY": ["HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "BAJFINANCE", "BAJAJFINSV", "JIOFIN", "SHRIRAMFIN", "CHOLAFIN", "SBILIFE", "HDFCLIFE", "ICICIPRULI", "ICICIGI", "SBICARD", "MUTHOOTFIN", "PFC", "RECLTD", "LICHSGFIN", "HDFCAMC"],
    "REALTY": ["DLF", "LODHA", "GODREJPROP", "OBEROIRLTY", "PHOENIXLTD", "PRESTIGE", "BRIGADE", "SOBHA"],
    "BANKNIFTY": ["HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "CANBK"],
    "CONSUMPTION": ["BHARTIARTL", "ITC", "HINDUNILVR", "M&M", "MARUTI", "TITAN", "ASIANPAINT", "BAJAJ-AUTO", "NESTLEIND", "TRENT", "ETERNAL", "VBL", "BRITANNIA", "TATACONSUM", "APOLLOHOSP", "INDHOTEL", "DLF", "INDIGO", "EICHERMOT", "TVSMOTOR", "HAVELLS", "GODREJCP", "DABUR", "MARICO", "COLPAL", "PAGEIND", "JUBLFOOD", "NAUKRI", "DMART"],
    "NIFTY": ["RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "BHARTIARTL", "INFY", "SBIN", "LICI", "ITC", "HINDUNILVR", "LT", "BAJFINANCE", "HCLTECH", "MARUTI", "SUNPHARMA", "ADANIENT", "KOTAKBANK", "TITAN", "ONGC", "TATAMOTORS", "NTPC", "AXISBANK", "ADANIPORTS", "ULTRACEMCO", "ASIANPAINT", "COALINDIA", "BAJAJFINSV", "BAJAJ-AUTO", "POWERGRID", "NESTLEIND", "WIPRO", "M&M", "IOC", "JIOFIN", "HAL", "DLF", "BEL", "VBL", "TRENT", "ETERNAL", "JSWSTEEL", "TATASTEEL", "SIEMENS", "GRASIM", "TECHM", "HINDALCO", "SBILIFE", "HDFCLIFE", "DRREDDY", "CIPLA"],
    "INFRA": ["RELIANCE", "BHARTIARTL", "LT", "NTPC", "ULTRACEMCO", "ADANIPORTS", "ONGC", "POWERGRID", "INDIGO", "GRASIM", "DLF", "BPCL", "IOC", "GAIL", "TATAPOWER", "SIEMENS", "ABB", "CUMMINSIND", "AMBUJACEM", "SHREECEM", "APOLLOHOSP", "MAXHEALTH", "INDUSTOWER", "CONCOR", "IRCTC"],
    "PSU BANK": ["SBIN", "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "INDIANB", "BANKINDIA"],
    "OIL & GAS": ["RELIANCE", "ONGC", "IOC", "BPCL", "GAIL", "HINDPETRO", "PETRONET", "IGL", "MGL", "ATGL", "OIL", "GSPL"],
    "MIDCAP": ["PERSISTENT", "COFORGE", "MPHASIS", "DIXON", "POLYCAB", "ASTRAL", "SUPREMEIND", "VOLTAS", "CUMMINSIND", "BHEL", "ASHOKLEY", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "LUPIN", "AUROPHARMA", "MAXHEALTH", "OBEROIRLTY", "PRESTIGE", "PETRONET", "PIIND", "SRF", "UPL", "CONCOR", "INDHOTEL"],
    "SERVICES": ["HDFCBANK", "ICICIBANK", "BHARTIARTL", "TCS", "INFY", "SBIN", "KOTAKBANK", "AXISBANK", "BAJFINANCE", "HCLTECH", "ADANIPORTS", "INDIGO", "ETERNAL", "NAUKRI", "IRCTC", "INDHOTEL", "MAXHEALTH", "APOLLOHOSP", "DMART", "DELHIVERY"],
    "CAPITAL MRKT": ["BSE", "MCX", "CDSL", "ANGELONE", "CAMS", "HDFCAMC", "IEX", "NUVAMA", "360ONE", "KFINTECH"],
    "FMCG": ["ITC", "HINDUNILVR", "NESTLEIND", "VBL", "BRITANNIA", "TATACONSUM", "GODREJCP", "DABUR", "MARICO", "COLPAL", "UBL", "UNITDSPR", "RADICO"],
    "COMMODITIES": ["RELIANCE", "ULTRACEMCO", "JSWSTEEL", "TATASTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "COALINDIA", "GRASIM", "AMBUJACEM", "ACC", "SHREECEM", "SRF", "PIIND", "UPL", "ONGC", "NMDC", "NATIONALUM", "SAIL", "HINDZINC", "DALBHARAT", "RAMCOCEM", "JKCEMENT", "TATACHEM", "DEEPAKNTR", "NAVINFLUOR", "COROMANDEL", "CHAMBLFERT"],
    "HEALTHCARE": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "APOLLOHOSP", "MAXHEALTH", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ZYDUSLIFE", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "SYNGENE", "FORTIS"],
    "DEFENCE": ["HAL", "BEL", "MAZDOCK", "BDL", "SOLARINDS", "BHARATFORG", "ASTRAMICRO", "COCHINSHIP", "GRSE"],
    "CONSR DURBL": ["TITAN", "DIXON", "HAVELLS", "VOLTAS", "BLUESTARCO", "CROMPTON", "KALYANKJIL", "BATAINDIA", "AMBER", "KAYNES", "PGEL"],
    "ENERGY": ["RELIANCE", "NTPC", "ONGC", "POWERGRID", "COALINDIA", "BPCL", "IOC", "GAIL", "TATAPOWER", "ADANIGREEN", "ADANIENSOL", "JSWENERGY", "NHPC", "SJVN", "TORNTPOWER", "PETRONET", "HINDPETRO", "OIL"],
    "PHARMA": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ZYDUSLIFE", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "IPCALAB", "GRANULES"],
    "CHEMICALS": ["SRF", "DEEPAKNTR", "PIIND", "UPL", "NAVINFLUOR", "ATUL", "AARTIIND", "TATACHEM", "COROMANDEL", "CHAMBLFERT", "GNFC", "FLUOROCHEM", "CLEAN"],
    "METAL": ["JSWSTEEL", "TATASTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "ADANIENT", "NMDC", "NATIONALUM", "SAIL", "HINDZINC", "APLAPOLLO", "WELCORP"],
    "IT": ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS", "KPITTECH", "TATAELXSI", "CYIENT"]
}

@st.cache_data(ttl=86400)
def load_live_nse_sectors():
    csv_base = "https://www." + "niftyindices" + ".com/IndexConstituent/"
    hdrs = {"User-Agent": "Mozilla/5.0"}
    result = dict()
    for sec, csv_list in NSE_INDEX_EXACT.items():
        syms = list()
        for csv_name in csv_list:
            try:
                r = requests.get(csv_base + csv_name, headers=hdrs, timeout=10)
                if r.status_code == 200 and "Symbol" in r.text:
                    df_idx = pd.read_csv(io.StringIO(r.text))
                    syms = [str(x).strip() for x in df_idx["Symbol"].dropna().tolist() if str(x).strip() != ""]
                    if syms:
                        break
            except Exception:
                pass
        result[sec] = syms if syms else FALLBACK_SECTORS.get(sec, list())
    return result

SECTORS_FNO = load_live_nse_sectors()

st.sidebar.header("⚙️ डेटा और API सेटिंग्स")
mode = st.sidebar.radio("डेटा मोड चुनें:", ["Live Upstox API", "Demo Mode (टेस्टिंग के लिए)"])
access_token = st.sidebar.text_input("Upstox Analytics Access Token डालें:", type="password")

if st.sidebar.button("🔄 डेटा रिफ्रेश करें"):
    st.cache_data.clear()
    st.rerun()

@st.cache_data(ttl=3600)
def get_upstox_fno_instruments():
    inst_url = "https://assets." + "upstox" + ".com/market-quote/instruments/exchange/NSE.json.gz"
    try:
        res = requests.get(inst_url, timeout=25)
        data = json.loads(gzip.decompress(res.content))
        df = pd.DataFrame(data)
        fo_df = df[df['segment'] == 'NSE_FO']
        col_name = 'asset_symbol' if 'asset_symbol' in fo_df.columns else 'underlying_symbol'
        fno_symbols = set(fo_df[col_name].dropna().unique())
        eq_df = df[(df['segment'] == 'NSE_EQ') & (df['trading_symbol'].isin(fno_symbols))]
        return dict(zip(eq_df['trading_symbol'], eq_df['instrument_key']))
    except Exception:
        return {}

@st.cache_data(ttl=15)
def fetch_market_data(mode_selected, token):
    all_symbols = sorted(list(set(sym for syms in SECTORS_FNO.values() for sym in syms)))
    if mode_selected == "Demo Mode (टेस्टिंग के लिए)" or not token:
        np.random.seed(42)
        rows = list()
        for sym in all_symbols:
            pct_chg = round(np.random.uniform(-3.5, 4.5), 2)
            rvol = round(np.random.uniform(0.6, 5.2), 2)
            net_rvol = round(pct_chg * rvol, 2)
            rows.append({"Stock": sym, "LTP": round(np.random.uniform(200, 4500), 1), "% Change": pct_chg, "RVOL": rvol, "Net RVOL": net_rvol})
        return pd.DataFrame(rows), True

    inst_map = get_upstox_fno_instruments()
    valid_symbols = [s for s in all_symbols if s in inst_map]
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/json"}
    end_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=38)).strftime("%Y-%m-%d")
    keys_list = [inst_map[s] for s in valid_symbols]
    live_data = dict()
    base_api = "https://api." + "upstox" + ".com/v2"
    for i in range(0, len(keys_list), 50):
        batch = ",".join(keys_list[i:i+50])
        q_url = f"{base_api}/market-quote/quotes?instrument_key={batch}"
        r = requests.get(q_url, headers=headers).json()
        if r.get("status") == "success":
            live_data.update(r.get("data", dict()))
        else:
            break

    rows = list()
    for sym in valid_symbols:
        ikey = inst_map[sym]
        q_info = live_data.get(f"NSE_EQ:{sym}") or live_data.get(ikey) or live_data.get(ikey.replace("|", ":"))
        if not q_info:
            continue
        ltp = q_info.get("last_price", 0)
        prev_close = ltp - q_info.get("net_change", 0)
        today_vol = q_info.get("volume", 0)
        pct_chg = round(((ltp - prev_close) / prev_close) * 100, 2) if prev_close else 0.0
        h_url = f"{base_api}/historical-candle/{ikey}/day/{end_date}/{start_date}"
        h_res = requests.get(h_url, headers=headers).json()
        candles = h_res.get("data", dict()).get("candles", list())
        if len(candles) >= 5:
            last_20_vols = [c[5] for c in candles[:20]]
            avg_20d_vol = np.mean(last_20_vols)
            rvol = round(today_vol / avg_20d_vol, 2) if avg_20d_vol > 0 else 0.0
        else:
            rvol = 0.0
        net_rvol = round(pct_chg * rvol, 2)
        rows.append({"Stock": sym, "LTP": ltp, "% Change": pct_chg, "RVOL": rvol, "Net RVOL": net_rvol})
    return pd.DataFrame(rows), False
@st.cache_data(ttl=15)
def get_5min_candles_map(symbols_tuple, mode_sel, token):
    candles_dict = dict()
    if mode_sel == "Demo Mode (टेस्टिंग के लिए)" or not token:
        np.random.seed(101)
        base_ts = int((datetime.now() - timedelta(days=5)).replace(hour=9, minute=15, second=0, microsecond=0).timestamp())
        for idx_s, sym in enumerate(symbols_tuple):
            price = 300.0 + idx_s * 50
            c_list = list()
            for m in range(375):
                o = round(price + np.random.uniform(-2, 2), 2)
                c = round(o + np.random.uniform(-3, 3.5), 2)
                h = round(max(o, c) + np.random.uniform(0.5, 2), 2)
                l = round(min(o, c) - np.random.uniform(0.5, 2), 2)
                v = int(np.random.uniform(50000, 400000))
                c_list.append({"time": base_ts + m * 300, "open": o, "high": h, "low": l, "close": c, "volume": v})
                price = c
            prev_day_c = c_list[-150:-75]
            high_candle = max(prev_day_c, key=lambda x: x["high"])
            low_candle = min(prev_day_c, key=lambda x: x["low"])
            candles_dict[sym] = {"candles": c_list, "pdh": high_candle["high"], "pdh_time": high_candle["time"], "pdl": low_candle["low"], "pdl_time": low_candle["time"]}
        return candles_dict

    inst_map = get_upstox_fno_instruments()
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/json"}
    base_api = "https://api." + "upstox" + ".com/v2"
    to_dt = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    from_dt = (datetime.now() - timedelta(days=8)).strftime("%Y-%m-%d")

    for sym in symbols_tuple:
        ikey = inst_map.get(sym)
        if not ikey:
            continue
        all_raw = list()
        try:
            r_hist = requests.get(f"{base_api}/historical-candle/{ikey}/1minute/{to_dt}/{from_dt}", headers=headers, timeout=10).json()
            all_raw.extend(r_hist.get("data", dict()).get("candles", list()))
        except Exception:
            pass
        try:
            r_intra = requests.get(f"{base_api}/historical-candle/intraday/{ikey}/1minute", headers=headers, timeout=10).json()
            all_raw.extend(r_intra.get("data", dict()).get("candles", list()))
        except Exception:
            pass

        if all_raw:
            df_c = pd.DataFrame(all_raw, columns=["dt", "open", "high", "low", "close", "volume", "oi"])
            df_c["dt"] = pd.to_datetime(df_c["dt"])
            df_c = df_c.drop_duplicates(subset=["dt"]).sort_values("dt").set_index("dt")
            df_5m = df_c.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
            c_list = list()
            for ts, row_c in df_5m.iterrows():
                c_list.append({"time": int(ts.timestamp()), "open": round(float(row_c["open"]), 2), "high": round(float(row_c["high"]), 2), "low": round(float(row_c["low"]), 2), "close": round(float(row_c["close"]), 2), "volume": int(row_c["volume"])})
            df_5m["date_only"] = df_5m.index.date
            unique_dates = sorted(df_5m["date_only"].unique())
            today_date = datetime.now().date()
            past_dates = [d for d in unique_dates if d < today_date]
            if past_dates:
                last_trading_day = past_dates[-1]
                prev_df = df_5m[df_5m["date_only"] == last_trading_day]
                pdh = round(float(prev_df["high"].max()), 2)
                pdh_time = int(prev_df["high"].idxmax().timestamp())
                pdl = round(float(prev_df["low"].min()), 2)
                pdl_time = int(prev_df["low"].idxmin().timestamp())
            else:
                pdh, pdh_time, pdl, pdl_time = None, None, None, None
            candles_dict[sym] = {"candles": c_list, "pdh": pdh, "pdh_time": pdh_time, "pdl": pdl, "pdl_time": pdl_time}
    return candles_dict

@st.fragment(run_every=15)
def render_live_terminal():
    df_stocks, is_demo = fetch_market_data(mode, access_token)

    st.title("📊 F&O Sector Momentum Scanner (20-Day RVOL Engine)")
    if is_demo:
        st.warning("⚠️ अभी *Demo Mode* चल रहा है। असली लाइव बाज़ार डेटा देखने के लिए बाईं ओर अपना *Upstox Access Token* डालें।")

    if df_stocks.empty:
        st.error("डेटा लोड नहीं हो पाया। कृपया अपना Upstox Token जांचें।")
        return

    sector_records = list()
    for sec_name, sym_list in SECTORS_FNO.items():
        sec_df = df_stocks[df_stocks["Stock"].isin(sym_list)]
        if not sec_df.empty:
            avg_net_rvol = round(sec_df["Net RVOL"].mean(), 2)
            up_count = int((sec_df["% Change"] > 0).sum())
            down_count = int((sec_df["% Change"] < 0).sum())
            sector_records.append({"Sector": sec_name, "Avg Net RVOL": avg_net_rvol, "Up": up_count, "Down": down_count, "Total F&O": len(sec_df)})

    df_sectors = pd.DataFrame(sector_records).sort_values(by="Avg Net RVOL", ascending=False).reset_index(drop=True)
    colors = ["#00C853" if val >= 0 else "#FF1744" for val in df_sectors["Avg Net RVOL"]]

    ist_now = datetime.utcnow() + timedelta(hours=5, minutes=30)
    status_dot = "🟢" if (not is_demo and 9 <= ist_now.hour <= 15) else "🔴"
    st.markdown(f"### 🕒 {ist_now.strftime('%d %b, %I:%M:%S %p')} {status_dot}")

    fig_sec = go.Figure(data=[go.Bar(x=df_sectors["Sector"], y=df_sectors["Avg Net RVOL"], marker_color=colors, text=df_sectors["Avg Net RVOL"], textposition="outside")])
    fig_sec.update_layout(title="सभी 23 सेक्टर्स की रैंकिंग (Average Net RVOL के आधार पर)", xaxis_tickangle=-45, height=400)
    st.plotly_chart(fig_sec, use_container_width=True)

    st.markdown("---")
    st.subheader("🔍 सेक्टर के अंदर के शुद्ध F&O स्टॉक्स देखें")

    selected_sector = st.selectbox("जिस सेक्टर के स्टॉक्स देखने हैं उसे चुनें (सबसे मज़बूत सेक्टर सबसे ऊपर है):", options=df_sectors["Sector"].tolist(), index=0, key="sec_selector")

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

    candles_json_str = json.dumps(get_5min_candles_map(tuple(sub_df["Stock"].tolist()), mode, access_token))

    rows_html = ""
    for idx, row in sub_df.iterrows():
        sym = row["Stock"]
        ltp = row["LTP"]
        pct = row["% Change"]
        rvol = row["RVOL"]
        net_rvol = row["Net RVOL"]
        c_clr = "#00C853" if net_rvol >= 0 else "#FF1744"
        rows_html += f'<tr onmouseover="showLiveChart(\'{sym}\')" style="cursor:pointer; border-bottom:1px solid #2B2B43;"><td style="padding:9px; font-weight:bold; color:#4FC3F7;">{idx+1}. {sym} 📈</td><td style="padding:9px;">₹{ltp:.1f}</td><td style="padding:9px; color:{c_clr}; font-weight:bold;">{pct:+.2f}%</td><td style="padding:9px;">{rvol:.2f}x</td><td style="padding:9px; color:{c_clr}; font-weight:bold;">{net_rvol:+.2f}</td></tr>'

    lw_src = "https://unpkg." + "com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"

    html_code = f"""
    <div style="display:flex; gap:12px; font-family:sans-serif; color:white; background:#0E1117; padding:10px; border-radius:8px;">
      <div style="width:42%; max-height:500px; overflow-y:auto; border:1px solid #2B2B43; border-radius:6px;">
        <table style="width:100%; border-collapse:collapse; text-align:left; font-size:13px;">
          <thead style="background:#1E222D; position:sticky; top:0;">
            <tr><th style="padding:9px;">Stock</th><th style="padding:9px;">LTP</th><th style="padding:9px;">% Chg</th><th style="padding:9px;">RVOL</th><th style="padding:9px;">Net RVOL</th></tr>
          </thead>
          <tbody>{rows_html}</tbody>
        </table>
      </div>
      <div style="width:58%; height:500px; border:1px solid #2B2B43; border-radius:6px; overflow:hidden; background:#131722;">
        <div id="chart-header" style="padding:8px 12px; background:#1E222D; font-weight:bold; font-size:13px; color:#00C853;">
          📊 स्टॉक पर माउस ले जाएं (पिछले 5 दिन + आज का लाइव 5-Min चार्ट)
        </div>
        <div id="lw-chart-box" style="width:100%; height:460px;"></div>
      </div>
    </div>
    <script src="{lw_src}"></script>
   <script>
    const allCandles = {candles_json_str};
    let chartObj = null;
    let candleSeries = null;
    let volSeries = null;
    let pdhRaySeries = null;
    let pdlRaySeries = null;
    let activeSym = "";

    function initChart() {{
      const box = document.getElementById("lw-chart-box");
      chartObj = LightweightCharts.createChart(box, {{
        width: box.clientWidth,
        height: 460,
        layout: {{ background: {{ color: '#131722' }}, textColor: '#D9D9D9' }},
        grid: {{ vertLines: {{ color: '#1E222D' }}, horzLines: {{ color: '#1E222D' }} }},
        timeScale: {{ timeVisible: true, secondsVisible: false }}
      }});
      candleSeries = chartObj.addCandlestickSeries({{
        upColor: '#00C853', downColor: '#FF1744', borderVisible: false,
        wickUpColor: '#00C853', wickDownColor: '#FF1744'
      }});
      volSeries = chartObj.addHistogramSeries({{
        color: '#26a69a', priceFormat: {{ type: 'volume' }}, priceScaleId: ''
      }});
      volSeries.priceScale().applyOptions({{ scaleMargins: {{ top: 0.8, bottom: 0 }} }});

      pdhRaySeries = chartObj.addLineSeries({{
        color: '#00C853', lineWidth: 2, lastValueVisible: true, priceLineVisible: false, title: 'Prev High'
      }});
      pdlRaySeries = chartObj.addLineSeries({{
        color: '#FF1744', lineWidth: 2, lastValueVisible: true, priceLineVisible: false, title: 'Prev Low'
      }});
    }}

    function showLiveChart(symbol) {{
      if (activeSym === symbol) return;
      activeSym = symbol;
      if (!chartObj) initChart();

      document.getElementById("chart-header").innerText = "📊 NSE:" + symbol + " — पिछले 5 दिन + आज का लाइव 5-Min चार्ट";
      const emptyObj = new Object();
      emptyObj.candles = new Array();
      emptyObj.pdh = null;
      emptyObj.pdl = null;
      const item = allCandles[symbol] || emptyObj;
      const data = item.candles || new Array();
      candleSeries.setData(data);
      volSeries.setData(data.map(d => ({{
        time: d.time,
        value: d.volume,
        color: d.close >= d.open ? 'rgba(0, 200, 83, 0.45)' : 'rgba(255, 23, 68, 0.45)'
      }})));

      if (data.length > 0 && item.pdh !== null && item.pdh_time !== null) {{
        const rayHighData = data.filter(d => d.time >= item.pdh_time).map(d => ({{ time: d.time, value: item.pdh }}));
        pdhRaySeries.setData(rayHighData);
      }} else {{
        pdhRaySeries.setData(new Array());
      }}

      if (data.length > 0 && item.pdl !== null && item.pdl_time !== null) {{
        const rayLowData = data.filter(d => d.time >= item.pdl_time).map(d => ({{ time: d.time, value: item.pdl }}));
        pdlRaySeries.setData(rayLowData);
      }} else {{
        pdlRaySeries.setData(new Array());
      }}

      chartObj.timeScale().fitContent();
    }}
    </script>
    """
    components.html(html_code, height=530)

render_live_terminal()
