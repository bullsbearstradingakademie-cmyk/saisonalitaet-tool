import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import time

# ============================================
# AKTIEN-LISTEN
# ============================================

STOCK_LISTS = {
    "🇩🇪 DAX 40": [
        "ADS.DE", "AIR.DE", "ALV.DE", "BAS.DE", "BAYN.DE",
        "BMW.DE", "BNR.DE", "CON.DE", "1COV.DE", "DHER.DE",
        "DBK.DE", "DB1.DE", "DPW.DE", "DTE.DE", "EOAN.DE",
        "FRE.DE", "FME.DE", "HEI.DE", "HEN3.DE", "IFX.DE",
        "MBG.DE", "MRK.DE", "MTX.DE", "MUV2.DE", "PAH3.DE",
        "PUMA.DE", "RWE.DE", "SAP.DE", "SHL.DE", "SIE.DE",
        "ENR.DE", "SY1.DE", "VOW3.DE", "VNA.DE", "ZAL.DE"
    ],
    "🇺🇸 S&P 500 Top 30": [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL",
        "META", "BRK-B", "LLY", "AVGO", "JPM",
        "TSLA", "UNH", "XOM", "V", "PG",
        "MA", "COST", "HD", "JNJ", "ABBV",
        "MRK", "NFLX", "BAC", "CRM", "CVX",
        "AMD", "PEP", "TMO", "ORCL", "ACN"
    ],
    "🇺🇸 NASDAQ Top 20": [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL",
        "META", "TSLA", "AVGO", "ASML", "COST",
        "NFLX", "AMD", "ADBE", "QCOM", "INTC",
        "INTU", "AMAT", "MU", "LRCX", "MRVL"
    ],
    "🌍 Internationale Top Aktien": [
        "NESN.SW", "NOVN.SW", "ROG.SW",
        "ASML", "SAP.DE", "LVMH.PA",
        "TM", "SONY", "BABA", "TSM",
        "SHOP", "RY", "TD"
    ],
    "⚡ Wachstums-Aktien": [
        "NVDA", "TSLA", "META", "AMZN", "NFLX",
        "CRM", "SNOW", "PLTR", "DDOG", "NET",
        "CRWD", "ZS", "MDB", "BILL", "AFRM"
    ],
    "💰 Dividenden-Aktien": [
        "JNJ", "PG", "KO", "PEP", "MCD",
        "T", "VZ", "XOM", "CVX", "IBM",
        "MMM", "CAT", "GE", "WMT", "TGT"
    ]
}

# ============================================
# ANALYSE-FUNKTIONEN
# ============================================

def get_stock_data(symbol):
    """Lade vollständige Aktiendaten"""
    try:
        ticker = yf.Ticker(symbol)
        
        # Historische Daten
        hist_1y = ticker.history(period="1y")
        hist_3m = ticker.history(period="3mo")
        
        if hist_1y.empty:
            return None
        
        # Fundamentaldaten
        info = {}
        try:
            info = ticker.info
        except:
            pass
        
        return {
            'hist_1y': hist_1y,
            'hist_3m': hist_3m,
            'info': info
        }
    
    except Exception as e:
        return None

def calculate_technical_score(hist):
    """Berechne technischen Score (0-100)"""
    try:
        close = hist['Close']
        
        # SMAs
        sma20 = close.rolling(20).mean().iloc[-1]
        sma50 = close.rolling(50).mean().iloc[-1]
        sma200 = close.rolling(200).mean().iloc[-1]
        current = close.iloc[-1]
        
        score = 50  # Neutral-Start
        
        # Trend-Analyse
        if current > sma20:
            score += 10
        if current > sma50:
            score += 10
        if current > sma200:
            score += 15
        if sma20 > sma50:
            score += 5
        if sma50 > sma200:
            score += 5
        
        # RSI
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = (100 - (100 / (1 + rs))).iloc[-1]
        
        if 40 <= rsi <= 60:
            score += 5  # Neutral gut
        elif rsi < 30:
            score += 10  # Überverkauft = Kaufchance
        elif rsi > 70:
            score -= 10  # Überkauft
        
        # MACD
        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9).mean()
        
        if macd.iloc[-1] > signal.iloc[-1]:
            score += 10
        else:
            score -= 5
        
        # Performance
        perf_1m = ((close.iloc[-1] / close.iloc[-22]) - 1) * 100 if len(close) > 22 else 0
        perf_3m = ((close.iloc[-1] / close.iloc[-66]) - 1) * 100 if len(close) > 66 else 0
        
        if perf_1m > 5:
            score += 5
        elif perf_1m < -5:
            score -= 5
        
        if perf_3m > 10:
            score += 5
        elif perf_3m < -10:
            score -= 5
        
        return max(0, min(100, score)), rsi, perf_1m, perf_3m
    
    except:
        return 50, 50, 0, 0

def calculate_fundamental_score(info):
    """Berechne fundamentalen Score (0-100)"""
    try:
        score = 50
        
        # KGV (P/E Ratio)
        pe = info.get('trailingPE', None)
        if pe:
            if 5 <= pe <= 20:
                score += 15  # Günstig bewertet
            elif 20 < pe <= 35:
                score += 5   # Fair bewertet
            elif pe > 35:
                score -= 10  # Teuer
            elif pe < 0:
                score -= 15  # Verlust
        
        # KUV (P/S Ratio)
        ps = info.get('priceToSalesTrailing12Months', None)
        if ps:
            if ps < 2:
                score += 10
            elif ps < 5:
                score += 5
            elif ps > 10:
                score -= 5
        
        # Gewinnwachstum
        earnings_growth = info.get('earningsGrowth', None)
        if earnings_growth:
            if earnings_growth > 0.20:
                score += 15
            elif earnings_growth > 0.10:
                score += 8
            elif earnings_growth > 0:
                score += 3
            else:
                score -= 10
        
        # Umsatzwachstum
        revenue_growth = info.get('revenueGrowth', None)
        if revenue_growth:
            if revenue_growth > 0.20:
                score += 10
            elif revenue_growth > 0.10:
                score += 5
            elif revenue_growth < 0:
                score -= 5
        
        # Profit Margin
        profit_margin = info.get('profitMargins', None)
        if profit_margin:
            if profit_margin > 0.20:
                score += 10
            elif profit_margin > 0.10:
                score += 5
            elif profit_margin < 0:
                score -= 10
        
        # Debt-to-Equity
        dte = info.get('debtToEquity', None)
        if dte:
            if dte < 50:
                score += 5
            elif dte > 200:
                score -= 10
        
        return max(0, min(100, score))
    
    except:
        return 50

def get_analyst_rating(info):
    """Hole Analysten-Bewertung"""
    try:
        recommendation = info.get('recommendationMean', None)
        
        if recommendation is None:
            return "Keine Daten", "⚪"
        
        if recommendation <= 1.5:
            return "Strong Buy", "🟢"
        elif recommendation <= 2.5:
            return "Buy", "🟩"
        elif recommendation <= 3.5:
            return "Hold", "🟡"
        elif recommendation <= 4.5:
            return "Sell", "🟧"
        else:
            return "Strong Sell", "🔴"
    
    except:
        return "Keine Daten", "⚪"

def get_price_target(info, current_price):
    """Berechne Kursziel-Upside"""
    try:
        target = info.get('targetMeanPrice', None)
        
        if target and current_price:
            upside = ((target - current_price) / current_price) * 100
            return target, upside
        
        return None, None
    
    except:
        return None, None

def get_longterm_outlook(tech_score, fund_score, info):
    """Erstelle Langfrist-Einschätzung"""
    
    combined_score = (tech_score * 0.4) + (fund_score * 0.6)
    
    sector = info.get('sector', 'Unbekannt')
    industry = info.get('industry', 'Unbekannt')
    
    # Sektor-Bewertung
    growth_sectors = ['Technology', 'Healthcare', 'Consumer Cyclical', 'Communication Services']
    stable_sectors = ['Consumer Defensive', 'Utilities', 'Financial Services']
    
    sector_bonus = 0
    if sector in growth_sectors:
        sector_bonus = 10
    elif sector in stable_sectors:
        sector_bonus = 5
    
    final_score = min(100, combined_score + sector_bonus)
    
    # Einschätzung
    if final_score >= 80:
        outlook = "⭐⭐⭐⭐⭐ Sehr Bullisch"
        description = "Starkes Wachstumspotenzial. Fundamentale und technische Faktoren zeigen klare Stärke."
        expected_return = "15-30% p.a."
        risk = "🟢 Niedrig-Mittel"
    elif final_score >= 65:
        outlook = "⭐⭐⭐⭐ Bullisch"
        description = "Gutes Aufwärtspotenzial. Solide Fundamentaldaten mit positivem Trend."
        expected_return = "8-15% p.a."
        risk = "🟡 Mittel"
    elif final_score >= 50:
        outlook = "⭐⭐⭐ Neutral"
        description = "Durchschnittliche Erwartungen. Weder klare Stärke noch Schwäche erkennbar."
        expected_return = "3-8% p.a."
        risk = "🟡 Mittel"
    elif final_score >= 35:
        outlook = "⭐⭐ Bearisch"
        description = "Schwache Fundamentaldaten oder negativer Trend. Vorsicht geboten."
        expected_return = "-5% bis 3% p.a."
        risk = "🟠 Hoch"
    else:
        outlook = "⭐ Sehr Bearisch"
        description = "Erhebliche Risiken erkennbar. Starke Underperformance möglich."
        expected_return = "< -5% p.a."
        risk = "🔴 Sehr Hoch"
    
    return {
        'score': final_score,
        'outlook': outlook,
        'description': description,
        'expected_return': expected_return,
        'risk': risk,
        'sector': sector,
        'industry': industry
    }

def scan_single_stock(symbol):
    """Scanne eine einzelne Aktie komplett"""
    
    data = get_stock_data(symbol)
    
    if data is None:
        return None
    
    hist = data['hist_1y']
    info = data['info']
    
   

    if hist is None or hist.empty or len(hist) < 50:
            return None

    current_price = hist['Close'].iloc[-1]
    prev_price    = hist['Close'].iloc[-2]
    change_pct    = ((current_price - prev_price) / prev_price) * 100

    
    # Scores berechnen
    tech_score, rsi, perf_1m, perf_3m = calculate_technical_score(hist)
    fund_score = calculate_fundamental_score(info)
    
    # Analysten
    analyst_rating, analyst_emoji = get_analyst_rating(info)
    
    # Kursziel
    target_price, upside = get_price_target(info, current_price)
    
    # Langfrist-Einschätzung
    longterm = get_longterm_outlook(tech_score, fund_score, info)
    
    # Gesamtscore
    total_score = (tech_score * 0.4) + (fund_score * 0.6)
    
    return {
        'symbol': symbol,
        'name': info.get('longName', symbol),
        'sector': info.get('sector', '—'),
        'current_price': current_price,
        'change_pct': change_pct,
        'market_cap': info.get('marketCap', 0),
        'pe_ratio': info.get('trailingPE', None),
        'revenue_growth': info.get('revenueGrowth', None),
        'profit_margin': info.get('profitMargins', None),
        'rsi': rsi,
        'perf_1m': perf_1m,
        'perf_3m': perf_3m,
        'tech_score': tech_score,
        'fund_score': fund_score,
        'total_score': total_score,
        'analyst_rating': analyst_rating,
        'analyst_emoji': analyst_emoji,
        'target_price': target_price,
        'upside': upside,
        'longterm': longterm,
        'hist': hist
    }
# ============================================
# SCANNER HAUPT-UI
# ============================================

def show_stock_scanner():
    """Haupt-Scanner UI"""
    
    st.title("🔍 Aktienscanner & Analyse")
    st.markdown("Scanne Aktien, erhalte Einschätzungen und Langfrist-Prognosen")
    
    # ============================================
    # TABS
    # ============================================
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔍 Markt-Scanner",
        "🔎 Einzel-Analyse",
        "📊 Vergleich",
        "🏆 Top-Picks"
    ])
    
    # ============================================
    # TAB 1: MARKT-SCANNER
    # ============================================
    
    with tab1:
        show_market_scanner()
    
    # ============================================
    # TAB 2: EINZEL-ANALYSE
    # ============================================
    
    with tab2:
        show_single_analysis()
    
    # ============================================
    # TAB 3: VERGLEICH
    # ============================================
    
    with tab3:
        show_comparison()
    
    # ============================================
    # TAB 4: TOP PICKS
    # ============================================
    
    with tab4:
        show_top_picks()

# ============================================
# MARKT-SCANNER
# ============================================

def show_market_scanner():
    """Scanne einen ganzen Markt"""
    
    st.subheader("🔍 Markt-Scanner")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        selected_list = st.selectbox(
            "📋 Aktien-Liste wählen:",
            list(STOCK_LISTS.keys())
        )
    
    with col2:
        min_score = st.slider(
            "🎯 Mindest-Score:",
            min_value=0,
            max_value=100,
            value=60
        )
    
    with col3:
        sort_by = st.selectbox(
            "📊 Sortieren nach:",
            ["Gesamt-Score", "Technisch", "Fundamental", "Performance 1M", "RSI"]
        )
    
    # Filter
    col1, col2, col3 = st.columns(3)
    
    with col1:
        filter_bullish = st.checkbox("🟢 Nur Bullish", value=False)
    
    with col2:
        filter_analyst_buy = st.checkbox("📈 Nur Analyst Buy+", value=False)
    
    with col3:
        filter_upside = st.checkbox("🎯 Nur mit Upside > 10%", value=False)
    
    st.markdown("---")
    
    if st.button("🚀 Scanner starten", type="primary"):
        
        symbols = STOCK_LISTS[selected_list]
        
        st.info(f"📊 Scanne {len(symbols)} Aktien... Dies kann 30-60 Sekunden dauern.")
        
        # Progress Bar
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        results = []
        
        for i, symbol in enumerate(symbols):
            status_text.text(f"⏳ Analysiere: {symbol} ({i+1}/{len(symbols)})")
            progress_bar.progress((i + 1) / len(symbols))
            
            result = scan_single_stock(symbol)
            
            if result:
                results.append(result)
            
            time.sleep(0.3)  # Rate limiting
        
        progress_bar.empty()
        status_text.empty()
        
        if not results:
            st.error("❌ Keine Daten gefunden!")
            return
        
        # In DataFrame umwandeln
        df_results = pd.DataFrame([{
            'Symbol': r['symbol'],
            'Name': r['name'][:25] + '...' if len(r['name']) > 25 else r['name'],
            'Sektor': r['sector'],
            'Preis': r['current_price'],
            'Änderung %': r['change_pct'],
            'Tech Score': r['tech_score'],
            'Fund Score': r['fund_score'],
            'Gesamt Score': r['total_score'],
            'RSI': r['rsi'],
            'Perf 1M %': r['perf_1m'],
            'Perf 3M %': r['perf_3m'],
            'Analyst': f"{r['analyst_emoji']} {r['analyst_rating']}",
            'Kursziel Upside %': r['upside'] if r['upside'] else 0,
            'Langfrist': r['longterm']['outlook'][:20],
        } for r in results])
        
        # Filter anwenden
        df_filtered = df_results[df_results['Gesamt Score'] >= min_score]
        
        if filter_bullish:
            df_filtered = df_filtered[df_filtered['Gesamt Score'] >= 65]
        
        if filter_analyst_buy:
            df_filtered = df_filtered[
                df_filtered['Analyst'].str.contains('Buy|Strong Buy', na=False)
            ]
        
        if filter_upside:
            df_filtered = df_filtered[df_filtered['Kursziel Upside %'] > 10]
        
        # Sortierung
        sort_map = {
            "Gesamt-Score": "Gesamt Score",
            "Technisch": "Tech Score",
            "Fundamental": "Fund Score",
            "Performance 1M": "Perf 1M %",
            "RSI": "RSI"
        }
        
        df_filtered = df_filtered.sort_values(sort_map[sort_by], ascending=False)
        
        # Ergebnis-Anzeige
        st.success(f"✅ {len(df_filtered)} Aktien gefunden (von {len(results)} gescannt)")
        
        st.markdown("---")
        
        # Übersichts-Metriken
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            bullish_count = len(df_results[df_results['Gesamt Score'] >= 65])
            st.metric("🟢 Bullish", bullish_count)
        
        with col2:
            neutral_count = len(df_results[
                (df_results['Gesamt Score'] >= 45) & 
                (df_results['Gesamt Score'] < 65)
            ])
            st.metric("🟡 Neutral", neutral_count)
        
        with col3:
            bearish_count = len(df_results[df_results['Gesamt Score'] < 45])
            st.metric("🔴 Bearish", bearish_count)
        
        with col4:
            avg_score = df_results['Gesamt Score'].mean()
            st.metric("📊 Ø Score", f"{avg_score:.1f}")
        
        st.markdown("---")
        
        # Farbige Tabelle
        def color_score(val):
            if val >= 70:
                return 'background-color: #d4edda; color: #155724'
            elif val >= 50:
                return 'background-color: #fff3cd; color: #856404'
            else:
                return 'background-color: #f8d7da; color: #721c24'
        
        def color_change(val):
            if isinstance(val, float):
                if val > 0:
                    return 'color: green'
                elif val < 0:
                    return 'color: red'
            return ''
        
        # Formatierung
        display_df = df_filtered.copy()
        display_df['Preis'] = display_df['Preis'].apply(lambda x: f"${x:.2f}")
        display_df['Änderung %'] = display_df['Änderung %'].apply(lambda x: f"{x:+.2f}%")
        display_df['Perf 1M %'] = display_df['Perf 1M %'].apply(lambda x: f"{x:+.2f}%")
        display_df['Perf 3M %'] = display_df['Perf 3M %'].apply(lambda x: f"{x:+.2f}%")
        display_df['RSI'] = display_df['RSI'].apply(lambda x: f"{x:.1f}")
        display_df['Tech Score'] = display_df['Tech Score'].apply(lambda x: f"{x:.0f}/100")
        display_df['Fund Score'] = display_df['Fund Score'].apply(lambda x: f"{x:.0f}/100")
        display_df['Gesamt Score'] = display_df['Gesamt Score'].apply(lambda x: f"{x:.0f}/100")
        display_df['Kursziel Upside %'] = display_df['Kursziel Upside %'].apply(
            lambda x: f"{x:+.1f}%" if x != 0 else "—"
        )
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=500
        )
        
        # Score-Verteilung Chart
        st.markdown("---")
        st.subheader("📊 Score-Verteilung")
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig_hist = px.histogram(
                df_results,
                x='Gesamt Score',
                nbins=20,
                title="Verteilung der Gesamt-Scores",
                color_discrete_sequence=['#3498db']
            )
            fig_hist.update_layout(height=350)
            st.plotly_chart(fig_hist, use_container_width=True)
        
        with col2:
            # Sektor-Analyse
            sector_avg = df_results.groupby('Sektor')['Gesamt Score'].mean().sort_values(ascending=True)
            
            fig_sector = go.Figure(go.Bar(
                x=sector_avg.values,
                y=sector_avg.index,
                orientation='h',
                marker_color=['green' if x >= 60 else 'orange' if x >= 45 else 'red' 
                             for x in sector_avg.values]
            ))
            
            fig_sector.update_layout(
                title="Ø Score nach Sektor",
                height=350
            )
            
            st.plotly_chart(fig_sector, use_container_width=True)
        
        # Scatter Plot: Tech vs Fund Score
        st.subheader("🎯 Technisch vs. Fundamental")
        
        fig_scatter = px.scatter(
            df_results,
            x='Tech Score',
            y='Fund Score',
            text='Symbol',
            color='Gesamt Score',
            color_continuous_scale='RdYlGn',
            title="Technischer vs. Fundamentaler Score",
            labels={
                'Tech Score': 'Technischer Score',
                'Fund Score': 'Fundamentaler Score'
            }
        )
        
        fig_scatter.update_traces(textposition='top center', marker_size=10)
        fig_scatter.update_layout(height=500)
        
        st.plotly_chart(fig_scatter, use_container_width=True)
        
        # Speichere Ergebnisse in Session State
        st.session_state['scan_results'] = results

# ============================================
# EINZEL-ANALYSE
# ============================================

def show_single_analysis():
    """Detaillierte Einzel-Aktienanalyse"""
    
    st.subheader("🔎 Detaillierte Einzel-Analyse")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        symbol = st.text_input(
            "Symbol eingeben:",
            value="AAPL",
            help="z.B. AAPL, MSFT, SAP.DE, BMW.DE"
        )
    
    with col2:
        st.write("")
        st.write("")
        analyze_btn = st.button("🔍 Analysieren", type="primary")
    
    if analyze_btn:
        with st.spinner(f"Analysiere {symbol}..."):
            result = scan_single_stock(symbol)
        
        if result is None:
            st.error(f"❌ Keine Daten für {symbol} gefunden!")
            return
        
        # ============================================
        # HEADER
        # ============================================
        
        st.markdown("---")
        
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            st.markdown(f"## {result['name']}")
            st.markdown(f"**{result['symbol']}** | {result['sector']}")
        
        with col2:
            st.metric(
                "💰 Aktueller Preis",
                f"${result['current_price']:.2f}",
                f"{result['change_pct']:+.2f}%"
            )
        
        with col3:
            market_cap = result['market_cap']
            if market_cap > 1e12:
                cap_str = f"${market_cap/1e12:.1f}T"
            elif market_cap > 1e9:
                cap_str = f"${market_cap/1e9:.1f}B"
            else:
                cap_str = f"${market_cap/1e6:.1f}M"
            
            st.metric("📊 Marktkapitalisierung", cap_str)
        
        st.markdown("---")
        
        # ============================================
        # SCORE-ÜBERSICHT
        # ============================================
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            fig_tech = go.Figure(go.Indicator(
                mode="gauge+number",
                value=result['tech_score'],
                title={'text': "Technischer Score"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "blue"},
                    'steps': [
                        {'range': [0, 40], 'color': "#ffcccc"},
                        {'range': [40, 65], 'color': "#fff3cd"},
                        {'range': [65, 100], 'color': "#d4edda"}
                    ]
                }
            ))
            fig_tech.update_layout(height=250)
            st.plotly_chart(fig_tech, use_container_width=True)
        
        with col2:
            fig_fund = go.Figure(go.Indicator(
                mode="gauge+number",
                value=result['fund_score'],
                title={'text': "Fundamentaler Score"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "green"},
                    'steps': [
                        {'range': [0, 40], 'color': "#ffcccc"},
                        {'range': [40, 65], 'color': "#fff3cd"},
                        {'range': [65, 100], 'color': "#d4edda"}
                    ]
                }
            ))
            fig_fund.update_layout(height=250)
            st.plotly_chart(fig_fund, use_container_width=True)
        
        with col3:
            fig_total = go.Figure(go.Indicator(
                mode="gauge+number",
                value=result['total_score'],
                title={'text': "Gesamt Score"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 40], 'color': "#ffcccc"},
                        {'range': [40, 65], 'color': "#fff3cd"},
                        {'range': [65, 100], 'color': "#d4edda"}
                    ]
                }
            ))
            fig_total.update_layout(height=250)
            st.plotly_chart(fig_total, use_container_width=True)
        
        st.markdown("---")
        
        # ============================================
        # AKTUELLE EINSCHÄTZUNG
        # ============================================
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Aktuelle Einschätzung")
            
            # Analyst Rating
            st.markdown(f"""
            | Kennzahl | Wert |
            |----------|------|
            | 🎯 Analysten-Rating | {result['analyst_emoji']} **{result['analyst_rating']}** |
            | 📈 Kursziel (Ø) | {'$' + str(round(result['target_price'], 2)) if result['target_price'] else '—'} |
            | 🚀 Upside-Potenzial | {str(round(result['upside'], 1)) + '%' if result['upside'] else '—'} |
            | 📊 RSI (14) | {result['rsi']:.1f} |
            | 📅 Performance 1M | {result['perf_1m']:+.2f}% |
            | 📅 Performance 3M | {result['perf_3m']:+.2f}% |
            """)
            
            # RSI Einschätzung
            rsi = result['rsi']
            if rsi > 70:
                st.warning(f"⚠️ RSI {rsi:.1f}: Aktie ist **überkauft** - Rücksetzer möglich")
            elif rsi < 30:
                st.success(f"✅ RSI {rsi:.1f}: Aktie ist **überverkauft** - Kaufchance möglich")
            else:
                st.info(f"📊 RSI {rsi:.1f}: Aktie ist **neutral** bewertet")
        
        with col2:
            st.subheader("💡 Fundamentaldaten")
            
            pe = result['pe_ratio']
            rev_growth = result['revenue_growth']
            profit_margin = result['profit_margin']
            
            st.markdown(f"""
            | Kennzahl | Wert | Bewertung |
            |----------|------|-----------|
            | 📊 KGV (P/E) | {f'{pe:.1f}' if pe else '—'} | {'✅ Günstig' if pe and pe < 20 else '⚠️ Fair' if pe and pe < 35 else '❌ Teuer' if pe else '—'} |
            | 📈 Umsatzwachstum | {f'{rev_growth*100:.1f}%' if rev_growth else '—'} | {'✅ Stark' if rev_growth and rev_growth > 0.15 else '⚠️ Moderat' if rev_growth and rev_growth > 0 else '❌ Negativ' if rev_growth else '—'} |
            | 💰 Gewinnmarge | {f'{profit_margin*100:.1f}%' if profit_margin else '—'} | {'✅ Hoch' if profit_margin and profit_margin > 0.15 else '⚠️ Mittel' if profit_margin and profit_margin > 0.05 else '❌ Niedrig' if profit_margin else '—'} |
            """)
        
        st.markdown("---")
        
        # ============================================
        # LANGFRIST-EINSCHÄTZUNG
        # ============================================
        
        st.subheader("🔮 Langfrist-Einschätzung (3-5 Jahre)")
        
        longterm = result['longterm']
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("⭐ Outlook", longterm['outlook'][:20])
        
        with col2:
            st.metric("📈 Erw. Rendite p.a.", longterm['expected_return'])
        
        with col3:
            st.metric("⚠️ Risiko", longterm['risk'])
        
        with col4:
            st.metric("🏭 Sektor", longterm['sector'][:15] if longterm['sector'] else '—')
        
        # Beschreibung
        if longterm['score'] >= 65:
            st.success(f"💡 **Langfrist-Analyse:** {longterm['description']}")
        elif longterm['score'] >= 45:
            st.warning(f"💡 **Langfrist-Analyse:** {longterm['description']}")
        else:
            st.error(f"💡 **Langfrist-Analyse:** {longterm['description']}")
        
        st.markdown("---")
        
        # ============================================
        # PREIS-CHART
        # ============================================
        
        st.subheader("📈 Preis-Chart (1 Jahr)")
        
        hist = result['hist']
        
        # Indikatoren berechnen
        hist['SMA20'] = hist['Close'].rolling(20).mean()
        hist['SMA50'] = hist['Close'].rolling(50).mean()
        hist['SMA200'] = hist['Close'].rolling(200).mean()
        
        fig = go.Figure()
        
        fig.add_trace(go.Candlestick(
            x=hist.index,
            open=hist['Open'],
            high=hist['High'],
            low=hist['Low'],
            close=hist['Close'],
            name='Preis'
        ))
        
        fig.add_trace(go.Scatter(
            x=hist.index, y=hist['SMA20'],
            name='SMA 20', line=dict(color='orange', width=1.5)
        ))
        
        fig.add_trace(go.Scatter(
            x=hist.index, y=hist['SMA50'],
            name='SMA 50', line=dict(color='blue', width=1.5)
        ))
        
        fig.add_trace(go.Scatter(
            x=hist.index, y=hist['SMA200'],
            name='SMA 200', line=dict(color='red', width=1.5)
        ))
        
        # Kursziel einzeichnen
        if result['target_price']:
            fig.add_hline(
                y=result['target_price'],
                line_dash="dash",
                line_color="green",
                annotation_text=f"Kursziel: ${result['target_price']:.2f}",
                annotation_position="right"
            )
        
        fig.update_layout(
            title=f"{result['name']} - 1 Jahr",
            xaxis_title="Datum",
            yaxis_title="Preis ($)",
            height=550,
            xaxis_rangeslider_visible=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # ============================================
        # DISCLAIMER
        # ============================================
        
        st.markdown("---")
        st.caption("""
        ⚠️ **Disclaimer:** Diese Analyse dient nur zu Informationszwecken und stellt keine 
        Anlageberatung dar. Alle Einschätzungen basieren auf historischen Daten und 
        mathematischen Modellen. Vergangene Performance garantiert keine zukünftigen Ergebnisse. 
        Investiere nur Geld, dessen Verlust du dir leisten kannst.
        """)
# ============================================
# AKTIEN-VERGLEICH
# ============================================

def show_comparison():
    """Vergleiche mehrere Aktien"""
    
    st.subheader("📊 Aktien-Vergleich")
    
    st.info("Vergleiche bis zu 5 Aktien direkt miteinander")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        symbols_input = st.text_input(
            "Symbole eingeben (kommagetrennt):",
            value="AAPL, MSFT, GOOGL, AMZN, NVDA",
            help="Bis zu 5 Symbole, z.B.: AAPL, MSFT, SAP.DE"
        )
    
    with col2:
        st.write("")
        st.write("")
        compare_btn = st.button("🔍 Vergleichen", type="primary")
    
    if compare_btn:
        symbols = [s.strip().upper() for s in symbols_input.split(",")][:5]
        
        with st.spinner(f"Analysiere {len(symbols)} Aktien..."):
            results = []
            
            progress = st.progress(0)
            
            for i, symbol in enumerate(symbols):
                result = scan_single_stock(symbol)
                if result:
                    results.append(result)
                progress.progress((i + 1) / len(symbols))
                time.sleep(0.3)
            
            progress.empty()
        
        if not results:
            st.error("❌ Keine Daten gefunden!")
            return
        
        st.markdown("---")
        
        # ============================================
        # SCORE VERGLEICH
        # ============================================
        
        st.subheader("🏆 Score-Vergleich")
        
        names = [r['symbol'] for r in results]
        tech_scores = [r['tech_score'] for r in results]
        fund_scores = [r['fund_score'] for r in results]
        total_scores = [r['total_score'] for r in results]
        
        fig_compare = go.Figure()
        
        fig_compare.add_trace(go.Bar(
            name='Technisch',
            x=names,
            y=tech_scores,
            marker_color='#3498db'
        ))
        
        fig_compare.add_trace(go.Bar(
            name='Fundamental',
            x=names,
            y=fund_scores,
            marker_color='#2ecc71'
        ))
        
        fig_compare.add_trace(go.Bar(
            name='Gesamt',
            x=names,
            y=total_scores,
            marker_color='#9b59b6'
        ))
        
        fig_compare.update_layout(
            barmode='group',
            title="Score-Vergleich",
            yaxis_title="Score (0-100)",
            height=400
        )
        
        st.plotly_chart(fig_compare, use_container_width=True)
        
        # ============================================
        # KENNZAHLEN VERGLEICH
        # ============================================
        
        st.subheader("📋 Kennzahlen-Vergleich")
        
        compare_data = []
        
        for r in results:
            compare_data.append({
                'Symbol': r['symbol'],
                'Name': r['name'][:20],
                'Preis': f"${r['current_price']:.2f}",
                'Änderung': f"{r['change_pct']:+.2f}%",
                'Tech Score': f"{r['tech_score']:.0f}/100",
                'Fund Score': f"{r['fund_score']:.0f}/100",
                'Gesamt': f"{r['total_score']:.0f}/100",
                'RSI': f"{r['rsi']:.1f}",
                'KGV': f"{r['pe_ratio']:.1f}" if r['pe_ratio'] else "—",
                'Perf 1M': f"{r['perf_1m']:+.2f}%",
                'Perf 3M': f"{r['perf_3m']:+.2f}%",
                'Analyst': f"{r['analyst_emoji']} {r['analyst_rating']}",
                'Upside': f"{r['upside']:+.1f}%" if r['upside'] else "—",
                'Outlook': r['longterm']['outlook'][:25]
            })
        
        df_compare = pd.DataFrame(compare_data)
        
        st.dataframe(
            df_compare,
            use_container_width=True,
            hide_index=True
        )
        
        # ============================================
        # NORMALISIERTER PREIS-VERGLEICH
        # ============================================
        
        st.markdown("---")
        st.subheader("📈 Performance-Vergleich (normalisiert auf 100)")
        
        fig_perf = go.Figure()
        
        colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6']
        
        for i, r in enumerate(results):
            hist = r['hist']
            normalized = (hist['Close'] / hist['Close'].iloc[0]) * 100
            
            fig_perf.add_trace(go.Scatter(
                x=hist.index,
                y=normalized,
                name=r['symbol'],
                line=dict(color=colors[i % len(colors)], width=2)
            ))
        
        fig_perf.add_hline(
            y=100,
            line_dash="dash",
            line_color="gray",
            annotation_text="Startpunkt"
        )
        
        fig_perf.update_layout(
            title="Relative Performance (1 Jahr)",
            xaxis_title="Datum",
            yaxis_title="Normalisierter Preis",
            height=500,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig_perf, use_container_width=True)
        
        # ============================================
        # RADAR CHART
        # ============================================
        
        st.markdown("---")
        st.subheader("🕸️ Radar-Chart Vergleich")
        
        categories = [
            'Tech Score', 'Fund Score',
            'Momentum', 'Bewertung', 'Wachstum'
        ]
        
        fig_radar = go.Figure()
        
        for i, r in enumerate(results):
            # Momentum (basierend auf Performance)
            momentum = min(100, max(0, 50 + r['perf_3m'] * 2))
            
            # Bewertung (invertiertes KGV)
            pe = r['pe_ratio']
            if pe and pe > 0:
                bewertung = max(0, min(100, 100 - (pe - 10) * 1.5))
            else:
                bewertung = 50
            
            # Wachstum
            rev_growth = r['revenue_growth']
            if rev_growth:
                wachstum = min(100, max(0, 50 + rev_growth * 200))
            else:
                wachstum = 50
            
            values = [
                r['tech_score'],
                r['fund_score'],
                momentum,
                bewertung,
                wachstum
            ]
            
            fig_radar.add_trace(go.Scatterpolar(
                r=values + [values[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name=r['symbol'],
                line_color=colors[i % len(colors)],
                opacity=0.6
            ))
        
        fig_radar.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100]
                )
            ),
            title="Multi-Dimensionaler Vergleich",
            height=500
        )
        
        st.plotly_chart(fig_radar, use_container_width=True)
        
        # ============================================
        # EMPFEHLUNG
        # ============================================
        
        st.markdown("---")
        st.subheader("🏆 Empfehlung")
        
        best = max(results, key=lambda x: x['total_score'])
        worst = min(results, key=lambda x: x['total_score'])
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.success(f"""
            ### 🥇 Beste Wahl: {best['symbol']}
            
            **Score:** {best['total_score']:.0f}/100  
            **Analyst:** {best['analyst_emoji']} {best['analyst_rating']}  
            **Upside:** {f"{best['upside']:+.1f}%" if best['upside'] else '—'}  
            **Outlook:** {best['longterm']['outlook']}  
            
            ✅ {best['longterm']['description']}
            """)
        
        with col2:
            st.error(f"""
            ### ⚠️ Schwächste Wahl: {worst['symbol']}
            
            **Score:** {worst['total_score']:.0f}/100  
            **Analyst:** {worst['analyst_emoji']} {worst['analyst_rating']}  
            **Upside:** {f"{worst['upside']:+.1f}%" if worst['upside'] else '—'}  
            **Outlook:** {worst['longterm']['outlook']}  
            
            ❌ {worst['longterm']['description']}
            """)

# ============================================
# TOP PICKS
# ============================================

def show_top_picks():
    """Zeige Top-Picks aus vorherigem Scan"""
    
    st.subheader("🏆 Top-Picks & Watchlist")
    
    # Prüfe ob Scan-Ergebnisse vorhanden
    if 'scan_results' not in st.session_state or not st.session_state['scan_results']:
        st.info("💡 Führe zuerst einen Markt-Scan durch, um Top-Picks zu sehen!")
        
        st.markdown("---")
        st.subheader("📋 Manuelle Watchlist")
        
        # Manuelle Watchlist
        watchlist_input = st.text_input(
            "Symbole zur Watchlist hinzufügen:",
            placeholder="AAPL, MSFT, SAP.DE..."
        )
        
        if st.button("➕ Hinzufügen"):
            if watchlist_input:
                symbols = [s.strip() for s in watchlist_input.split(",")]
                
                if 'watchlist' not in st.session_state:
                    st.session_state['watchlist'] = []
                
                st.session_state['watchlist'].extend(symbols)
                st.success(f"✅ {len(symbols)} Aktien hinzugefügt!")
        
        if 'watchlist' in st.session_state and st.session_state['watchlist']:
            st.markdown("### 📋 Deine Watchlist:")
            
            for symbol in st.session_state['watchlist']:
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    st.write(f"📌 {symbol}")
                
                with col2:
                    if st.button("❌", key=f"del_{symbol}"):
                        st.session_state['watchlist'].remove(symbol)
                        st.rerun()
        
        return
    
    results = st.session_state['scan_results']
    
    # Sortiere nach Score
    sorted_results = sorted(results, key=lambda x: x['total_score'], reverse=True)
    
    # ============================================
    # TOP 5 KAUFKANDIDATEN
    # ============================================
    
    st.subheader("🟢 Top 5 Kaufkandidaten")
    
    top5 = sorted_results[:5]
    
    cols = st.columns(5)
    
    for i, (col, r) in enumerate(zip(cols, top5)):
        with col:
            score_color = "🟢" if r['total_score'] >= 65 else "🟡"
            
            st.markdown(f"""
            **#{i+1} {r['symbol']}**
            
            {score_color} Score: **{r['total_score']:.0f}**
            
            💰 ${r['current_price']:.2f}
            
            {r['change_pct']:+.2f}%
            
            {r['analyst_emoji']} {r['analyst_rating']}
            
            📈 {r['longterm']['expected_return']}
            """)
    
    st.markdown("---")
    
    # ============================================
    # KATEGORISIERTE PICKS
    # ============================================
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("💎 Value-Picks (Günstig bewertet)")
        
        value_picks = [
            r for r in results
            if r['pe_ratio'] and 0 < r['pe_ratio'] < 20
            and r['total_score'] >= 55
        ]
        value_picks = sorted(value_picks, key=lambda x: x['total_score'], reverse=True)[:5]
        
        if value_picks:
            for r in value_picks:
                with st.expander(f"📌 {r['symbol']} - KGV: {r['pe_ratio']:.1f} | Score: {r['total_score']:.0f}/100"):
                    st.markdown(f"""
                    - **Preis:** ${r['current_price']:.2f} ({r['change_pct']:+.2f}%)
                    - **KGV:** {r['pe_ratio']:.1f} ✅ Günstig
                    - **Analyst:** {r['analyst_emoji']} {r['analyst_rating']}
                    - **Upside:** {f"{r['upside']:+.1f}%" if r['upside'] else '—'}
                    - **Outlook:** {r['longterm']['outlook']}
                    - **Erwartete Rendite:** {r['longterm']['expected_return']}
                    """)
        else:
            st.info("Keine Value-Picks im aktuellen Scan gefunden")
    
    with col2:
        st.subheader("🚀 Momentum-Picks (Starker Trend)")
        
        momentum_picks = [
            r for r in results
            if r['perf_3m'] > 10
            and r['total_score'] >= 55
        ]
        momentum_picks = sorted(momentum_picks, key=lambda x: x['perf_3m'], reverse=True)[:5]
        
        if momentum_picks:
            for r in momentum_picks:
                with st.expander(f"📌 {r['symbol']} - 3M: {r['perf_3m']:+.1f}% | Score: {r['total_score']:.0f}/100"):
                    st.markdown(f"""
                    - **Preis:** ${r['current_price']:.2f} ({r['change_pct']:+.2f}%)
                    - **Performance 1M:** {r['perf_1m']:+.2f}%
                    - **Performance 3M:** {r['perf_3m']:+.2f}% 🚀
                    - **RSI:** {r['rsi']:.1f}
                    - **Analyst:** {r['analyst_emoji']} {r['analyst_rating']}
                    - **Outlook:** {r['longterm']['outlook']}
                    """)
        else:
            st.info("Keine Momentum-Picks im aktuellen Scan gefunden")
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🛡️ Defensive-Picks (Stabil & Sicher)")
        
        defensive_picks = [
            r for r in results
            if r['sector'] in ['Consumer Defensive', 'Utilities', 'Healthcare']
            and r['total_score'] >= 50
        ]
        defensive_picks = sorted(defensive_picks, key=lambda x: x['total_score'], reverse=True)[:5]
        
        if defensive_picks:
            for r in defensive_picks:
                with st.expander(f"📌 {r['symbol']} - {r['sector']} | Score: {r['total_score']:.0f}/100"):
                    st.markdown(f"""
                    - **Preis:** ${r['current_price']:.2f}
                    - **Sektor:** {r['sector']} 🛡️
                    - **Gewinnmarge:** {f"{r['profit_margin']*100:.1f}%" if r['profit_margin'] else '—'}
                    - **Analyst:** {r['analyst_emoji']} {r['analyst_rating']}
                    - **Risiko:** {r['longterm']['risk']}
                    - **Erwartete Rendite:** {r['longterm']['expected_return']}
                    """)
        else:
            st.info("Keine Defensive-Picks im aktuellen Scan gefunden")
    
    with col2:
        st.subheader("⚡ Wachstums-Picks (Hohes Potenzial)")
        
        growth_picks = [
            r for r in results
            if r['revenue_growth'] and r['revenue_growth'] > 0.15
            and r['total_score'] >= 55
        ]
        growth_picks = sorted(growth_picks, key=lambda x: x['revenue_growth'] or 0, reverse=True)[:5]
        
        if growth_picks:
            for r in growth_picks:
                with st.expander(f"📌 {r['symbol']} - Wachstum: {r['revenue_growth']*100:.1f}% | Score: {r['total_score']:.0f}/100"):
                    st.markdown(f"""
                    - **Preis:** ${r['current_price']:.2f}
                    - **Umsatzwachstum:** {r['revenue_growth']*100:.1f}% ⚡
                    - **Gewinnmarge:** {f"{r['profit_margin']*100:.1f}%" if r['profit_margin'] else '—'}
                    - **Analyst:** {r['analyst_emoji']} {r['analyst_rating']}
                    - **Upside:** {f"{r['upside']:+.1f}%" if r['upside'] else '—'}
                    - **Outlook:** {r['longterm']['outlook']}
                    - **Erwartete Rendite:** {r['longterm']['expected_return']}
                    """)
        else:
            st.info("Keine Wachstums-Picks im aktuellen Scan gefunden")
    
    st.markdown("---")
    
    # ============================================
    # MEIDEN-LISTE
    # ============================================
    
    st.subheader("⚠️ Aktien zum Meiden (Schwache Signale)")
    
    avoid_list = sorted(results, key=lambda x: x['total_score'])[:5]
    
    cols = st.columns(5)
    
    for col, r in zip(cols, avoid_list):
        with col:
            st.markdown(f"""
            **⚠️ {r['symbol']}**
            
            🔴 Score: **{r['total_score']:.0f}**
            
            💰 ${r['current_price']:.2f}
            
            {r['change_pct']:+.2f}%
            
            {r['analyst_emoji']} {r['analyst_rating']}
            
            📉 {r['longterm']['risk']}
            """)
    
    st.markdown("---")
    
    # Disclaimer
    st.caption("""
    ⚠️ **Disclaimer:** Alle Einschätzungen und Empfehlungen basieren auf 
    automatisierten Algorithmen und historischen Daten. Dies stellt keine 
    Anlageberatung dar. Bitte führe eigene Recherchen durch und konsultiere 
    bei Bedarf einen Finanzberater. Investitionen sind mit Risiken verbunden.
    """)
