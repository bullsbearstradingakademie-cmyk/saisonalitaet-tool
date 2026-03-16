import streamlit as st
import pandas as pd
from datetime import datetime
from database import (
    add_post as create_post, get_all_posts, like_post, 
    add_comment, get_post_comments, get_user_info
)

def show_community():
    """Zeige Community-Bereich"""
    
    st.header("👥 Trading Community")
    
    if not st.session_state.get('logged_in'):
        st.warning("⚠️ Bitte logge dich ein, um die Community zu nutzen!")
        return
    
    user_id = st.session_state['user_id']
    username = st.session_state['username']
    
    # Tabs
    tab1, tab2, tab3 = st.tabs([
        "📰 Feed",
        "✍️ Neuer Post",
        "🏆 Top Trader"
    ])
    
    # ============================================
    # TAB 1: COMMUNITY FEED
    # ============================================
    with tab1:
        st.subheader("📰 Community Feed")
        
        # Filter
        col1, col2 = st.columns([3, 1])
        
        with col1:
            post_filter = st.selectbox(
                "Filter:",
                ["all", "strategy", "analysis", "question", "success"],
                format_func=lambda x: {
                    "all": "🌐 Alle Posts",
                    "strategy": "🎯 Strategien",
                    "analysis": "📊 Analysen",
                    "question": "❓ Fragen",
                    "success": "🏆 Erfolge"
                }[x]
            )
        
        with col2:
            if st.button("🔄 Aktualisieren", use_container_width=True):
                st.rerun()
        
        # Lade Posts
        posts = get_all_posts(limit=50)
        
        if post_filter != "all":
            posts = [p for p in posts if p['post_type'] == post_filter]
        
        if posts:
            st.markdown(f"**{len(posts)} Posts gefunden**")
            st.markdown("---")
            
            # Zeige Posts
            for post in posts:
                with st.container():
                    # Header
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        post_type_emoji = {
                            'strategy': '🎯',
                            'analysis': '📊',
                            'question': '❓',
                            'success': '🏆'
                        }.get(post['post_type'], '📝')
                        
                        st.markdown(f"### {post_type_emoji} {post['title']}")
                        st.caption(f"von **{post['username']}** • {post['created_at']}")
                    
                    with col2:
                        st.metric("👍 Likes", post['likes'])
                    
                    with col3:
                        st.metric("👁️ Views", post['views'])
                    
                    # Content
                    st.markdown(post['content'])
                    
                    # Asset-Tag (falls vorhanden)
                    if post['asset']:
                        st.markdown(f"**📊 Asset:** `{post['asset']}`")
                    
                    # Aktionen
                    col_a, col_b, col_c = st.columns([1, 1, 4])
                    
                    with col_a:
                        if st.button(f"👍 Like", key=f"like_{post['id']}"):
                            success, action = like_post(post['id'], user_id)
                            if success:
                                st.success(f"Post {action}!")
                                st.rerun()
                    
                    with col_b:
                        show_comments = st.button(f"💬 Kommentare", key=f"comments_{post['id']}")
                    
                    # Kommentare anzeigen
                    if show_comments or f"show_comments_{post['id']}" in st.session_state:
                        st.session_state[f"show_comments_{post['id']}"] = True
                        
                        st.markdown("---")
                        st.markdown("**💬 Kommentare:**")
                        
                        comments = get_post_comments(post['id'])
                        
                        if comments:
                            for comment in comments:
                                st.markdown(f"""
                                <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px; margin: 5px 0;'>
                                    <strong>{comment['username']}</strong> • <small>{comment['created_at']}</small><br>
                                    {comment['content']}
                                </div>
                                """, unsafe_allow_html=True)
                        else:
                            st.info("Noch keine Kommentare. Sei der Erste!")
                        
                        # Neuer Kommentar
                        with st.form(f"comment_form_{post['id']}"):
                            new_comment = st.text_area(
                                "Dein Kommentar:",
                                key=f"new_comment_{post['id']}",
                                height=100
                            )
                            
                            if st.form_submit_button("📤 Kommentar posten"):
                                if new_comment.strip():
                                    success, message = add_comment(post['id'], user_id, new_comment)
                                    if success:
                                        st.success(message)
                                        st.rerun()
                                    else:
                                        st.error(message)
                                else:
                                    st.warning("Bitte Kommentar eingeben!")
                    
                    st.markdown("---")
        
        else:
            st.info("📭 Noch keine Posts vorhanden. Sei der Erste und erstelle einen Post!")
    
    # ============================================
    # TAB 2: NEUER POST
    # ============================================
    with tab2:
        st.subheader("✍️ Neuen Post erstellen")
        
        with st.form("new_post_form"):
            post_type = st.selectbox(
                "Post-Typ:",
                ["strategy", "analysis", "question", "success"],
                format_func=lambda x: {
                    "strategy": "🎯 Trading-Strategie",
                    "analysis": "📊 Markt-Analyse",
                    "question": "❓ Frage",
                    "success": "🏆 Erfolgs-Story"
                }[x]
            )
            
            title = st.text_input(
                "Titel:",
                placeholder="z.B. Meine Breakout-Strategie für Forex",
                max_chars=100
            )
            
            content = st.text_area(
                "Inhalt:",
                placeholder="Beschreibe deine Strategie, Analyse oder Frage...",
                height=200
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                asset = st.text_input(
                    "Asset (optional):",
                    placeholder="z.B. EUR/USD, Gold, BTC-USD"
                )
            
            with col2:
                make_public = st.checkbox("📢 Öffentlich teilen", value=True)
            
            st.markdown("---")
            
            # Strategie-Details (nur bei post_type = strategy)
            if post_type == "strategy":
                st.markdown("### 🎯 Strategie-Details (optional)")
                
                col_a, col_b = st.columns(2)
                
                with col_a:
                    timeframe = st.selectbox(
                        "Timeframe:",
                        ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1"],
                        index=4
                    )
                    
                    win_rate = st.number_input(
                        "Win-Rate (%):",
                        min_value=0.0,
                        max_value=100.0,
                        value=60.0,
                        step=1.0
                    )
                
                with col_b:
                    risk_reward = st.number_input(
                        "Risk/Reward Ratio:",
                        min_value=0.1,
                        max_value=10.0,
                        value=2.0,
                        step=0.1
                    )
                    
                    trades_count = st.number_input(
                        "Anzahl Trades:",
                        min_value=1,
                        value=50,
                        step=1
                    )
                
                strategy_data = {
                    'timeframe': timeframe,
                    'win_rate': win_rate,
                    'risk_reward': risk_reward,
                    'trades_count': trades_count
                }
            else:
                strategy_data = None
            
            st.markdown("---")
            
            submit = st.form_submit_button("📤 Post veröffentlichen", type="primary", use_container_width=True)
            
            if submit:
                if not title.strip():
                    st.error("Bitte Titel eingeben!")
                elif not content.strip():
                    st.error("Bitte Inhalt eingeben!")
                else:
                    success, post_id, message = create_post(
                        user_id=user_id,
                        title=title,
                        content=content,
                        post_type=post_type,
                        asset=asset if asset else None,
                        strategy_data=strategy_data
                    )
                    
                    if success:
                        st.success(f"✅ {message}")
                        st.balloons()
                        st.info("Dein Post ist jetzt im Feed sichtbar!")
                    else:
                        st.error(f"❌ {message}")
    
    # ============================================
    # TAB 3: TOP TRADER
    # ============================================
    with tab3:
        st.subheader("🏆 Top Trader")
        
        st.info("🚧 Dieses Feature kommt bald! Hier werden die erfolgreichsten Trader der Community angezeigt.")
        
        # Beispiel-Daten
        st.markdown("### 📊 Top 10 Trader (Demo)")
        
        demo_data = {
            'Rank': range(1, 11),
            'Trader': [f'Trader_{i}' for i in range(1, 11)],
            'Win-Rate': [75.5, 72.3, 70.1, 68.9, 67.2, 65.8, 64.5, 63.2, 62.1, 61.0],
            'Trades': [150, 142, 135, 128, 120, 115, 110, 105, 100, 95],
            'Profit': [15420, 14230, 13150, 12340, 11520, 10890, 10120, 9540, 8920, 8340]
        }
        
        df_top = pd.DataFrame(demo_data)
        
        st.dataframe(
            df_top.style.format({
                'Win-Rate': '{:.1f}%',
                'Profit': '€{:.0f}'
            }).background_gradient(subset=['Win-Rate'], cmap='Greens'),
            use_container_width=True,
            height=400
        )
        
        st.markdown("---")
        
        st.markdown("### 🎯 Deine Statistiken")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("📊 Rank", "#42")
        
        with col2:
            st.metric("🎯 Win-Rate", "58.3%")
        
        with col3:
            st.metric("📈 Trades", "87")
        
        with col4:
            st.metric("💰 Profit", "€5,240")
