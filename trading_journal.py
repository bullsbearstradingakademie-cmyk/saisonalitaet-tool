import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from database import (
    add_trade, close_trade, get_user_trades, 
    get_trade_statistics
)

def show_trading_journal():
    """Zeige Trading Journal"""
    
    st.header("📓 Trading Journal")
    
    if not st.session_state.get('logged_in'):
        st.warning("⚠️ Bitte logge dich ein, um das Trading Journal zu nutzen!")
        return
    
    user_id = st.session_state['user_id']
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📝 Neuer Trade",
        "📊 Meine Trades",
        "📈 Statistiken",
        "🎯 Performance"
    ])
    
    # ============================================
    # TAB 1: NEUER TRADE
    # ============================================
    with tab1:
        st.subheader("Neuen Trade hinzufügen")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📊 Trade-Details")
            
            asset = st.text_input(
                "Asset/Symbol:",
                placeholder="z.B. EUR/USD, Gold, BTC-USD",
                help="Das gehandelte Asset"
            )
            
            direction = st.selectbox(
                "Richtung:",
                ["Long", "Short"],
                help="Long = Kaufen, Short = Verkaufen"
            )
            
            entry_price = st.number_input(
                "Einstiegspreis:",
                min_value=0.0001,
                value=1.0500,
                step=0.0001,
                format="%.4f"
            )
            
            position_size = st.number_input(
                "Positionsgröße (€):",
                min_value=1.0,
                value=1000.0,
                step=100.0
            )
            
            entry_date = st.date_input(
                "Einstiegsdatum:",
                value=datetime.now()
            )
            
            entry_time = st.time_input(
                "Einstiegszeit:",
                value=datetime.now().time()
            )
        
        with col2:
            st.markdown("### 🎯 Risk Management")
            
            stop_loss = st.number_input(
                "Stop-Loss:",
                min_value=0.0,
                value=entry_price * 0.98 if direction == "Long" else entry_price * 1.02,
                step=0.0001,
                format="%.4f",
                help="Automatischer Ausstieg bei Verlust"
            )
            
            take_profit = st.number_input(
                "Take-Profit:",
                min_value=0.0,
                value=entry_price * 1.04 if direction == "Long" else entry_price * 0.96,
                step=0.0001,
                format="%.4f",
                help="Automatischer Ausstieg bei Gewinn"
            )
            
            # Berechne Risk/Reward
            if direction == "Long":
                risk = abs(entry_price - stop_loss)
                reward = abs(take_profit - entry_price)
            else:
                risk = abs(stop_loss - entry_price)
                reward = abs(entry_price - take_profit)
            
            rr_ratio = reward / risk if risk > 0 else 0
            
            st.metric(
                "⚖️ Risk/Reward Ratio",
                f"1:{rr_ratio:.2f}",
                help="Verhältnis von Risiko zu Gewinnchance"
            )
            
            potential_loss = position_size * (risk / entry_price)
            potential_profit = position_size * (reward / entry_price)
            
            col_a, col_b = st.columns(2)
            with col_a:
                st.metric("❌ Max. Verlust", f"€{potential_loss:.2f}")
            with col_b:
                st.metric("✅ Pot. Gewinn", f"€{potential_profit:.2f}")
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            strategy = st.text_input(
                "Strategie:",
                placeholder="z.B. Trend-Following, Breakout, etc.",
                help="Welche Strategie nutzt du?"
            )
        
        with col2:
            tags = st.text_input(
                "Tags (komma-getrennt):",
                placeholder="z.B. forex, daytrading, scalping",
                help="Tags zum Filtern und Kategorisieren"
            )
        
        notes = st.text_area(
            "Notizen:",
            placeholder="Warum hast du diesen Trade eröffnet? Was war deine Analyse?",
            help="Dokumentiere deine Gedanken zum Trade"
        )
        
        st.markdown("---")
        
        if st.button("💾 Trade speichern", type="primary", use_container_width=True):
            if not asset:
                st.error("Bitte Asset angeben!")
            else:
                # Kombiniere Datum und Zeit
                entry_datetime = datetime.combine(entry_date, entry_time)
                
                success, trade_id, message = add_trade(
                    user_id=user_id,
                    asset=asset,
                    direction=direction,
                    entry_price=entry_price,
                    position_size=position_size,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    entry_date=entry_datetime,
                    notes=notes,
                    strategy=strategy,
                    tags=tags
                )
                
                if success:
                    st.success(f"✅ {message} (Trade ID: {trade_id})")
                    st.balloons()
                else:
                    st.error(f"❌ {message}")
    
    # ============================================
    # TAB 2: MEINE TRADES
    # ============================================
    with tab2:
        st.subheader("Meine Trades")
        
        # Filter
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.selectbox(
                "Status:",
                ["all", "open", "closed"],
                format_func=lambda x: {"all": "Alle", "open": "Offen", "closed": "Geschlossen"}[x]
            )
        
        with col2:
            sort_by = st.selectbox(
                "Sortieren nach:",
                ["entry_date", "profit_loss", "asset"],
                format_func=lambda x: {
                    "entry_date": "Datum",
                    "profit_loss": "Gewinn/Verlust",
                    "asset": "Asset"
                }[x]
            )
        
        with col3:
            limit = st.number_input("Anzahl:", min_value=10, max_value=500, value=50, step=10)
        
        # Lade Trades
        trades = get_user_trades(user_id, status=status_filter)
        
        if trades:
            st.markdown(f"**{len(trades)} Trades gefunden**")
            
            # Zeige Trades als Cards
            for trade in trades[:limit]:
                with st.expander(
                    f"{'🟢' if trade['status'] == 'open' else '🔴'} "
                    f"{trade['asset']} - {trade['direction']} - "
                    f"{'Offen' if trade['status'] == 'open' else f'€{trade['profit_loss']:.2f}'}"
                ):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.markdown("**📊 Trade-Info**")
                        st.write(f"**Asset:** {trade['asset']}")
                        st.write(f"**Richtung:** {trade['direction']}")
                        st.write(f"**Status:** {trade['status']}")
                        st.write(f"**Strategie:** {trade['strategy'] or 'N/A'}")
                    
                    with col2:
                        st.markdown("**💰 Preise**")
                        st.write(f"**Entry:** {trade['entry_price']:.4f}")
                        st.write(f"**Exit:** {trade['exit_price']:.4f if trade['exit_price'] else 'N/A'}")
                        st.write(f"**Stop-Loss:** {trade['stop_loss']:.4f if trade['stop_loss'] else 'N/A'}")
                        st.write(f"**Take-Profit:** {trade['take_profit']:.4f if trade['take_profit'] else 'N/A'}")
                    
                    with col3:
                        st.markdown("**📈 Ergebnis**")
                        st.write(f"**Position:** €{trade['position_size']:.2f}")
                        
                        if trade['status'] == 'closed':
                            if trade['profit_loss'] > 0:
                                st.success(f"**Gewinn:** €{trade['profit_loss']:.2f} ({trade['profit_loss_pct']:+.2f}%)")
                            else:
                                st.error(f"**Verlust:** €{trade['profit_loss']:.2f} ({trade['profit_loss_pct']:+.2f}%)")
                        else:
                            st.info("**Status:** Noch offen")
                    
                    # Notizen
                    if trade['notes']:
                        st.markdown("**📝 Notizen:**")
                        st.info(trade['notes'])
                    
                    # Aktionen für offene Trades
                    if trade['status'] == 'open':
                        st.markdown("---")
                        col_a, col_b = st.columns(2)
                        
                        with col_a:
                            exit_price_input = st.number_input(
                                "Ausstiegspreis:",
                                min_value=0.0001,
                                value=float(trade['entry_price']),
                                step=0.0001,
                                format="%.4f",
                                key=f"exit_{trade['id']}"
                            )
                        
                        with col_b:
                            if st.button(f"🔒 Trade schließen", key=f"close_{trade['id']}"):
                                success, message = close_trade(trade['id'], exit_price_input)
                                if success:
                                    st.success(message)
                                    st.rerun()
                                else:
                                    st.error(message)
        else:
            st.info("📭 Noch keine Trades vorhanden. Erstelle deinen ersten Trade im Tab 'Neuer Trade'!")
    
    # ============================================
    # TAB 3: STATISTIKEN
    # ============================================
    with tab3:
        st.subheader("📈 Trading-Statistiken")
        
        stats = get_trade_statistics(user_id)
        
        if stats['total_trades'] > 0:
            # Metriken
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "📊 Gesamt-Trades",
                    stats['total_trades']
                )
            
            with col2:
                st.metric(
                    "💰 Gesamt P/L",
                    f"€{stats['total_profit_loss']:.2f}",
                    delta=f"{stats['avg_profit_loss_pct']:.2f}%"
                )
            
            with col3:
                st.metric(
                    "🎯 Win-Rate",
                    f"{stats['win_rate']:.1f}%"
                )
            
            with col4:
                st.metric(
                    "⚖️ Wins/Losses",
                    f"{stats['wins']}/{stats['losses']}"
                )
            
            st.markdown("---")
            
            # Detaillierte Statistiken
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 📊 Trade-Verteilung")
                
                # Pie Chart: Wins vs Losses
                fig_pie = go.Figure(data=[go.Pie(
                    labels=['Gewinn-Trades', 'Verlust-Trades'],
                    values=[stats['wins'], stats['losses']],
                    marker=dict(colors=['green', 'red'])
                )])
                
                fig_pie.update_layout(
                    title="Gewinn vs Verlust Trades",
                    height=300
                )
                
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                st.markdown("### 💰 Performance")
                
                # Lade alle geschlossenen Trades
                closed_trades = get_user_trades(user_id, status='closed')
                
                if closed_trades:
                    # Equity Curve
                    equity = [0]
                    for trade in reversed(closed_trades):
                        equity.append(equity[-1] + trade['profit_loss'])
                    
                    fig_equity = go.Figure()
                    fig_equity.add_trace(go.Scatter(
                        y=equity,
                        mode='lines',
                        name='Equity',
                        line=dict(color='blue', width=2)
                    ))
                    
                    fig_equity.update_layout(
                        title="Equity Curve",
                        yaxis_title="Kumulierter Gewinn/Verlust (€)",
                        xaxis_title="Trade Nummer",
                        height=300
                    )
                    
                    st.plotly_chart(fig_equity, use_container_width=True)
            
            st.markdown("---")
            
            # Trade-Tabelle
            st.markdown("### 📋 Alle geschlossenen Trades")
            
            if closed_trades:
                df_trades = pd.DataFrame(closed_trades)
                
                # Nur relevante Spalten
                display_cols = ['asset', 'direction', 'entry_price', 'exit_price', 
                               'profit_loss', 'profit_loss_pct', 'entry_date', 'strategy']
                
                df_display = df_trades[display_cols].copy()
                df_display['entry_date'] = pd.to_datetime(df_display['entry_date']).dt.strftime('%Y-%m-%d %H:%M')
                
                # Formatierung
                st.dataframe(
                    df_display.style.format({
                        'entry_price': '{:.4f}',
                        'exit_price': '{:.4f}',
                        'profit_loss': '€{:.2f}',
                        'profit_loss_pct': '{:+.2f}%'
                    }).background_gradient(subset=['profit_loss'], cmap='RdYlGn'),
                    use_container_width=True,
                    height=400
                )
        else:
            st.info("📭 Noch keine geschlossenen Trades vorhanden.")
    
    # ============================================
    # TAB 4: PERFORMANCE ANALYSE
    # ============================================
    with tab4:
        st.subheader("🎯 Performance-Analyse")
        
        closed_trades = get_user_trades(user_id, status='closed')
        
        if closed_trades and len(closed_trades) > 0:
            df = pd.DataFrame(closed_trades)
            
            # Nach Asset
            st.markdown("### 📊 Performance nach Asset")
            
            asset_performance = df.groupby('asset').agg({
                'profit_loss': ['sum', 'mean', 'count'],
                'profit_loss_pct': 'mean'
            }).round(2)
            
            asset_performance.columns = ['Gesamt P/L', 'Ø P/L', 'Anzahl Trades', 'Ø P/L %']
            asset_performance = asset_performance.sort_values('Gesamt P/L', ascending=False)
            
            st.dataframe(
                asset_performance.style.format({
                    'Gesamt P/L': '€{:.2f}',
                    'Ø P/L': '€{:.2f}',
                    'Ø P/L %': '{:.2f}%'
                }).background_gradient(subset=['Gesamt P/L'], cmap='RdYlGn'),
                use_container_width=True
            )
            
            st.markdown("---")
            
            # Nach Strategie
            st.markdown("### 🎯 Performance nach Strategie")
            
            df_with_strategy = df[df['strategy'].notna()]
            
            if len(df_with_strategy) > 0:
                strategy_performance = df_with_strategy.groupby('strategy').agg({
                    'profit_loss': ['sum', 'mean', 'count'],
                    'profit_loss_pct': 'mean'
                }).round(2)
                
                strategy_performance.columns = ['Gesamt P/L', 'Ø P/L', 'Anzahl Trades', 'Ø P/L %']
                strategy_performance = strategy_performance.sort_values('Gesamt P/L', ascending=False)
                
                st.dataframe(
                    strategy_performance.style.format({
                        'Gesamt P/L': '€{:.2f}',
                        'Ø P/L': '€{:.2f}',
                        'Ø P/L %': '{:.2f}%'
                    }).background_gradient(subset=['Gesamt P/L'], cmap='RdYlGn'),
                    use_container_width=True
                )
            else:
                st.info("Keine Strategien dokumentiert.")
            
            st.markdown("---")
            
            # Zeitliche Analyse
            st.markdown("### 📅 Performance über Zeit")
            
            df['entry_date'] = pd.to_datetime(df['entry_date'])
            df['month'] = df['entry_date'].dt.to_period('M')
            
            monthly_performance = df.groupby('month').agg({
                'profit_loss': 'sum',
                'id': 'count'
            }).reset_index()
            
            monthly_performance.columns = ['Monat', 'P/L', 'Anzahl Trades']
            monthly_performance['Monat'] = monthly_performance['Monat'].astype(str)
            
            fig_monthly = go.Figure()
            
            fig_monthly.add_trace(go.Bar(
                x=monthly_performance['Monat'],
                y=monthly_performance['P/L'],
                marker_color=['green' if x > 0 else 'red' for x in monthly_performance['P/L']],
                text=monthly_performance['P/L'].apply(lambda x: f"€{x:.2f}"),
                textposition='outside'
            ))
            
            fig_monthly.update_layout(
                title="Monatliche Performance",
                xaxis_title="Monat",
                yaxis_title="Gewinn/Verlust (€)",
                height=400
            )
            
            st.plotly_chart(fig_monthly, use_container_width=True)
            
        else:
            st.info("📭 Noch keine geschlossenen Trades für Performance-Analyse vorhanden.")
