import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

# Eigene Module
from auth import show_auth_page
from database import get_user_trades, get_user_stats, get_user_info

# Trading Journal und Community (optional)
try:
    from trading_journal import show_trading_journal as show_journal_module
    JOURNAL_AVAILABLE = True
except ImportError:
    JOURNAL_AVAILABLE = False

try:
    from community import show_community as show_community_module
    COMMUNITY_AVAILABLE = True
except ImportError:
    COMMUNITY_AVAILABLE = False

# Scanner Import (NEU)
try:
    from stock_scanner import show_stock_scanner
    SCANNER_AVAILABLE = True
except ImportError:
    SCANNER_AVAILABLE = False

# ============================================
# PAGE CONFIG
# ============================================

st.set_page_config(
    page_title="Trading Analysis Tool Pro",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================
# SESSION STATE INITIALISIERUNG
# ============================================

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['user_id'] = None
    st.session_state['username'] = None

# ============================================
# CUSTOM CSS
# ============================================

st.markdown("""
<style>
    .main {
        padding: 0rem 1rem;
    }
    
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
    }
    
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        font-weight: 600;
    }
    
    .css-1d391kg {
        background-color: #f8f9fa;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
    }
    
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        background-color: #f0f2f6;
        border-radius: 5px;
    }
    
    .streamlit-expanderHeader {
        background-color: #f0f2f6;
        border-radius: 5px;
    }
    
    .stAlert {
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

# ============================================
# HILFSFUNKTIONEN
# ============================================

@st.cache_data(ttl=3600)
def load_stock_data(symbol, period="1y"):
    """Lade Aktiendaten von Yahoo Finance"""
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period)
        
        if df.empty:
            return None, "Keine Daten gefunden!"
        
        return df, None
    
    except Exception as e:
        return None, f"Fehler beim Laden: {str(e)}"

def calculate_indicators(df):
    """Berechne technische Indikatoren"""
    df['SMA_20'] = df['Close'].rolling(window=20).mean()
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()
    df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
    df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = df['EMA_12'] - df['EMA_26']
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Histogram'] = df['MACD'] - df['Signal']
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    df['BB_Middle'] = df['Close'].rolling(window=20).mean()
    bb_std = df['Close'].rolling(window=20).std()
    df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
    df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df['ATR'] = true_range.rolling(14).mean()
    df['Volume_MA'] = df['Volume'].rolling(window=20).mean()
    return df

def calculate_position_size(capital, risk_pct, entry_price, stop_loss):
    """Berechne optimale Positionsgröße"""
    risk_amount = capital * (risk_pct / 100)
    price_risk = abs(entry_price - stop_loss)
    if price_risk == 0:
        return 0, 0
    position_size = risk_amount / price_risk
    position_value = position_size * entry_price
    return position_size, position_value

# ============================================
# HAUPTPROGRAMM
# ============================================

def main():
    """Hauptfunktion"""
    
    if not st.session_state.get('logged_in'):
        show_auth_page()
        return
    
    with st.sidebar:
        st.title("📈 Trading Tool Pro")
        st.markdown(f"**👤 {st.session_state['username']}**")
        
        if st.button("🚪 Logout"):
            st.session_state['logged_in'] = False
            st.rerun()
        
        st.markdown("---")
        
        page = st.radio(
            "Navigation:",
            [
                "🏠 Dashboard",
                "📊 Technische Analyse",
                "💰 Position Sizing",
                "📈 Chart-Analyse",
                "🎯 Fibonacci & Pivot",
                "🔥 Korrelations-Heatmap",
                "📅 Saisonalität",
                "🎯 Stabilitäts-Score",
                "🔗 Lead-Lag Analyse",
                "🎯 Backtest",
                "📰 Wirtschaftskalender",
                "📄 PDF Report",
                "🔍 Aktienscanner",        # ← NEU
                "📓 Trading Journal",
                "👥 Community",
                "⚙️ Einstellungen"
            ]
        )
        
        st.markdown("---")
        st.markdown("### 📊 Quick Stats")
        
        try:
            user_id = st.session_state.get('user_id')
            if user_id:
                stats = get_user_stats(user_id)
                if stats:
                    st.metric("Offene Trades", stats.get('open_trades', 0))
                    st.metric("Heute P/L", f"€{stats.get('today_pl', 0):+.2f}", f"{stats.get('today_pl_pct', 0):+.2f}%")
                    st.metric("Win-Rate", f"{stats.get('win_rate', 0):.1f}%")
                else:
                    st.metric("Offene Trades", "0")
                    st.metric("Heute P/L", "€0.00")
                    st.metric("Win-Rate", "0.0%")
            else:
                st.metric("Offene Trades", "0")
                st.metric("Heute P/L", "€0.00")
                st.metric("Win-Rate", "0.0%")
        except Exception:
            st.metric("Offene Trades", "—")
            st.metric("Heute P/L", "—")
            st.metric("Win-Rate", "—")
    
    # ============================================
    # SEITEN-ROUTING
    # ============================================
    
    if page == "🏠 Dashboard":
        show_dashboard()
    elif page == "📊 Technische Analyse":
        show_technical_analysis()
    elif page == "💰 Position Sizing":
        show_position_sizing()
    elif page == "📈 Chart-Analyse":
        show_chart_analysis()
    elif page == "🎯 Fibonacci & Pivot":
        show_fibonacci_pivot()
    elif page == "🔥 Korrelations-Heatmap":
        show_correlation_heatmap()
    elif page == "📅 Saisonalität":
        show_seasonality()
    elif page == "🎯 Stabilitäts-Score":
        show_stability_score()
    elif page == "🔗 Lead-Lag Analyse":
        show_lead_lag_analysis()
    elif page == "🎯 Backtest":
        show_backtest()
    elif page == "📰 Wirtschaftskalender":
        show_economic_calendar()
    elif page == "📄 PDF Report":
        show_pdf_report()
    elif page == "🔍 Aktienscanner":          # ← NEU
        if SCANNER_AVAILABLE:
            show_stock_scanner()
        else:
            st.error("❌ stock_scanner.py nicht gefunden! Bitte erstelle die Datei.")
    elif page == "📓 Trading Journal":
        show_trading_journal()
    elif page == "👥 Community":
        show_community()
    elif page == "⚙️ Einstellungen":
        show_settings()

# ============================================
# DASHBOARD
# ============================================

def show_dashboard():
    st.title("🏠 Dashboard")
    st.markdown("Willkommen zurück, **" + st.session_state['username'] + "**! 👋")
    
    user_id = st.session_state.get('user_id')
    
    try:
        trades = get_user_trades(user_id, limit=100)
        if trades and len(trades) > 0:
            df_trades = pd.DataFrame(trades)
            total_pl = df_trades['profit_loss'].sum()
            initial_capital = 10000
            portfolio_value = initial_capital + total_pl
            portfolio_change_pct = (total_pl / initial_capital) * 100
            open_positions = len(df_trades[df_trades['status'] == 'open'])
            closed_trades = df_trades[df_trades['status'] == 'closed']
            if len(closed_trades) > 0:
                winning_trades = len(closed_trades[closed_trades['profit_loss'] > 0])
                win_rate = (winning_trades / len(closed_trades)) * 100
                best_trade = closed_trades.loc[closed_trades['profit_loss'].idxmax()]
                best_trade_value = best_trade['profit_loss']
                best_trade_asset = best_trade['symbol']
            else:
                win_rate = 0
                best_trade_value = 0
                best_trade_asset = "—"
        else:
            portfolio_value = 10000
            total_pl = 0
            portfolio_change_pct = 0
            open_positions = 0
            win_rate = 0
            best_trade_value = 0
            best_trade_asset = "—"
    except Exception as e:
        st.error(f"Fehler beim Laden der Daten: {str(e)}")
        portfolio_value = 10000
        total_pl = 0
        portfolio_change_pct = 0
        open_positions = 0
        win_rate = 0
        best_trade_value = 0
        best_trade_asset = "—"
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💰 Portfolio-Wert", f"€{portfolio_value:,.2f}", f"€{total_pl:+,.2f} ({portfolio_change_pct:+.1f}%)")
    with col2:
        st.metric("📊 Offene Positionen", open_positions)
    with col3:
        st.metric("🎯 Win-Rate", f"{win_rate:.1f}%")
    with col4:
        st.metric("📈 Beste Trade", f"€{best_trade_value:+,.2f}", best_trade_asset)
    
    st.markdown("---")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("📊 Markt-Übersicht")
        symbols = {
            'EUR/USD': 'EURUSD=X',
            'Gold': 'GC=F',
            'BTC-USD': 'BTC-USD',
            'S&P 500': '^GSPC',
            'Öl': 'CL=F'
        }
        market_data = []
        for name, symbol in symbols.items():
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period='2d')
                if not hist.empty and len(hist) >= 2:
                    current_price = hist['Close'].iloc[-1]
                    prev_price = hist['Close'].iloc[-2]
                    change_pct = ((current_price - prev_price) / prev_price) * 100
                    market_data.append({
                        'Asset': name,
                        'Preis': f"{current_price:.2f}",
                        'Änderung': f"{change_pct:+.2f}%",
                        'Trend': '🟢' if change_pct > 0 else '🔴'
                    })
            except:
                pass
        if market_data:
            df_market = pd.DataFrame(market_data)
            st.dataframe(df_market, use_container_width=True, hide_index=True)
        else:
            st.info("Marktdaten werden geladen...")
    
    with col2:
        st.subheader("🔥 Trending Assets")
        st.markdown("""
        1. 🥇 **Gold** (Safe Haven)
        2. 🥈 **EUR/USD** (Forex)
        3. 🥉 **S&P 500** (Indices)
        4. 📈 **Öl** (Commodities)
        5. 📊 **BTC-USD** (Crypto)
        """)
    
    st.markdown("---")
    st.subheader("📋 Letzte Trades")
    
    try:
        recent_trades = get_user_trades(user_id, limit=10)
        if recent_trades and len(recent_trades) > 0:
            df_recent = pd.DataFrame(recent_trades)
            display_df = df_recent[['entry_date', 'symbol', 'direction', 'entry_price', 'exit_price', 'profit_loss', 'status']].copy()
            display_df.columns = ['Datum', 'Asset', 'Typ', 'Entry', 'Exit', 'P/L', 'Status']
            display_df['Status'] = display_df['Status'].apply(
                lambda x: '✅ Geschlossen' if x == 'closed' else '🟡 Offen'
            )
            display_df['P/L'] = display_df['P/L'].apply(lambda x: f"€{x:+,.2f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        else:
            st.info("Noch keine Trades vorhanden. Starte dein erstes Trading im Journal!")
    except Exception as e:
        st.error(f"Fehler beim Laden der Trades: {str(e)}")
# ============================================
# TECHNISCHE ANALYSE
# ============================================

def show_technical_analysis():
    st.title("📊 Technische Analyse")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        symbol = st.text_input(
            "Symbol eingeben:",
            value="EURUSD=X",
            help="Beispiele: EURUSD=X, GC=F (Gold), BTC-USD, ^GSPC (S&P 500)"
        )
    with col2:
        period = st.selectbox("Zeitraum:", ["1mo", "3mo", "6mo", "1y", "2y", "5y"], index=3)
    with col3:
        st.write("")
        st.write("")
        analyze_btn = st.button("🔍 Analysieren", type="primary")
    
    if analyze_btn:
        with st.spinner(f"Lade Daten für {symbol}..."):
            df, error = load_stock_data(symbol, period)
            if error:
                st.error(f"❌ {error}")
                return
            
            df = calculate_indicators(df)
            current_price = df['Close'].iloc[-1]
            prev_price = df['Close'].iloc[-2]
            price_change = current_price - prev_price
            price_change_pct = (price_change / prev_price) * 100
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("💰 Aktueller Preis", f"${current_price:.2f}", f"{price_change_pct:+.2f}%")
            with col2:
                st.metric("📈 Hoch (52W)", f"${df['High'].max():.2f}")
            with col3:
                st.metric("📉 Tief (52W)", f"${df['Low'].min():.2f}")
            with col4:
                st.metric("📊 Volumen", f"{df['Volume'].iloc[-1]:,.0f}")
            
            st.markdown("---")
            st.subheader("📈 Preis-Chart mit Indikatoren")
            
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=df.index, open=df['Open'], high=df['High'],
                low=df['Low'], close=df['Close'], name='Price'
            ))
            fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], name='SMA 20', line=dict(color='orange', width=1)))
            fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], name='SMA 50', line=dict(color='blue', width=1)))
            fig.add_trace(go.Scatter(x=df.index, y=df['SMA_200'], name='SMA 200', line=dict(color='red', width=1)))
            fig.add_trace(go.Scatter(x=df.index, y=df['BB_Upper'], name='BB Upper', line=dict(color='gray', width=1, dash='dash')))
            fig.add_trace(go.Scatter(x=df.index, y=df['BB_Lower'], name='BB Lower', line=dict(color='gray', width=1, dash='dash'), fill='tonexty'))
            fig.update_layout(
                title=f"{symbol} - Technische Analyse",
                xaxis_title="Datum", yaxis_title="Preis",
                height=600, xaxis_rangeslider_visible=False
            )
            st.plotly_chart(fig, use_container_width=True)
            
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("📊 RSI (Relative Strength Index)")
                fig_rsi = go.Figure()
                fig_rsi.add_trace(go.Scatter(x=df.index, y=df['RSI'], name='RSI', line=dict(color='purple')))
                fig_rsi.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Überkauft")
                fig_rsi.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Überverkauft")
                fig_rsi.update_layout(height=300, yaxis_range=[0, 100])
                st.plotly_chart(fig_rsi, use_container_width=True)
                current_rsi = df['RSI'].iloc[-1]
                if current_rsi > 70:
                    st.warning(f"⚠️ RSI: {current_rsi:.1f} - **Überkauft**")
                elif current_rsi < 30:
                    st.success(f"✅ RSI: {current_rsi:.1f} - **Überverkauft**")
                else:
                    st.info(f"📊 RSI: {current_rsi:.1f} - **Neutral**")
            
            with col2:
                st.subheader("📈 MACD")
                fig_macd = go.Figure()
                fig_macd.add_trace(go.Scatter(x=df.index, y=df['MACD'], name='MACD', line=dict(color='blue')))
                fig_macd.add_trace(go.Scatter(x=df.index, y=df['Signal'], name='Signal', line=dict(color='red')))
                fig_macd.add_trace(go.Bar(x=df.index, y=df['MACD_Histogram'], name='Histogram'))
                fig_macd.update_layout(height=300)
                st.plotly_chart(fig_macd, use_container_width=True)
                current_macd = df['MACD'].iloc[-1]
                current_signal = df['Signal'].iloc[-1]
                if current_macd > current_signal:
                    st.success("✅ MACD über Signal - **Bullish**")
                else:
                    st.error("❌ MACD unter Signal - **Bearish**")
            
            st.markdown("---")
            st.subheader("📋 Technische Zusammenfassung")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown("### 📊 Trend")
                if df['Close'].iloc[-1] > df['SMA_200'].iloc[-1]:
                    st.success("🟢 **Aufwärtstrend** (über SMA 200)")
                else:
                    st.error("🔴 **Abwärtstrend** (unter SMA 200)")
            with col2:
                st.markdown("### 🎯 Signal")
                if current_rsi < 30 and current_macd > current_signal:
                    st.success("🟢 **Kaufsignal**")
                elif current_rsi > 70 and current_macd < current_signal:
                    st.error("🔴 **Verkaufssignal**")
                else:
                    st.info("🟡 **Neutral**")
            with col3:
                st.markdown("### 📈 Volatilität")
                atr = df['ATR'].iloc[-1]
                st.metric("ATR (14)", f"{atr:.2f}")

# ============================================
# POSITION SIZING
# ============================================

def show_position_sizing():
    st.title("💰 Position Sizing Calculator")
    st.info("📊 Berechne die optimale Positionsgröße basierend auf deinem Risikomanagement")
    
    col1, col2 = st.columns(2)
    with col1:
        capital = st.number_input("💰 Kapital (€)", min_value=100, value=10000, step=100)
        risk_pct = st.slider("🎯 Risiko pro Trade (%)", min_value=0.1, max_value=5.0, value=1.0, step=0.1)
        entry_price = st.number_input("📈 Entry-Preis", min_value=0.01, value=100.0, step=0.01)
    with col2:
        stop_loss = st.number_input("🛑 Stop-Loss", min_value=0.01, value=95.0, step=0.01)
        position_size, position_value = calculate_position_size(capital, risk_pct, entry_price, stop_loss)
        st.markdown("### 📊 Ergebnis")
        st.metric("Positionsgröße (Einheiten)", f"{position_size:.2f}")
        st.metric("Positionswert (€)", f"€{position_value:,.2f}")
        st.metric("Maximales Risiko (€)", f"€{capital * (risk_pct/100):,.2f}")
    
    st.markdown("---")
    st.subheader("📊 Risiko-Visualisierung")
    risk_amount = capital * (risk_pct / 100)
    safe_capital = capital - risk_amount
    fig = go.Figure(data=[go.Pie(
        labels=['Sicheres Kapital', 'Risiko'],
        values=[safe_capital, risk_amount],
        hole=.3,
        marker_colors=['#00cc00', '#ff4444']
    )])
    fig.update_layout(title="Kapital-Verteilung", height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    with st.expander("💡 Position Sizing Tipps"):
        st.markdown("""
        ### 🎯 Risikomanagement-Regeln:
        1. **Nie mehr als 1-2% pro Trade riskieren**
        2. **Stop-Loss immer setzen**
        3. **Position-Größe an Volatilität anpassen**
        4. **Diversifikation beachten**
        5. **Emotionen ausschalten**
        
        ### 📊 Formel:
        ```
        Position Size = (Kapital × Risiko%) / (Entry - Stop Loss)
        ```
        """)

# ============================================
# CHART-ANALYSE
# ============================================

def show_chart_analysis():
    st.title("📈 Erweiterte Chart-Analyse")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        symbol = st.text_input("Symbol:", value="EURUSD=X")
    with col2:
        timeframe = st.selectbox("Zeitraum:", ["1mo", "3mo", "6mo", "1y", "2y"], index=3)
    with col3:
        chart_type = st.selectbox("Chart-Typ:", ["Kerzen", "Linie", "Bereich"])
    
    if st.button("🔍 Chart laden"):
        with st.spinner("Lade Chart..."):
            df, error = load_stock_data(symbol, timeframe)
            if error:
                st.error(f"❌ {error}")
                return
            
            fig = go.Figure()
            if chart_type == "Kerzen":
                fig.add_trace(go.Candlestick(
                    x=df.index, open=df['Open'], high=df['High'],
                    low=df['Low'], close=df['Close'], name='Candlestick'
                ))
            elif chart_type == "Linie":
                fig.add_trace(go.Scatter(
                    x=df.index, y=df['Close'], mode='lines',
                    name='Close', line=dict(color='blue', width=2)
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=df.index, y=df['Close'], fill='tozeroy',
                    name='Close', line=dict(color='blue')
                ))
            fig.update_layout(
                title=f"{symbol} - {timeframe}",
                xaxis_title="Datum", yaxis_title="Preis",
                height=600, xaxis_rangeslider_visible=False
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.subheader("📊 Volumen")
            fig_vol = go.Figure(data=[go.Bar(x=df.index, y=df['Volume'])])
            fig_vol.update_layout(height=200)
            st.plotly_chart(fig_vol, use_container_width=True)

# ============================================
# FIBONACCI & PIVOT POINTS
# ============================================

def show_fibonacci_pivot():
    st.title("🎯 Fibonacci Retracements & Pivot Points")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        symbol = st.text_input("Symbol:", value="EURUSD=X")
    with col2:
        period = st.selectbox("Zeitraum:", ["1mo", "3mo", "6mo", "1y"], index=2)
    
    if st.button("🔍 Berechnen"):
        with st.spinner("Berechne Fibonacci & Pivot Points..."):
            df, error = load_stock_data(symbol, period)
            if error:
                st.error(f"❌ {error}")
                return
            
            high = df['High'].max()
            low = df['Low'].min()
            diff = high - low
            
            fib_levels = {
                '0.0% (Low)': low,
                '23.6%': low + (diff * 0.236),
                '38.2%': low + (diff * 0.382),
                '50.0%': low + (diff * 0.500),
                '61.8%': low + (diff * 0.618),
                '78.6%': low + (diff * 0.786),
                '100.0% (High)': high
            }
            
            last_high = df['High'].iloc[-1]
            last_low = df['Low'].iloc[-1]
            last_close = df['Close'].iloc[-1]
            pivot = (last_high + last_low + last_close) / 3
            
            pivot_levels = {
                'R3': pivot + 2 * (last_high - last_low),
                'R2': pivot + (last_high - last_low),
                'R1': 2 * pivot - last_low,
                'Pivot': pivot,
                'S1': 2 * pivot - last_high,
                'S2': pivot - (last_high - last_low),
                'S3': pivot - 2 * (last_high - last_low)
            }
            
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("📊 Fibonacci Retracements")
                fib_df = pd.DataFrame(list(fib_levels.items()), columns=['Level', 'Preis'])
                fib_df['Preis'] = fib_df['Preis'].apply(lambda x: f"${x:.4f}")
                st.dataframe(fib_df, use_container_width=True, hide_index=True)
            with col2:
                st.subheader("🎯 Pivot Points")
                pivot_df = pd.DataFrame(list(pivot_levels.items()), columns=['Level', 'Preis'])
                pivot_df['Preis'] = pivot_df['Preis'].apply(lambda x: f"${x:.4f}")
                st.dataframe(pivot_df, use_container_width=True, hide_index=True)
            
            st.subheader("📈 Chart mit Fibonacci & Pivot Levels")
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=df.index, open=df['Open'], high=df['High'],
                low=df['Low'], close=df['Close'], name='Price'
            ))
            colors = ['red', 'orange', 'yellow', 'green', 'blue', 'purple', 'red']
            for i, (level, price) in enumerate(fib_levels.items()):
                fig.add_hline(
                    y=price, line_dash="dash", line_color=colors[i],
                    annotation_text=level, annotation_position="right"
                )
            fig.update_layout(
                title=f"{symbol} - Fibonacci Retracements",
                height=600, xaxis_rangeslider_visible=False
            )
            st.plotly_chart(fig, use_container_width=True)

# ============================================
# KORRELATIONS-HEATMAP
# ============================================

def show_correlation_heatmap():
    st.title("🔥 Korrelations-Heatmap")
    st.info("📊 Analysiere Korrelationen zwischen verschiedenen Assets")
    
    default_symbols = ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "^GSPC", "GC=F"]
    symbols = st.multiselect(
        "Wähle Symbole:",
        ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "AUDUSD=X", "^GSPC", "^DJI", "GC=F", "CL=F", "BTC-USD", "ETH-USD"],
        default=default_symbols
    )
    timeframe = st.selectbox("Zeitraum:", ["1mo", "3mo", "6mo", "1y", "2y"], index=3)
    
    if st.button("🔍 Heatmap erstellen"):
        if len(symbols) < 2:
            st.warning("⚠️ Wähle mindestens 2 Symbole!")
        else:
            with st.spinner("Lade Daten und berechne Korrelationen..."):
                try:
                    data = {}
                    for symbol in symbols:
                        ticker = yf.Ticker(symbol)
                        df = ticker.history(period=timeframe)
                        if not df.empty:
                            data[symbol] = df['Close']
                    
                    df_combined = pd.DataFrame(data)
                    corr_matrix = df_combined.corr()
                    
                    fig = px.imshow(
                        corr_matrix, text_auto='.2f',
                        color_continuous_scale='RdYlGn', aspect="auto",
                        title="Korrelations-Heatmap", labels=dict(color="Korrelation")
                    )
                    fig.update_layout(height=600)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    st.markdown("---")
                    st.markdown("### 📊 Interpretation:")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.success("**🟢 Grün (+1.0)**\nPerfekte positive Korrelation\nAssets bewegen sich zusammen")
                    with col2:
                        st.warning("**🟡 Gelb (0.0)**\nKeine Korrelation\nAssets sind unabhängig")
                    with col3:
                        st.error("**🔴 Rot (-1.0)**\nPerfekte negative Korrelation\nAssets bewegen sich entgegengesetzt")
                    
                    st.markdown("---")
                    st.subheader("🔝 Top Korrelationen")
                    corr_pairs = []
                    for i in range(len(corr_matrix.columns)):
                        for j in range(i+1, len(corr_matrix.columns)):
                            corr_pairs.append({
                                'Paar': f"{corr_matrix.columns[i]} - {corr_matrix.columns[j]}",
                                'Korrelation': corr_matrix.iloc[i, j]
                            })
                    corr_df = pd.DataFrame(corr_pairs)
                    corr_df = corr_df.sort_values('Korrelation', ascending=False)
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**📈 Stärkste positive Korrelationen:**")
                        st.dataframe(corr_df.head(5), hide_index=True)
                    with col2:
                        st.markdown("**📉 Stärkste negative Korrelationen:**")
                        st.dataframe(corr_df.tail(5), hide_index=True)
                except Exception as e:
                    st.error(f"❌ Fehler: {e}")

# ============================================
# SAISONALITÄT
# ============================================

def show_seasonality():
    st.title("📅 Saisonalitäts-Analyse")
    st.info("📊 Analysiere saisonale Muster und beste/schlechteste Monate")
    
    symbol = st.text_input("Symbol:", value="EURUSD=X")
    
    if st.button("🔍 Analysieren"):
        with st.spinner("Analysiere Saisonalität..."):
            try:
                ticker = yf.Ticker(symbol)
                df = ticker.history(period="5y")
                if df.empty:
                    st.error("❌ Keine Daten gefunden!")
                    return
                
                df['Month'] = df.index.month
                df['Year'] = df.index.year
                df['MonthName'] = df.index.strftime('%b')
                df['Returns'] = df['Close'].pct_change() * 100
                monthly_returns = df.groupby('Month')['Returns'].mean()
                months = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez']
                
                fig = go.Figure(data=[go.Bar(
                    x=months, y=monthly_returns.values,
                    marker_color=['green' if x > 0 else 'red' for x in monthly_returns.values]
                )])
                fig.update_layout(
                    title=f"Durchschnittliche monatliche Performance - {symbol}",
                    xaxis_title="Monat", yaxis_title="Durchschnittliche Returns (%)", height=500
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.markdown("---")
                col1, col2, col3, col4 = st.columns(4)
                best_month_idx = monthly_returns.idxmax()
                worst_month_idx = monthly_returns.idxmin()
                with col1:
                    st.success(f"📈 **Bester Monat**\n\n{months[best_month_idx-1]}\n\n+{monthly_returns.max():.2f}%")
                with col2:
                    st.error(f"📉 **Schlechtester Monat**\n\n{months[worst_month_idx-1]}\n\n{monthly_returns.min():.2f}%")
                with col3:
                    positive_months = len(monthly_returns[monthly_returns > 0])
                    st.info(f"✅ **Positive Monate**\n\n{positive_months}/12")
                with col4:
                    avg_return = monthly_returns.mean()
                    st.metric("📊 Durchschnitt", f"{avg_return:.2f}%")
                
                st.markdown("---")
                st.subheader("📊 Performance nach Jahren")
                yearly_returns = df.groupby('Year')['Returns'].sum()
                fig_yearly = go.Figure(data=[go.Bar(
                    x=yearly_returns.index, y=yearly_returns.values,
                    marker_color=['green' if x > 0 else 'red' for x in yearly_returns.values]
                )])
                fig_yearly.update_layout(
                    title="Jährliche Performance",
                    xaxis_title="Jahr", yaxis_title="Returns (%)", height=400
                )
                st.plotly_chart(fig_yearly, use_container_width=True)
            except Exception as e:
                st.error(f"❌ Fehler: {e}")

# ============================================
# STABILITÄTS-SCORE
# ============================================

def show_stability_score():
    st.title("🎯 Stabilitäts-Score")
    st.info("📊 Bewerte die Stabilität und Volatilität eines Assets")
    
    symbol = st.text_input("Symbol:", value="EURUSD=X")
    
    if st.button("🔍 Analysieren"):
        with st.spinner("Berechne Stabilitäts-Score..."):
            try:
                df, error = load_stock_data(symbol, "1y")
                if error:
                    st.error(f"❌ {error}")
                    return
                
                returns = df['Close'].pct_change().dropna()
                volatility = returns.std() * np.sqrt(252) * 100
                sharpe = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() != 0 else 0
                cumulative = (1 + returns).cumprod()
                running_max = cumulative.expanding().max()
                drawdown = (cumulative - running_max) / running_max
                max_drawdown = drawdown.min() * 100
                positive_days = (returns > 0).sum() / len(returns) * 100
                
                volatility_score = max(0, 100 - (volatility * 2))
                drawdown_score = max(0, 100 + max_drawdown)
                sharpe_score = min(100, max(0, sharpe * 20 + 50))
                positive_score = positive_days
                stability_score = (volatility_score + drawdown_score + sharpe_score + positive_score) / 4
                
                st.markdown("---")
                col1, col2, col3 = st.columns([1, 2, 1])
                with col2:
                    fig_gauge = go.Figure(go.Indicator(
                        mode="gauge+number",
                        value=stability_score,
                        domain={'x': [0, 1], 'y': [0, 1]},
                        title={'text': "Stabilitäts-Score"},
                        gauge={
                            'axis': {'range': [None, 100]},
                            'bar': {'color': "darkblue"},
                            'steps': [
                                {'range': [0, 33], 'color': "red"},
                                {'range': [33, 66], 'color': "yellow"},
                                {'range': [66, 100], 'color': "green"}
                            ],
                            'threshold': {
                                'line': {'color': "black", 'width': 4},
                                'thickness': 0.75,
                                'value': stability_score
                            }
                        }
                    ))
                    fig_gauge.update_layout(height=300)
                    st.plotly_chart(fig_gauge, use_container_width=True)
                    if stability_score >= 75:
                        st.success("✅ **Sehr stabil** - Geringes Risiko")
                    elif stability_score >= 50:
                        st.warning("⚠️ **Moderat stabil** - Mittleres Risiko")
                    else:
                        st.error("❌ **Instabil** - Hohes Risiko")
                
                st.markdown("---")
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("📊 Volatilität", f"{volatility:.2f}%")
                    st.progress(min(100, int(volatility_score)))
                with col2:
                    st.metric("📉 Max Drawdown", f"{max_drawdown:.2f}%")
                    st.progress(int(drawdown_score))
                with col3:
                    st.metric("📈 Sharpe Ratio", f"{sharpe:.2f}")
                    st.progress(int(sharpe_score))
                with col4:
                    st.metric("✅ Positive Tage", f"{positive_days:.1f}%")
                    st.progress(int(positive_score))
                
                st.markdown("---")
                st.subheader("📉 Drawdown-Verlauf")
                fig_dd = go.Figure()
                fig_dd.add_trace(go.Scatter(
                    x=drawdown.index, y=drawdown.values * 100,
                    fill='tozeroy', name='Drawdown', line=dict(color='red')
                ))
                fig_dd.update_layout(
                    title="Drawdown über Zeit",
                    xaxis_title="Datum", yaxis_title="Drawdown (%)", height=400
                )
                st.plotly_chart(fig_dd, use_container_width=True)
            except Exception as e:
                st.error(f"❌ Fehler: {e}")

# ============================================
# LEAD-LAG ANALYSE
# ============================================

def show_lead_lag_analysis():
    st.title("🔗 Lead-Lag Analyse")
    st.info("📊 Finde heraus, welches Asset anderen vorausläuft")
    
    col1, col2 = st.columns(2)
    with col1:
        symbol1 = st.text_input("Asset 1:", value="EURUSD=X")
    with col2:
        symbol2 = st.text_input("Asset 2:", value="GBPUSD=X")
    timeframe = st.selectbox("Zeitraum:", ["1mo", "3mo", "6mo", "1y"], index=2)
    
    if st.button("🔍 Analysieren"):
        with st.spinner("Analysiere Lead-Lag Beziehung..."):
            try:
                ticker1 = yf.Ticker(symbol1)
                ticker2 = yf.Ticker(symbol2)
                df1 = ticker1.history(period=timeframe)
                df2 = ticker2.history(period=timeframe)
                
                if df1.empty or df2.empty:
                    st.error("❌ Keine Daten gefunden!")
                    return
                
                df_combined = pd.DataFrame({
                    symbol1: df1['Close'],
                    symbol2: df2['Close']
                }).dropna()
                
                returns1 = df_combined[symbol1].pct_change().dropna()
                returns2 = df_combined[symbol2].pct_change().dropna()
                
                max_lag = 10
                correlations = []
                for lag in range(-max_lag, max_lag + 1):
                    if lag < 0:
                        corr = returns1.iloc[:lag].corr(returns2.iloc[-lag:])
                    elif lag > 0:
                        corr = returns1.iloc[lag:].corr(returns2.iloc[:-lag])
                    else:
                        corr = returns1.corr(returns2)
                    correlations.append({'Lag': lag, 'Correlation': corr})
                
                corr_df = pd.DataFrame(correlations)
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=corr_df['Lag'], y=corr_df['Correlation'],
                    marker_color=['green' if x > 0 else 'red' for x in corr_df['Correlation']]
                ))
                fig.update_layout(
                    title="Cross-Correlation bei verschiedenen Lags",
                    xaxis_title="Lag (Tage)", yaxis_title="Korrelation", height=500
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.markdown("---")
                max_corr_idx = corr_df['Correlation'].abs().idxmax()
                best_lag = corr_df.loc[max_corr_idx, 'Lag']
                best_corr = corr_df.loc[max_corr_idx, 'Correlation']
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("🎯 Bester Lag", f"{int(best_lag)} Tage")
                with col2:
                    st.metric("📊 Korrelation", f"{best_corr:.3f}")
                with col3:
                    if best_lag < 0:
                        st.success(f"📈 **{symbol1}** läuft voraus")
                    elif best_lag > 0:
                        st.success(f"📈 **{symbol2}** läuft voraus")
                    else:
                        st.info("🔄 **Synchron**")
                
                st.markdown("---")
                st.subheader("📊 Preis-Vergleich (normalisiert)")
                norm1 = (df_combined[symbol1] / df_combined[symbol1].iloc[0]) * 100
                norm2 = (df_combined[symbol2] / df_combined[symbol2].iloc[0]) * 100
                fig_compare = go.Figure()
                fig_compare.add_trace(go.Scatter(x=norm1.index, y=norm1.values, name=symbol1, line=dict(color='blue')))
                fig_compare.add_trace(go.Scatter(x=norm2.index, y=norm2.values, name=symbol2, line=dict(color='red')))
                fig_compare.update_layout(
                    title="Normalisierte Preisentwicklung",
                    xaxis_title="Datum", yaxis_title="Normalisierter Preis (Basis = 100)", height=400
                )
                st.plotly_chart(fig_compare, use_container_width=True)
            except Exception as e:
                st.error(f"❌ Fehler: {e}")

# ============================================
# BACKTEST
# ============================================

def show_backtest():
    st.title("🎯 Backtest")
    st.info("📊 Teste deine Trading-Strategie mit historischen Daten")
    
    col1, col2 = st.columns(2)
    with col1:
        symbol = st.text_input("Symbol:", value="EURUSD=X")
        initial_capital = st.number_input("Startkapital (€):", min_value=1000, value=10000, step=1000)
    with col2:
        strategy = st.selectbox("Strategie:", ["SMA Crossover", "RSI Oversold/Overbought", "MACD"])
        period = st.selectbox("Zeitraum:", ["6mo", "1y", "2y", "5y"], index=1)
    
    if st.button("🚀 Backtest starten"):
        with st.spinner("Führe Backtest durch..."):
            try:
                df, error = load_stock_data(symbol, period)
                if error:
                    st.error(f"❌ {error}")
                    return
                
                df = calculate_indicators(df)
                
                if strategy == "SMA Crossover":
                    df['Signal'] = 0
                    df.loc[df['SMA_20'] > df['SMA_50'], 'Signal'] = 1
                    df.loc[df['SMA_20'] < df['SMA_50'], 'Signal'] = -1
                elif strategy == "RSI Oversold/Overbought":
                    df['Signal'] = 0
                    df.loc[df['RSI'] < 30, 'Signal'] = 1
                    df.loc[df['RSI'] > 70, 'Signal'] = -1
                else:
                    df['Signal'] = 0
                    df.loc[df['MACD'] > df['Signal'], 'Signal'] = 1
                    df.loc[df['MACD'] < df['Signal'], 'Signal'] = -1
                
                df['Position'] = df['Signal'].shift(1)
                df['Strategy_Returns'] = df['Position'] * df['Close'].pct_change()
                df['Buy_Hold_Returns'] = df['Close'].pct_change()
                df['Strategy_Cumulative'] = (1 + df['Strategy_Returns']).cumprod()
                df['Buy_Hold_Cumulative'] = (1 + df['Buy_Hold_Returns']).cumprod()
                
                strategy_value = initial_capital * df['Strategy_Cumulative'].iloc[-1]
                buy_hold_value = initial_capital * df['Buy_Hold_Cumulative'].iloc[-1]
                strategy_return = ((strategy_value - initial_capital) / initial_capital) * 100
                buy_hold_return = ((buy_hold_value - initial_capital) / initial_capital) * 100
                
                st.markdown("---")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("💰 Strategie", f"€{strategy_value:,.2f}", f"{strategy_return:+.2f}%")
                with col2:
                    st.metric("📊 Buy & Hold", f"€{buy_hold_value:,.2f}", f"{buy_hold_return:+.2f}%")
                with col3:
                    diff = strategy_return - buy_hold_return
                    st.metric("🎯 Differenz", f"{diff:+.2f}%", "Outperformance" if diff > 0 else "Underperformance")
                
                st.markdown("---")
                st.subheader("📈 Performance-Vergleich")
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df.index, y=df['Strategy_Cumulative'] * initial_capital,
                    name='Strategie', line=dict(color='blue', width=2)
                ))
                fig.add_trace(go.Scatter(
                    x=df.index, y=df['Buy_Hold_Cumulative'] * initial_capital,
                    name='Buy & Hold', line=dict(color='gray', width=2, dash='dash')
                ))
                fig.update_layout(
                    title=f"Backtest: {strategy}",
                    xaxis_title="Datum", yaxis_title="Portfolio-Wert (€)", height=500
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.markdown("---")
                st.subheader("📊 Statistiken")
                col1, col2, col3, col4 = st.columns(4)
                trades = df['Signal'].diff().abs().sum() / 2
                with col1:
                    st.metric("📝 Trades", f"{int(trades)}")
                with col2:
                    sharpe = (df['Strategy_Returns'].mean() / df['Strategy_Returns'].std()) * np.sqrt(252)
                    st.metric("📊 Sharpe Ratio", f"{sharpe:.2f}")
                with col3:
                    cumulative = df['Strategy_Cumulative']
                    running_max = cumulative.expanding().max()
                    drawdown = ((cumulative - running_max) / running_max).min() * 100
                    st.metric("📉 Max Drawdown", f"{drawdown:.2f}%")
                with col4:
                    winning_days = (df['Strategy_Returns'] > 0).sum()
                    total_days = len(df['Strategy_Returns'].dropna())
                    win_rate = (winning_days / total_days) * 100 if total_days > 0 else 0
                    st.metric("🎯 Win Rate", f"{win_rate:.1f}%")
            except Exception as e:
                st.error(f"❌ Fehler: {e}")
# ============================================
# WIRTSCHAFTSKALENDER
# ============================================

def show_economic_calendar():
    st.title("📰 Wirtschaftskalender")
    st.info("📅 Wichtige Wirtschaftsereignisse (Demo-Version)")
    
    events = [
        {"Datum": "2026-02-28", "Zeit": "14:30", "Event": "US GDP",                  "Wichtigkeit": "🔴 Hoch",    "Währung": "USD"},
        {"Datum": "2026-03-01", "Zeit": "10:00", "Event": "EZB Zinsentscheidung",     "Wichtigkeit": "🔴 Hoch",    "Währung": "EUR"},
        {"Datum": "2026-03-02", "Zeit": "14:30", "Event": "NFP (Non-Farm Payrolls)",  "Wichtigkeit": "🔴 Hoch",    "Währung": "USD"},
        {"Datum": "2026-03-03", "Zeit": "09:55", "Event": "Deutschland PMI",          "Wichtigkeit": "🟡 Mittel",  "Währung": "EUR"},
        {"Datum": "2026-03-04", "Zeit": "14:30", "Event": "US Arbeitslosenquote",     "Wichtigkeit": "🟡 Mittel",  "Währung": "USD"},
        {"Datum": "2026-03-05", "Zeit": "08:00", "Event": "UK Einzelhandelsumsätze", "Wichtigkeit": "🟢 Niedrig", "Währung": "GBP"},
    ]
    
    df_events = pd.DataFrame(events)
    
    col1, col2 = st.columns(2)
    with col1:
        currency_filter = st.multiselect(
            "Währung filtern:",
            ["USD", "EUR", "GBP", "JPY"],
            default=["USD", "EUR"]
        )
    with col2:
        importance_filter = st.multiselect(
            "Wichtigkeit:",
            ["🔴 Hoch", "🟡 Mittel", "🟢 Niedrig"],
            default=["🔴 Hoch", "🟡 Mittel"]
        )
    
    filtered_df = df_events[
        (df_events['Währung'].isin(currency_filter)) &
        (df_events['Wichtigkeit'].isin(importance_filter))
    ]
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)
    st.markdown("---")
    st.warning("⚠️ **Hinweis:** Dies ist eine Demo-Version. Für echte Wirtschaftsdaten nutze APIs wie Forex Factory oder Investing.com")

# ============================================
# PDF REPORT
# ============================================

def show_pdf_report():
    st.title("📄 PDF Report Generator")
    st.info("📊 Erstelle einen Trading-Report (Demo)")
    
    col1, col2 = st.columns(2)
    with col1:
        report_type = st.selectbox(
            "Report-Typ:",
            ["Monats-Report", "Quartals-Report", "Jahres-Report", "Custom"]
        )
    with col2:
        include_charts = st.checkbox("Charts einbinden", value=True)
        include_stats  = st.checkbox("Statistiken einbinden", value=True)
    
    if st.button("📄 Report erstellen"):
        with st.spinner("Erstelle Report..."):
            st.success("✅ Report erstellt!")
            st.markdown("---")
            st.subheader("📋 Report-Vorschau")
            st.markdown(f"""
            ### {report_type} - {datetime.now().strftime('%B %Y')}
            
            **Trader:** {st.session_state['username']}
            
            #### 📊 Zusammenfassung:
            - **Trades gesamt:** 42
            - **Gewinn-Trades:** 28 (66.7%)
            - **Verlust-Trades:** 14 (33.3%)
            - **Gesamt P/L:** €2,450.00
            - **Durchschnitt pro Trade:** €58.33
            
            #### 🎯 Performance:
            - **Bester Trade:** €450.00
            - **Schlechtester Trade:** -€180.00
            - **Sharpe Ratio:** 1.85
            - **Max Drawdown:** -8.5%
            
            #### 📈 Meistgehandelte Assets:
            1. EUR/USD (15 Trades)
            2. Gold (12 Trades)
            3. S&P 500 (8 Trades)
            """)
            st.download_button(
                label="📥 PDF herunterladen",
                data="Demo PDF Content",
                file_name=f"trading_report_{datetime.now().strftime('%Y%m%d')}.pdf",
                mime="application/pdf"
            )
    
    st.markdown("---")
    st.warning("⚠️ **Hinweis:** Für echte PDF-Generierung nutze Libraries wie `reportlab` oder `fpdf`")

# ============================================
# TRADING JOURNAL
# ============================================

def show_trading_journal():
    if JOURNAL_AVAILABLE:
        show_journal_module()
    else:
        st.title("📓 Trading Journal")
        st.warning("⚠️ Trading Journal Modul nicht gefunden.")
        st.info("💡 Erstelle eine Datei `trading_journal.py` mit der Funktion `show_trading_journal()`")

# ============================================
# COMMUNITY
# ============================================

def show_community():
    if COMMUNITY_AVAILABLE:
        show_community_module()
    else:
        st.title("👥 Community")
        st.warning("⚠️ Community Modul nicht gefunden.")
        st.info("💡 Erstelle eine Datei `community.py` mit der Funktion `show_community()`")

# ============================================
# EINSTELLUNGEN
# ============================================

def show_settings():
    st.title("⚙️ Einstellungen")
    
    user_info = get_user_info(st.session_state['user_id'])
    
    if user_info:
        st.subheader("👤 Profil-Informationen")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Username:** {user_info['username']}")
            st.write(f"**Email:** {user_info['email']}")
        with col2:
            st.write(f"**Mitglied seit:** {user_info['created_at'][:10]}")
        
        st.markdown("---")
        st.subheader("🎨 App-Einstellungen")
        
        theme         = st.selectbox("Theme:", ["Hell", "Dunkel", "Auto"])
        language      = st.selectbox("Sprache:", ["Deutsch", "English"])
        notifications = st.checkbox("Benachrichtigungen aktivieren", value=True)
        
        if st.button("💾 Speichern"):
            st.success("✅ Einstellungen gespeichert!")

# ============================================
# MAIN ENTRY POINT
# ============================================

if __name__ == "__main__":
    main()




