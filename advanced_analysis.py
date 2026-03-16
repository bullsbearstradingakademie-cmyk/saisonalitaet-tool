import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from scipy import stats
import seaborn as sns
import matplotlib.pyplot as plt
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# ============================================
# KORRELATIONS-HEATMAP
# ============================================

def show_correlation_heatmap():
    """Zeige Korrelations-Heatmap zwischen Assets"""
    
    st.title("🔥 Korrelations-Heatmap")
    
    st.info("""
    **Korrelations-Analyse** zeigt Beziehungen zwischen verschiedenen Assets.
    
    - **+1.0:** Perfekte positive Korrelation
    - **0.0:** Keine Korrelation
    - **-1.0:** Perfekte negative Korrelation
    """)
    
    # Asset-Auswahl
    default_assets = ["EURUSD=X", "GC=F", "BTC-USD", "^GSPC", "CL=F"]
    
    assets = st.multiselect(
        "Assets auswählen (min. 2):",
        ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "GC=F", "SI=F", "BTC-USD", "ETH-USD", 
         "^GSPC", "^DJI", "^IXIC", "CL=F", "NG=F"],
        default=default_assets,
        help="Wähle mindestens 2 Assets für die Korrelations-Analyse"
    )
    
    period = st.selectbox(
        "Zeitraum:",
        ["1mo", "3mo", "6mo", "1y", "2y"],
        index=2
    )
    
    if len(assets) < 2:
        st.warning("⚠️ Bitte wähle mindestens 2 Assets!")
        return
    
    if st.button("📊 Korrelation berechnen", type="primary"):
        
        with st.spinner("Lade Daten und berechne Korrelationen..."):
            
            # Lade Daten für alle Assets
            data = {}
            failed_assets = []
            
            for asset in assets:
                try:
                    df = yf.Ticker(asset).history(period=period)
                    if not df.empty:
                        data[asset] = df['Close']
                    else:
                        failed_assets.append(asset)
                except:
                    failed_assets.append(asset)
            
            if failed_assets:
                st.warning(f"⚠️ Folgende Assets konnten nicht geladen werden: {', '.join(failed_assets)}")
            
            if len(data) < 2:
                st.error("❌ Nicht genügend Daten verfügbar!")
                return
            
            # Erstelle DataFrame
            df_combined = pd.DataFrame(data)
            
            # Berechne Returns
            returns = df_combined.pct_change().dropna()
            
            # Korrelations-Matrix
            corr_matrix = returns.corr()
            
            st.success("✅ Korrelation berechnet!")
            
            # Visualisierung mit Plotly
            st.markdown("### 🔥 Korrelations-Heatmap")
            
            fig = go.Figure(data=go.Heatmap(
                z=corr_matrix.values,
                x=corr_matrix.columns,
                y=corr_matrix.columns,
                colorscale='RdYlGn',
                zmid=0,
                text=corr_matrix.values.round(2),
                texttemplate='%{text}',
                textfont={"size": 12},
                colorbar=dict(title="Korrelation")
            ))
            
            fig.update_layout(
                title="Asset Korrelations-Matrix",
                height=600,
                xaxis_title="Assets",
                yaxis_title="Assets"
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Statistiken
            st.markdown("---")
            st.markdown("### 📊 Korrelations-Statistiken")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 🟢 Stärkste positive Korrelationen")
                
                # Finde stärkste Korrelationen
                corr_pairs = []
                for i in range(len(corr_matrix.columns)):
                    for j in range(i+1, len(corr_matrix.columns)):
                        corr_pairs.append({
                            'Asset 1': corr_matrix.columns[i],
                            'Asset 2': corr_matrix.columns[j],
                            'Korrelation': corr_matrix.iloc[i, j]
                        })
                
                df_pairs = pd.DataFrame(corr_pairs)
                df_positive = df_pairs.nlargest(5, 'Korrelation')
                
                st.dataframe(
                    df_positive.style.format({'Korrelation': '{:.3f}'}),
                    use_container_width=True,
                    hide_index=True
                )
            
            with col2:
                st.markdown("#### 🔴 Stärkste negative Korrelationen")
                
                df_negative = df_pairs.nsmallest(5, 'Korrelation')
                
                st.dataframe(
                    df_negative.style.format({'Korrelation': '{:.3f}'}),
                    use_container_width=True,
                    hide_index=True
                )
            
            # Preis-Vergleich
            st.markdown("---")
            st.markdown("### 📈 Preis-Entwicklung (normalisiert)")
            
            # Normalisiere Preise auf 100
            df_normalized = (df_combined / df_combined.iloc[0]) * 100
            
            fig_prices = go.Figure()
            
            for col in df_normalized.columns:
                fig_prices.add_trace(go.Scatter(
                    x=df_normalized.index,
                    y=df_normalized[col],
                    name=col,
                    mode='lines'
                ))
            
            fig_prices.update_layout(
                title="Normalisierte Preis-Entwicklung (Basis = 100)",
                yaxis_title="Index (100 = Start)",
                xaxis_title="Datum",
                height=500,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig_prices, use_container_width=True)

# ============================================
# SAISONALITÄT
# ============================================

def show_seasonality():
    """Zeige Saisonalitäts-Analyse"""
    
    st.title("📅 Saisonalitäts-Analyse")
    
    st.info("""
    **Saisonalität** zeigt wiederkehrende Muster zu bestimmten Zeiten.
    
    Analysiere:
    - Monatliche Performance
    - Wochentags-Muster
    - Quartals-Trends
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        symbol = st.text_input("Symbol:", value="^GSPC")
    
    with col2:
        years = st.slider("Anzahl Jahre:", min_value=1, max_value=10, value=5)
    
    if st.button("📊 Saisonalität analysieren", type="primary"):
        
        with st.spinner("Analysiere Saisonalität..."):
            
            # Lade Daten
            df = yf.Ticker(symbol).history(period=f"{years}y")
            
            if df.empty:
                st.error("❌ Keine Daten verfügbar!")
                return
            
            # Berechne Returns
            df['Returns'] = df['Close'].pct_change() * 100
            
            # Extrahiere Zeitkomponenten
            df['Month'] = df.index.month
            df['Weekday'] = df.index.dayofweek
            df['Quarter'] = df.index.quarter
            df['Year'] = df.index.year
            
            st.success("✅ Analyse abgeschlossen!")
            
            # Monatliche Performance
            st.markdown("### 📅 Monatliche Performance")
            
            monthly_returns = df.groupby('Month')['Returns'].agg(['mean', 'std', 'count'])
            monthly_returns.index = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 
                                    'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez']
            
            fig_monthly = go.Figure()
            
            fig_monthly.add_trace(go.Bar(
                x=monthly_returns.index,
                y=monthly_returns['mean'],
                name='Ø Return',
                marker_color=['green' if x > 0 else 'red' for x in monthly_returns['mean']],
                text=monthly_returns['mean'].round(2),
                textposition='outside'
            ))
            
            fig_monthly.update_layout(
                title="Durchschnittliche monatliche Returns",
                yaxis_title="Return (%)",
                height=400
            )
            
            st.plotly_chart(fig_monthly, use_container_width=True)
            
            # Wochentags-Performance
            st.markdown("### 📆 Wochentags-Performance")
            
            weekday_returns = df.groupby('Weekday')['Returns'].agg(['mean', 'std', 'count'])
            weekday_returns.index = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']
            
            fig_weekday = go.Figure()
            
            fig_weekday.add_trace(go.Bar(
                x=weekday_returns.index,
                y=weekday_returns['mean'],
                name='Ø Return',
                marker_color=['green' if x > 0 else 'red' for x in weekday_returns['mean']],
                text=weekday_returns['mean'].round(2),
                textposition='outside'
            ))
            
            fig_weekday.update_layout(
                title="Durchschnittliche Wochentags-Returns",
                yaxis_title="Return (%)",
                height=400
            )
            
            st.plotly_chart(fig_weekday, use_container_width=True)
            
            # Quartals-Performance
            st.markdown("### 📊 Quartals-Performance")
            
            quarterly_returns = df.groupby('Quarter')['Returns'].agg(['mean', 'std', 'count'])
            quarterly_returns.index = ['Q1', 'Q2', 'Q3', 'Q4']
            
            col1, col2, col3, col4 = st.columns(4)
            
            for i, (col, quarter) in enumerate(zip([col1, col2, col3, col4], quarterly_returns.index)):
                with col:
                    st.metric(
                        quarter,
                        f"{quarterly_returns.loc[quarter, 'mean']:.2f}%",
                        f"σ: {quarterly_returns.loc[quarter, 'std']:.2f}%"
                    )
            
            # Heatmap: Jahr vs. Monat
            st.markdown("---")
            st.markdown("### 🔥 Performance Heatmap (Jahr × Monat)")
            
            pivot_data = df.pivot_table(
                values='Returns',
                index='Year',
                columns='Month',
                aggfunc='sum'
            )
            
            fig_heatmap = go.Figure(data=go.Heatmap(
                z=pivot_data.values,
                x=['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'],
                y=pivot_data.index,
                colorscale='RdYlGn',
                zmid=0,
                text=pivot_data.values.round(1),
                texttemplate='%{text}%',
                textfont={"size": 10},
                colorbar=dict(title="Return (%)")
            ))
            
            fig_heatmap.update_layout(
                title="Monatliche Returns pro Jahr",
                height=400,
                xaxis_title="Monat",
                yaxis_title="Jahr"
            )
            
            st.plotly_chart(fig_heatmap, use_container_width=True)
            
            # Beste/Schlechteste Monate
            st.markdown("---")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 🟢 Beste Monate")
                best_months = monthly_returns.nlargest(3, 'mean')
                for month, row in best_months.iterrows():
                    st.success(f"**{month}:** +{row['mean']:.2f}% (σ: {row['std']:.2f}%)")
            
            with col2:
                st.markdown("### 🔴 Schlechteste Monate")
                worst_months = monthly_returns.nsmallest(3, 'mean')
                for month, row in worst_months.iterrows():
                    st.error(f"**{month}:** {row['mean']:.2f}% (σ: {row['std']:.2f}%)")

# ============================================
# STABILITÄTSSCORE
# ============================================

def show_stability_score():
    """Berechne Stabilitätsscore eines Assets"""
    
    st.title("🎯 Stabilitäts-Score")
    
    st.info("""
    **Stabilitäts-Score** bewertet die Qualität eines Assets anhand mehrerer Faktoren:
    
    - Volatilität
    - Sharpe Ratio
    - Maximum Drawdown
    - Win-Rate
    - Konsistenz
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        symbol = st.text_input("Symbol:", value="^GSPC")
    
    with col2:
        period = st.selectbox("Zeitraum:", ["1y", "2y", "3y", "5y"], index=1)
    
    if st.button("🧮 Score berechnen", type="primary"):
        
        with st.spinner("Berechne Stabilitäts-Score..."):
            
            # Lade Daten
            df = yf.Ticker(symbol).history(period=period)
            
            if df.empty:
                st.error("❌ Keine Daten verfügbar!")
                return
            
            # Berechne Returns
            df['Returns'] = df['Close'].pct_change()
            
            # 1. Volatilität (0-100, niedriger = besser)
            volatility = df['Returns'].std() * np.sqrt(252)
            volatility_score = max(0, 100 - (volatility * 100))
            
            # 2. Sharpe Ratio (0-100)
            risk_free_rate = 0.02
            excess_returns = df['Returns'].mean() * 252 - risk_free_rate
            sharpe_ratio = excess_returns / (df['Returns'].std() * np.sqrt(252))
            sharpe_score = min(100, max(0, (sharpe_ratio + 1) * 25))
            
            # 3. Maximum Drawdown (0-100, niedriger DD = besser)
            cumulative = (1 + df['Returns']).cumprod()
            running_max = cumulative.expanding().max()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = abs(drawdown.min())
            drawdown_score = max(0, 100 - (max_drawdown * 200))
            
            # 4. Win-Rate (0-100)
            positive_days = (df['Returns'] > 0).sum()
            total_days = len(df['Returns'].dropna())
            win_rate = (positive_days / total_days) * 100
            win_rate_score = win_rate
            
            # 5. Konsistenz (0-100)
            monthly_returns = df['Returns'].resample('M').sum()
            positive_months = (monthly_returns > 0).sum()
            total_months = len(monthly_returns)
            consistency = (positive_months / total_months) * 100
            consistency_score = consistency
            
            # Gesamt-Score (gewichtet)
            weights = {
                'volatility': 0.25,
                'sharpe': 0.25,
                'drawdown': 0.20,
                'win_rate': 0.15,
                'consistency': 0.15
            }
            
            total_score = (
                volatility_score * weights['volatility'] +
                sharpe_score * weights['sharpe'] +
                drawdown_score * weights['drawdown'] +
                win_rate_score * weights['win_rate'] +
                consistency_score * weights['consistency']
            )
            
            st.success("✅ Score berechnet!")
            
            # Gesamt-Score
            st.markdown("---")
            
            # Score-Farbe
            if total_score >= 75:
                score_color = "🟢"
                rating = "Exzellent"
            elif total_score >= 60:
                score_color = "🟡"
                rating = "Gut"
            elif total_score >= 40:
                score_color = "🟠"
                rating = "Mittel"
            else:
                score_color = "🔴"
                rating = "Schwach"
            
            st.markdown(f"### {score_color} Gesamt-Score: {total_score:.1f}/100")
            st.markdown(f"**Rating:** {rating}")
            
            # Progress Bar
            st.progress(total_score / 100)
            
            st.markdown("---")
            
            # Einzelne Scores
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric(
                    "📉 Volatilität",
                    f"{volatility_score:.1f}/100",
                    f"{volatility*100:.1f}% p.a."
                )
            
            with col2:
                st.metric(
                    "⚡ Sharpe Ratio",
                    f"{sharpe_score:.1f}/100",
                    f"{sharpe_ratio:.2f}"
                )
            
            with col3:
                st.metric(
                    "📊 Drawdown",
                    f"{drawdown_score:.1f}/100",
                    f"{max_drawdown*100:.1f}%"
                )
            
            with col4:
                st.metric(
                    "🎯 Win-Rate",
                    f"{win_rate_score:.1f}/100",
                    f"{win_rate:.1f}%"
                )
            
            with col5:
                st.metric(
                    "📈 Konsistenz",
                    f"{consistency_score:.1f}/100",
                    f"{consistency:.1f}%"
                )
            
            # Radar Chart
            st.markdown("---")
            st.markdown("### 📊 Score-Übersicht")
            
            categories = ['Volatilität', 'Sharpe', 'Drawdown', 'Win-Rate', 'Konsistenz']
            scores = [volatility_score, sharpe_score, drawdown_score, win_rate_score, consistency_score]
            
            fig = go.Figure()
            
            fig.add_trace(go.Scatterpolar(
                r=scores + [scores[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name='Score'
            ))
            
            fig.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, 100]
                    )
                ),
                showlegend=False,
                height=500
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Empfehlungen
            st.markdown("---")
            st.markdown("### 💡 Empfehlungen")
            
            if volatility_score < 50:
                st.warning("⚠️ **Hohe Volatilität:** Dieses Asset ist sehr volatil. Reduziere die Positionsgröße!")
            
            if sharpe_score < 40:
                st.warning("⚠️ **Niedrige Sharpe Ratio:** Risk/Reward Verhältnis ist ungünstig.")
            
            if drawdown_score < 50:
                st.error("🔴 **Hoher Drawdown:** Große Verlustphasen möglich. Vorsicht!")
            
            if win_rate_score > 60:
                st.success("✅ **Gute Win-Rate:** Asset zeigt konsistente positive Tage.")
            
            if consistency_score > 60:
                st.success("✅ **Hohe Konsistenz:** Regelmäßige positive Monate.")

# ============================================
# LEAD-LAG ANALYSE
# ============================================

def show_lead_lag_analysis():
    """Lead-Lag Analyse zwischen zwei Assets"""
    
    st.title("🔗 Lead-Lag Analyse")
    
    st.info("""
    **Lead-Lag Analyse** zeigt, ob ein Asset einem anderen vorausläuft.
    
    Nützlich für:
    - Korrelations-Trading
    - Pairs-Trading
    - Market-Timing
    - Vorhersage von Bewegungen
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        symbol1 = st.text_input(
            "Asset 1 (Leader):",
            value="^GSPC",
            help="z.B. S&P 500"
        )
    
    with col2:
        symbol2 = st.text_input(
            "Asset 2 (Follower):",
            value="^DJI",
            help="z.B. Dow Jones"
        )
    
    col1, col2 = st.columns(2)
    
    with col1:
        period = st.selectbox(
            "Zeitraum:",
            ["1mo", "3mo", "6mo", "1y", "2y"],
            index=2
        )
    
    with col2:
        max_lag = st.slider(
            "Maximale Verzögerung (Tage):",
            min_value=1,
            max_value=30,
            value=10
        )
    
    if st.button("🔍 Analysieren", type="primary"):
        
        with st.spinner("Lade Daten und berechne Cross-Correlation..."):
            
            # Lade Daten
            try:
                df1 = yf.Ticker(symbol1).history(period=period)
                df2 = yf.Ticker(symbol2).history(period=period)
            except Exception as e:
                st.error(f"❌ Fehler beim Laden: {str(e)}")
                return
            
            if df1.empty or df2.empty:
                st.error("❌ Keine Daten verfügbar!")
                return
            
            # Berechne Returns
            returns1 = df1['Close'].pct_change().dropna()
            returns2 = df2['Close'].pct_change().dropna()
            
            # Align data
            combined = pd.DataFrame({
                'asset1': returns1,
                'asset2': returns2
            }).dropna()
            
            if len(combined) < max_lag * 2:
                st.error("❌ Nicht genügend Daten für die Analyse!")
                return
            
            # Berechne Cross-Correlation
            correlations = []
            lags = range(-max_lag, max_lag + 1)
            
            for lag in lags:
                if lag < 0:
                    # Asset 2 führt
                    corr = combined['asset1'].iloc[:lag].corr(combined['asset2'].iloc[-lag:])
                elif lag > 0:
                    # Asset 1 führt
                    corr = combined['asset1'].iloc[lag:].corr(combined['asset2'].iloc[:-lag])
                else:
                    # Keine Verzögerung
                    corr = combined['asset1'].corr(combined['asset2'])
                
                correlations.append(corr)
            
            # Finde optimalen Lag
            max_corr_idx = np.argmax(np.abs(correlations))
            optimal_lag = lags[max_corr_idx]
            max_correlation = correlations[max_corr_idx]
            
            # Ergebnisse
            st.success("✅ Analyse abgeschlossen!")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "🎯 Optimaler Lag",
                    f"{optimal_lag} Tage"
                )
            
            with col2:
                st.metric(
                    "📊 Max. Korrelation",
                    f"{max_correlation:.3f}"
                )
            
            with col3:
                if optimal_lag < 0:
                    leader = symbol2
                    st.metric("🔗 Leader", symbol2)
                elif optimal_lag > 0:
                    leader = symbol1
                    st.metric("🔗 Leader", symbol1)
                else:
                    leader = "Synchron"
                    st.metric("🔗 Beziehung", "Synchron")
            
            # Visualisierung
            st.markdown("---")
            st.markdown("### 📊 Cross-Correlation Analysis")
            
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=list(lags),
                y=correlations,
                mode='lines+markers',
                name='Cross-Correlation',
                line=dict(color='blue', width=2),
                marker=dict(size=8)
            ))
            
            # Markiere optimalen Lag
            fig.add_vline(
                x=optimal_lag,
                line_dash="dash",
                line_color="red",
                annotation_text=f"Optimal: {optimal_lag}d"
            )
            
            # Markiere 0-Lag
            fig.add_vline(
                x=0,
                line_dash="dot",
                line_color="gray",
                annotation_text="Synchron"
            )
            
            fig.update_layout(
                title="Cross-Correlation bei verschiedenen Lags",
                xaxis_title="Lag (Tage)",
                yaxis_title="Korrelation",
                height=500,
                hovermode='x'
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Interpretation
            st.markdown("---")
            st.markdown("### 💡 Interpretation")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                if abs(max_correlation) > 0.7:
                    st.success(f"""
                    **✅ Starke Korrelation gefunden!**
                    
                    - **Korrelation:** {max_correlation:.3f}
                    - **Lag:** {optimal_lag} Tage
                    - **Richtung:** {'Positiv' if max_correlation > 0 else 'Negativ'}
                    - **Leader:** {leader}
                    
                    Diese Assets zeigen eine starke Beziehung. 
                    {symbol1} bewegt sich typischerweise {abs(optimal_lag)} Tage 
                    {'vor' if optimal_lag > 0 else 'nach'} {symbol2}.
                    """)
                elif abs(max_correlation) > 0.4:
                    st.warning(f"""
                    **⚠️ Moderate Korrelation**
                    
                    - **Korrelation:** {max_correlation:.3f}
                    - **Lag:** {optimal_lag} Tage
                    
                    Es gibt eine moderate Beziehung, aber sie ist nicht sehr stark.
                    """)
                else:
                    st.info(f"""
                    **ℹ️ Schwache Korrelation**
                    
                    - **Korrelation:** {max_correlation:.3f}
                    - **Lag:** {optimal_lag} Tage
                    
                    Keine klare Lead-Lag Beziehung zwischen diesen Assets.
                    """)
                
                # Trading-Strategie
                if abs(max_correlation) > 0.6 and optimal_lag != 0:
                    st.markdown("---")
                    st.markdown("#### 🎯 Mögliche Trading-Strategie:")
                    
                    if optimal_lag > 0:
                        st.info(f"""
                        **Strategie:** Folge {symbol1} um {symbol2} zu traden
                        
                        1. Beobachte starke Bewegungen in {symbol1}
                        2. Erwarte ähnliche Bewegung in {symbol2} nach ~{optimal_lag} Tagen
                        3. Trade {symbol2} basierend auf {symbol1}'s Signal
                        """)
                    else:
                        st.info(f"""
                        **Strategie:** Folge {symbol2} um {symbol1} zu traden
                        
                        1. Beobachte starke Bewegungen in {symbol2}
                        2. Erwarte ähnliche Bewegung in {symbol1} nach ~{abs(optimal_lag)} Tagen
                        3. Trade {symbol1} basierend auf {symbol2}'s Signal
                        """)
            
            with col2:
                st.markdown("#### 📊 Statistiken")
                
                # Berechne zusätzliche Stats
                sync_corr = correlations[max_lag]  # Korrelation bei Lag=0
                
                st.write(f"**Synchrone Korr.:** {sync_corr:.3f}")
                st.write(f"**Max. Korr.:** {max_correlation:.3f}")
                st.write(f"**Verbesserung:** {abs(max_correlation - sync_corr):.3f}")
                
                st.markdown("---")
                
                # Volatilität
                vol1 = returns1.std() * np.sqrt(252) * 100
                vol2 = returns2.std() * np.sqrt(252) * 100
                
                st.write(f"**Vol. {symbol1}:** {vol1:.1f}%")
                st.write(f"**Vol. {symbol2}:** {vol2:.1f}%")
            
            # Preis-Vergleich
            st.markdown("---")
            st.markdown("### 📈 Preis-Entwicklung (normalisiert)")
            
            # Normalisiere beide auf 100
            df1_norm = (df1['Close'] / df1['Close'].iloc[0]) * 100
            df2_norm = (df2['Close'] / df2['Close'].iloc[0]) * 100
            
            fig_prices = go.Figure()
            
            fig_prices.add_trace(go.Scatter(
                x=df1_norm.index,
                y=df1_norm,
                name=symbol1,
                line=dict(color='blue', width=2)
            ))
            
            fig_prices.add_trace(go.Scatter(
                x=df2_norm.index,
                y=df2_norm,
                name=symbol2,
                line=dict(color='red', width=2)
            ))
            
            fig_prices.update_layout(
                title="Normalisierte Preis-Entwicklung (Basis = 100)",
                yaxis_title="Index (100 = Start)",
                xaxis_title="Datum",
                height=400,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig_prices, use_container_width=True)

# ============================================
# WIRTSCHAFTSKALENDER
# ============================================

def show_economic_calendar():
    """Zeige Wirtschaftskalender mit wichtigen Events"""
    
    st.title("📰 Wirtschaftskalender")
    
    st.info("""
    **Wirtschaftskalender** zeigt wichtige ökonomische Events und Daten-Releases.
    
    ⚠️ **Hinweis:** Dies ist eine Demo-Version mit Beispiel-Daten.
    Für Echtzeit-Daten nutze APIs wie Forex Factory, Trading Economics, etc.
    """)
    
    # Zeitraum-Auswahl
    col1, col2 = st.columns(2)
    
    with col1:
        start_date = st.date_input(
            "Von:",
            value=datetime.now().date()
        )
    
    with col2:
        end_date = st.date_input(
            "Bis:",
            value=(datetime.now() + timedelta(days=7)).date()
        )
    
    # Filter
    col1, col2, col3 = st.columns(3)
    
    with col1:
        importance = st.multiselect(
            "Wichtigkeit:",
            ["🔴 Hoch", "🟡 Mittel", "🟢 Niedrig"],
            default=["🔴 Hoch", "🟡 Mittel"]
        )
    
    with col2:
        regions = st.multiselect(
            "Region:",
            ["🇺🇸 USA", "🇪🇺 EU", "🇬🇧 UK", "🇯🇵 Japan", "🇨🇳 China"],
            default=["🇺🇸 USA", "🇪🇺 EU"]
        )
    
    with col3:
        categories = st.multiselect(
            "Kategorie:",
            ["Zinsen", "Inflation", "Arbeitsmarkt", "BIP", "Einzelhandel"],
            default=["Zinsen", "Inflation", "Arbeitsmarkt"]
        )
    
    # Demo-Daten erstellen
    events = []
    
    # Generiere Beispiel-Events
    current_date = start_date
    while current_date <= end_date:
        
        # Zufällige Events pro Tag
        if np.random.random() > 0.3:  # 70% Chance für Event
            
            num_events = np.random.randint(1, 4)
            
            for _ in range(num_events):
                
                # Zufälliges Event
                event_types = [
                    ("Zinsentscheidung", "Zinsen", "🔴 Hoch"),
                    ("Inflationsdaten (CPI)", "Inflation", "🔴 Hoch"),
                    ("Arbeitslosenzahlen", "Arbeitsmarkt", "🟡 Mittel"),
                    ("BIP-Wachstum", "BIP", "🔴 Hoch"),
                    ("Einzelhandelsumsätze", "Einzelhandel", "🟡 Mittel"),
                    ("Verbrauchervertrauen", "Inflation", "🟢 Niedrig"),
                    ("Einkaufsmanagerindex", "BIP", "🟡 Mittel"),
                    ("Handelsbilanz", "BIP", "🟢 Niedrig"),
                ]
                
                event_name, category, imp = event_types[np.random.randint(0, len(event_types))]
                
                region = np.random.choice(["🇺🇸 USA", "🇪🇺 EU", "🇬🇧 UK", "🇯🇵 Japan"])
                
                # Zufällige Uhrzeit
                hour = np.random.randint(8, 18)
                minute = np.random.choice([0, 30])
                
                time_str = f"{hour:02d}:{minute:02d}"
                
                # Vorherige/Erwartete/Tatsächliche Werte
                if category in ["Zinsen"]:
                    prev = np.random.uniform(4.0, 5.5)
                    forecast = prev + np.random.uniform(-0.25, 0.25)
                    actual = forecast + np.random.uniform(-0.25, 0.25)
                    unit = "%"
                elif category in ["Inflation"]:
                    prev = np.random.uniform(2.0, 4.0)
                    forecast = prev + np.random.uniform(-0.5, 0.5)
                    actual = forecast + np.random.uniform(-0.5, 0.5)
                    unit = "%"
                elif category in ["Arbeitsmarkt"]:
                    prev = np.random.uniform(3.5, 5.0)
                    forecast = prev + np.random.uniform(-0.2, 0.2)
                    actual = forecast + np.random.uniform(-0.3, 0.3)
                    unit = "%"
                else:
                    prev = np.random.uniform(0.5, 3.0)
                    forecast = prev + np.random.uniform(-0.5, 0.5)
                    actual = forecast + np.random.uniform(-0.5, 0.5)
                    unit = "%"
                
                events.append({
                    'Datum': current_date,
                    'Zeit': time_str,
                    'Region': region,
                    'Event': event_name,
                    'Kategorie': category,
                    'Wichtigkeit': imp,
                    'Vorherig': f"{prev:.2f}{unit}",
                    'Erwartet': f"{forecast:.2f}{unit}",
                    'Tatsächlich': f"{actual:.2f}{unit}" if current_date <= datetime.now().date() else "—"
                })
        
        current_date += timedelta(days=1)
    
    # Erstelle DataFrame
    df_events = pd.DataFrame(events)
    
    # Filter anwenden
    if importance:
        df_events = df_events[df_events['Wichtigkeit'].isin(importance)]
    
    if regions:
        df_events = df_events[df_events['Region'].isin(regions)]
    
    if categories:
        df_events = df_events[df_events['Kategorie'].isin(categories)]
    
    # Sortiere nach Datum und Zeit
    df_events = df_events.sort_values(['Datum', 'Zeit'])
    
    st.markdown("---")
    
    # Statistiken
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📅 Gesamt Events", len(df_events))
    
    with col2:
        high_imp = len(df_events[df_events['Wichtigkeit'] == "🔴 Hoch"])
        st.metric("🔴 Hohe Wichtigkeit", high_imp)
    
    with col3:
        today_events = len(df_events[df_events['Datum'] == datetime.now().date()])
        st.metric("📆 Heute", today_events)
    
    with col4:
        tomorrow_events = len(df_events[df_events['Datum'] == (datetime.now() + timedelta(days=1)).date()])
        st.metric("📆 Morgen", tomorrow_events)
    
    # Events nach Tag gruppiert anzeigen
    st.markdown("---")
    st.markdown("### 📅 Events")
    
    # Gruppiere nach Datum
    for date, group in df_events.groupby('Datum'):
        
        # Datum als Header
        weekday = date.strftime('%A')
        weekday_de = {
            'Monday': 'Montag',
            'Tuesday': 'Dienstag',
            'Wednesday': 'Mittwoch',
            'Thursday': 'Donnerstag',
            'Friday': 'Freitag',
            'Saturday': 'Samstag',
            'Sunday': 'Sonntag'
        }
        
        with st.expander(f"📅 {weekday_de.get(weekday, weekday)}, {date.strftime('%d.%m.%Y')} ({len(group)} Events)", expanded=(date == datetime.now().date())):
            
            # Zeige Events
            for _, event in group.iterrows():
                
                # Event-Box
                col1, col2, col3 = st.columns([1, 3, 2])
                
                with col1:
                    st.write(f"**{event['Zeit']}**")
                    st.write(event['Wichtigkeit'])
                
                with col2:
                    st.write(f"**{event['Region']} - {event['Event']}**")
                    st.caption(f"Kategorie: {event['Kategorie']}")
                
                with col3:
                    st.write(f"Vorherig: {event['Vorherig']}")
                    st.write(f"Erwartet: {event['Erwartet']}")
                    st.write(f"Tatsächlich: {event['Tatsächlich']}")
                
                st.markdown("---")
    
    # Export
    st.markdown("---")
    
    if st.button("📥 Als CSV exportieren"):
        csv = df_events.to_csv(index=False)
        st.download_button(
            label="💾 Download CSV",
            data=csv,
            file_name=f"wirtschaftskalender_{start_date}_{end_date}.csv",
            mime="text/csv"
        )
    
    # Hinweis
    st.markdown("---")
    st.warning("""
    ⚠️ **Wichtiger Hinweis:**
    
    Dies sind **Demo-Daten** zur Demonstration der Funktionalität.
    
    Für **echte Wirtschaftsdaten** empfehlen wir:
    - [Forex Factory](https://www.forexfactory.com/calendar)
    - [Investing.com Economic Calendar](https://www.investing.com/economic-calendar/)
    - [Trading Economics](https://tradingeconomics.com/calendar)
    - [FXStreet Calendar](https://www.fxstreet.com/economic-calendar)
    
    Diese können über APIs eingebunden werden.
    """)

# ============================================
# BACKTEST ENGINE (Erweitert)
# ============================================

def show_backtest():
    """Backtest einer Trading-Strategie"""
    
    st.title("🎯 Strategy Backtester")
    
    st.info("""
    **Backtesting** testet deine Strategie mit historischen Daten.
    
    Teste verschiedene Strategien:
    - SMA Crossover
    - RSI Mean Reversion
    - MACD Trend Following
    - Bollinger Bands Breakout
    """)
    
    # Strategie-Auswahl
    strategy = st.selectbox(
        "Strategie:",
        [
            "SMA Crossover",
            "RSI Mean Reversion",
            "MACD Trend Following",
            "Bollinger Bands Breakout"
        ]
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        symbol = st.text_input(
            "Symbol:",
            value="EURUSD=X"
        )
        
        period = st.selectbox(
            "Zeitraum:",
            ["1y", "2y", "5y", "max"],
            index=1
        )
    
    with col2:
        initial_capital = st.number_input(
            "Start-Kapital (€):",
            min_value=1000.0,
            value=10000.0,
            step=1000.0
        )
        
        position_size_pct = st.slider(
            "Position Size (%):",
            min_value=10,
            max_value=100,
            value=100
        )
    
    # Strategie-Parameter
    st.markdown("### ⚙️ Strategie-Parameter")
    
    if strategy == "SMA Crossover":
        col1, col2 = st.columns(2)
        with col1:
            fast_sma = st.number_input("Fast SMA:", value=20, min_value=5, max_value=200)
        with col2:
            slow_sma = st.number_input("Slow SMA:", value=50, min_value=10, max_value=200)
    
    elif strategy == "RSI Mean Reversion":
        col1, col2, col3 = st.columns(3)
        with col1:
            rsi_period = st.number_input("RSI Period:", value=14, min_value=5, max_value=50)
        with col2:
            rsi_oversold = st.number_input("Oversold:", value=30, min_value=10, max_value=40)
        with col3:
            rsi_overbought = st.number_input("Overbought:", value=70, min_value=60, max_value=90)
    
    elif strategy == "MACD Trend Following":
        col1, col2, col3 = st.columns(3)
        with col1:
            macd_fast = st.number_input("Fast EMA:", value=12, min_value=5, max_value=50)
        with col2:
            macd_slow = st.number_input("Slow EMA:", value=26, min_value=10, max_value=100)
        with col3:
            macd_signal = st.number_input("Signal:", value=9, min_value=5, max_value=20)
    
    else:  # Bollinger Bands
        col1, col2 = st.columns(2)
        with col1:
            bb_period = st.number_input("BB Period:", value=20, min_value=10, max_value=50)
        with col2:
            bb_std = st.number_input("Std Dev:", value=2.0, min_value=1.0, max_value=3.0, step=0.1)
    
    # Backtest starten
    if st.button("🚀 Backtest starten", type="primary"):
        
        with st.spinner("Führe Backtest durch..."):
            
            # Lade Daten
            try:
                df = yf.Ticker(symbol).history(period=period)
            except Exception as e:
                st.error(f"❌ Fehler: {str(e)}")
                return
            
            if df.empty:
                st.error("❌ Keine Daten verfügbar!")
                return
            
            # Berechne Indikatoren basierend auf Strategie
            if strategy == "SMA Crossover":
                df['Fast_SMA'] = df['Close'].rolling(window=int(fast_sma)).mean()
                df['Slow_SMA'] = df['Close'].rolling(window=int(slow_sma)).mean()
                
                # Signale
                df['Signal'] = 0
                df.loc[df['Fast_SMA'] > df['Slow_SMA'], 'Signal'] = 1
                df.loc[df['Fast_SMA'] < df['Slow_SMA'], 'Signal'] = -1
            
            elif strategy == "RSI Mean Reversion":
                # RSI berechnen
                delta = df['Close'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=int(rsi_period)).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=int(rsi_period)).mean()
                rs = gain / loss
                df['RSI'] = 100 - (100 / (1 + rs))
                
                # Signale
                df['Signal'] = 0
                df.loc[df['RSI'] < rsi_oversold, 'Signal'] = 1  # Buy
                df.loc[df['RSI'] > rsi_overbought, 'Signal'] = -1  # Sell
            
            elif strategy == "MACD Trend Following":
                # MACD berechnen
                df['EMA_Fast'] = df['Close'].ewm(span=int(macd_fast), adjust=False).mean()
                df['EMA_Slow'] = df['Close'].ewm(span=int(macd_slow), adjust=False).mean()
                df['MACD'] = df['EMA_Fast'] - df['EMA_Slow']
                df['Signal_Line'] = df['MACD'].ewm(span=int(macd_signal), adjust=False).mean()
                
                # Signale
                df['Signal'] = 0
                df.loc[df['MACD'] > df['Signal_Line'], 'Signal'] = 1
                df.loc[df['MACD'] < df['Signal_Line'], 'Signal'] = -1
            
            else:  # Bollinger Bands
                df['BB_Middle'] = df['Close'].rolling(window=int(bb_period)).mean()
                bb_std_val = df['Close'].rolling(window=int(bb_period)).std()
                df['BB_Upper'] = df['BB_Middle'] + (bb_std_val * bb_std)
                df['BB_Lower'] = df['BB_Middle'] - (bb_std_val * bb_std)
                
                # Signale
                df['Signal'] = 0
                df.loc[df['Close'] < df['BB_Lower'], 'Signal'] = 1  # Buy
                df.loc[df['Close'] > df['BB_Upper'], 'Signal'] = -1  # Sell
            
            # Backtest-Logik
            df['Position'] = df['Signal'].shift(1).fillna(0)
            df['Returns'] = df['Close'].pct_change()
            df['Strategy_Returns'] = df['Position'] * df['Returns'] * (position_size_pct / 100)
            
            # Equity Curve
            df['Equity'] = initial_capital * (1 + df['Strategy_Returns']).cumprod()
            df['Buy_Hold'] = initial_capital * (1 + df['Returns']).cumprod()
            
            # Statistiken
            total_return = ((df['Equity'].iloc[-1] - initial_capital) / initial_capital) * 100
            buy_hold_return = ((df['Buy_Hold'].iloc[-1] - initial_capital) / initial_capital) * 100
            
            # Trades zählen
            df['Trade'] = df['Position'].diff().abs()
            num_trades = int(df['Trade'].sum() / 2)
            
            # Winning/Losing Trades
            trade_returns = df[df['Trade'] > 0]['Strategy_Returns']
            winning_trades = (trade_returns > 0).sum()
            losing_trades = (trade_returns < 0).sum()
            win_rate = (winning_trades / num_trades * 100) if num_trades > 0 else 0
            
            # Max Drawdown
            cumulative = (1 + df['Strategy_Returns']).cumprod()
            running_max = cumulative.expanding().max()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = drawdown.min() * 100
            
            # Sharpe Ratio
            sharpe_ratio = (df['Strategy_Returns'].mean() / df['Strategy_Returns'].std()) * np.sqrt(252) if df['Strategy_Returns'].std() > 0 else 0
            
            # Ergebnisse anzeigen
            st.success("✅ Backtest abgeschlossen!")
            
            # Metriken
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric(
                    "💰 Gesamt-Return",
                    f"{total_return:+.2f}%",
                    f"vs. B&H: {buy_hold_return:+.2f}%"
                )
            
            with col2:
                st.metric(
                    "📊 Anzahl Trades",
                    num_trades
                )
            
            with col3:
                st.metric(
                    "🎯 Win-Rate",
                    f"{win_rate:.1f}%"
                )
            
            with col4:
                st.metric(
                    "📉 Max Drawdown",
                    f"{max_drawdown:.2f}%"
                )
            
            with col5:
                st.metric(
                    "⚡ Sharpe Ratio",
                    f"{sharpe_ratio:.2f}"
                )
            
            # Equity Curve
            st.markdown("---")
            st.markdown("### 📈 Equity Curve")
            
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['Equity'],
                name='Strategie',
                line=dict(color='blue', width=2)
            ))
            
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['Buy_Hold'],
                name='Buy & Hold',
                line=dict(color='gray', width=2, dash='dash')
            ))
            
            fig.update_layout(
                title=f"{strategy} - Backtest Results",
                yaxis_title="Portfolio Value (€)",
                xaxis_title="Datum",
                height=500,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Drawdown Chart
            st.markdown("### 📉 Drawdown")
            
            fig_dd = go.Figure()
            
            fig_dd.add_trace(go.Scatter(
                x=df.index,
                y=drawdown * 100,
                fill='tozeroy',
                name='Drawdown',
                line=dict(color='red')
            ))
            
            fig_dd.update_layout(
                title="Drawdown Over Time",
                yaxis_title="Drawdown (%)",
                height=300
            )
            
            st.plotly_chart(fig_dd, use_container_width=True)
            
            # Trade-Liste (letzte 20)
            st.markdown("---")
            st.markdown("### 📋 Letzte Trades")
            
            trades_df = df[df['Trade'] > 0][['Close', 'Position', 'Strategy_Returns']].tail(20).copy()
            trades_df['Cumulative_Return'] = (1 + trades_df['Strategy_Returns']).cumprod() - 1
            
            st.dataframe(
                trades_df.style.format({
                    'Close': '{:.4f}',
                    'Strategy_Returns': '{:+.2%}',
                    'Cumulative_Return': '{:+.2%}'
                }),
                use_container_width=True
            )

# ============================================
# PDF REPORT GENERATOR
# ============================================

def show_pdf_generator():
    """Generiere PDF Trading Report"""
    
    st.title("📄 PDF Report Generator")
    
    st.info("""
    **PDF Report Generator** erstellt professionelle Trading-Reports.
    
    Enthält:
    - Portfolio-Übersicht
    - Performance-Metriken
    - Chart-Analysen
    - Trade-Historie
    """)
    
    # Report-Einstellungen
    st.markdown("### ⚙️ Report-Einstellungen")
    
    col1, col2 = st.columns(2)
    
    with col1:
        report_title = st.text_input(
            "Report-Titel:",
            value="Trading Performance Report"
        )
        
        symbol = st.text_input(
            "Haupt-Symbol:",
            value="EURUSD=X"
        )
    
    with col2:
        period = st.selectbox(
            "Zeitraum:",
            ["1mo", "3mo", "6mo", "1y", "2y"],
            index=2
        )
        
        author = st.text_input(
            "Erstellt von:",
            value=st.session_state.get('username', 'Trader')
        )
    
    # Report-Inhalte
    st.markdown("### 📋 Report-Inhalte")
    
    col1, col2 = st.columns(2)
    
    with col1:
        include_overview = st.checkbox("Portfolio-Übersicht", value=True)
        include_performance = st.checkbox("Performance-Metriken", value=True)
        include_charts = st.checkbox("Charts", value=True)
    
    with col2:
        include_trades = st.checkbox("Trade-Historie", value=True)
        include_analysis = st.checkbox("Technische Analyse", value=True)
        include_recommendations = st.checkbox("Empfehlungen", value=False)
    
    # Generiere Report
    if st.button("📄 PDF Report erstellen", type="primary"):
        
        with st.spinner("Erstelle PDF Report..."):
            
            try:
                # Lade Daten
                df = yf.Ticker(symbol).history(period=period)
                
                if df.empty:
                    st.error("❌ Keine Daten verfügbar!")
                    return
                
                # Erstelle PDF
                buffer = BytesIO()
                doc = SimpleDocTemplate(buffer, pagesize=A4)
                story = []
                styles = getSampleStyleSheet()
                
                # Custom Styles
                title_style = ParagraphStyle(
                    'CustomTitle',
                    parent=styles['Heading1'],
                    fontSize=24,
                    textColor=colors.HexColor('#1f77b4'),
                    spaceAfter=30,
                    alignment=TA_CENTER
                )
                
                heading_style = ParagraphStyle(
                    'CustomHeading',
                    parent=styles['Heading2'],
                    fontSize=16,
                    textColor=colors.HexColor('#2ca02c'),
                    spaceAfter=12,
                    spaceBefore=12
                )
                
                # Titel
                story.append(Paragraph(report_title, title_style))
                story.append(Spacer(1, 12))
                
                # Metadaten
                meta_data = [
                    ['Symbol:', symbol],
                    ['Zeitraum:', period],
                    ['Erstellt am:', datetime.now().strftime('%d.%m.%Y %H:%M')],
                    ['Erstellt von:', author]
                ]
                
                meta_table = Table(meta_data, colWidths=[2*inch, 4*inch])
                meta_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.grey),
                    ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(meta_table)
                story.append(Spacer(1, 20))
                
                # Portfolio-Übersicht
                if include_overview:
                    story.append(Paragraph("Portfolio-Übersicht", heading_style))
                    
                    current_price = df['Close'].iloc[-1]
                    first_price = df['Close'].iloc[0]
                    total_return = ((current_price - first_price) / first_price) * 100
                    
                    overview_data = [
                        ['Metrik', 'Wert'],
                        ['Aktueller Preis', f'{current_price:.4f}'],
                        ['Start-Preis', f'{first_price:.4f}'],
                        ['Gesamt-Return', f'{total_return:+.2f}%'],
                        ['Höchster Preis', f'{df["High"].max():.4f}'],
                        ['Niedrigster Preis', f'{df["Low"].min():.4f}'],
                    ]
                    
                    overview_table = Table(overview_data, colWidths=[3*inch, 3*inch])
                    overview_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    
                    story.append(overview_table)
                    story.append(Spacer(1, 20))
                
                # Performance-Metriken
                if include_performance:
                    story.append(Paragraph("Performance-Metriken", heading_style))
                    
                    returns = df['Close'].pct_change()
                    
                    # Berechne Metriken
                    volatility = returns.std() * np.sqrt(252) * 100
                    sharpe = (returns.mean() * 252) / (returns.std() * np.sqrt(252))
                    
                    # Max Drawdown
                    cumulative = (1 + returns).cumprod()
                    running_max = cumulative.expanding().max()
                    drawdown = (cumulative - running_max) / running_max
                    max_dd = abs(drawdown.min()) * 100
                    
                    # Win Rate
                    positive_days = (returns > 0).sum()
                    total_days = len(returns.dropna())
                    win_rate = (positive_days / total_days) * 100
                    
                    performance_data = [
                        ['Metrik', 'Wert'],
                        ['Volatilität (p.a.)', f'{volatility:.2f}%'],
                        ['Sharpe Ratio', f'{sharpe:.2f}'],
                        ['Max. Drawdown', f'{max_dd:.2f}%'],
                        ['Win-Rate', f'{win_rate:.2f}%'],
                        ['Beste Tages-Return', f'{returns.max()*100:+.2f}%'],
                        ['Schlechteste Tages-Return', f'{returns.min()*100:+.2f}%'],
                    ]
                    
                    performance_table = Table(performance_data, colWidths=[3*inch, 3*inch])
                    performance_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    
                    story.append(performance_table)
                    story.append(Spacer(1, 20))
                
                # Charts
                if include_charts:
                    story.append(PageBreak())
                    story.append(Paragraph("Preis-Chart", heading_style))
                    
                    # Erstelle Chart mit matplotlib
                    fig, ax = plt.subplots(figsize=(8, 4))
                    ax.plot(df.index, df['Close'], color='blue', linewidth=2)
                    ax.set_title(f'{symbol} - Preisentwicklung')
                    ax.set_xlabel('Datum')
                    ax.set_ylabel('Preis')
                    ax.grid(True, alpha=0.3)
                    
                    # Speichere Chart als Bild
                    img_buffer = BytesIO()
                    plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
                    img_buffer.seek(0)
                    plt.close()
                    
                    # Füge Bild zum PDF hinzu
                    img = RLImage(img_buffer, width=6*inch, height=3*inch)
                    story.append(img)
                    story.append(Spacer(1, 20))
                
                # Trade-Historie
                if include_trades:
                    story.append(PageBreak())
                    story.append(Paragraph("Trade-Historie (Letzte 10 Tage)", heading_style))
                    
                    recent_data = df.tail(10)[['Open', 'High', 'Low', 'Close', 'Volume']].copy()
                    recent_data['Date'] = recent_data.index.strftime('%d.%m.%Y')
                    
                    trade_data = [['Datum', 'Open', 'High', 'Low', 'Close', 'Volume']]
                    
                    for idx, row in recent_data.iterrows():
                        trade_data.append([
                            idx.strftime('%d.%m.%Y'),
                            f'{row["Open"]:.4f}',
                            f'{row["High"]:.4f}',
                            f'{row["Low"]:.4f}',
                            f'{row["Close"]:.4f}',
                            f'{int(row["Volume"]):,}'
                        ])
                    
                    trade_table = Table(trade_data, colWidths=[1.2*inch, 1*inch, 1*inch, 1*inch, 1*inch, 1.3*inch])
                    trade_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    
                    story.append(trade_table)
                    story.append(Spacer(1, 20))
                
                # Technische Analyse
                if include_analysis:
                    story.append(PageBreak())
                    story.append(Paragraph("Technische Analyse", heading_style))
                    
                    # Berechne Indikatoren
                    df['SMA_20'] = df['Close'].rolling(window=20).mean()
                    df['SMA_50'] = df['Close'].rolling(window=50).mean()
                    
                    # RSI
                    delta = df['Close'].diff()
                    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                    rs = gain / loss
                    df['RSI'] = 100 - (100 / (1 + rs))
                    
                    current_rsi = df['RSI'].iloc[-1]
                    current_sma20 = df['SMA_20'].iloc[-1]
                    current_sma50 = df['SMA_50'].iloc[-1]
                    
                    analysis_text = f"""
                    <b>Aktuelle Indikatoren:</b><br/>
                    <br/>
                    • SMA 20: {current_sma20:.4f}<br/>
                    • SMA 50: {current_sma50:.4f}<br/>
                    • RSI (14): {current_rsi:.2f}<br/>
                    <br/>
                    <b>Trend-Analyse:</b><br/>
                    """
                    
                    if current_price > current_sma20 > current_sma50:
                        analysis_text += "• Starker Aufwärtstrend (Preis > SMA20 > SMA50)<br/>"
                    elif current_price < current_sma20 < current_sma50:
                        analysis_text += "• Starker Abwärtstrend (Preis < SMA20 < SMA50)<br/>"
                    else:
                        analysis_text += "• Gemischter Trend<br/>"
                    
                    if current_rsi > 70:
                        analysis_text += "• RSI überkauft (>70)<br/>"
                    elif current_rsi < 30:
                        analysis_text += "• RSI überverkauft (<30)<br/>"
                    else:
                        analysis_text += "• RSI neutral (30-70)<br/>"
                    
                    story.append(Paragraph(analysis_text, styles['Normal']))
                    story.append(Spacer(1, 20))
                
                # Empfehlungen
                if include_recommendations:
                    story.append(Paragraph("Empfehlungen", heading_style))
                    
                    recommendations = """
                    <b>Trading-Empfehlungen:</b><br/>
                    <br/>
                    1. Beachte die aktuellen Trend-Indikatoren<br/>
                    2. Setze immer Stop-Loss Orders<br/>
                    3. Risikiere maximal 1-2% pro Trade<br/>
                    4. Diversifiziere dein Portfolio<br/>
                    5. Halte dich an deine Trading-Strategie<br/>
                    <br/>
                    <b>Risiko-Hinweis:</b><br/>
                    Trading birgt erhebliche Risiken. Vergangene Performance ist keine Garantie für zukünftige Ergebnisse.
                    """
                    
                    story.append(Paragraph(recommendations, styles['Normal']))
                
                # Footer
                story.append(Spacer(1, 30))
                footer_text = f"<i>Erstellt mit Trading Analysis Tool Pro | {datetime.now().strftime('%d.%m.%Y %H:%M')}</i>"
                story.append(Paragraph(footer_text, styles['Normal']))
                
                # PDF erstellen
                doc.build(story)
                buffer.seek(0)
                
                st.success("✅ PDF Report erfolgreich erstellt!")
                
                # Download-Button
                st.download_button(
                    label="📥 PDF Report herunterladen",
                    data=buffer,
                    file_name=f"trading_report_{symbol}_{datetime.now().strftime('%Y%m%d')}.pdf",
                    mime="application/pdf"
                )
                
                st.balloons()
                
            except Exception as e:
                st.error(f"❌ Fehler beim Erstellen des PDFs: {str(e)}")
                st.exception(e)
