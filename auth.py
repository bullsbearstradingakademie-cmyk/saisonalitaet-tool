import streamlit as st
from database import create_user, verify_user

def show_auth_page():
    """Login und Registrierung"""
    
    # Header
    st.markdown("""
        <div style='text-align: center; padding: 2rem 0;'>
            <h1>🚀 Trading Tool</h1>
            <p style='font-size: 1.2rem; color: #666;'>Dein professionelles Trading Journal</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Tabs für Login und Registrierung
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Registrieren"])
    
    # ==================== LOGIN TAB ====================
    with tab1:
        st.markdown("### 🔐 Anmelden")
        
        login_username = st.text_input("👤 Username", key="login_username")
        login_password = st.text_input("🔒 Passwort", type="password", key="login_password")
        
        if st.button("🚀 Einloggen", use_container_width=True, key="login_btn"):
            if not login_username or not login_password:
                st.error("❌ Bitte alle Felder ausfüllen!")
            else:
                success, user_id, username_db = verify_user(login_username, login_password)
                
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id
                    st.session_state.username = username_db
                    st.success("✅ Login erfolgreich!")
                    st.rerun()
                else:
                    st.error("❌ Falscher Username oder Passwort!")
    
    # ==================== REGISTRIERUNG TAB ====================
    with tab2:
        st.markdown("### 📝 Neuen Account erstellen")
        
        # Input-Felder
        reg_username = st.text_input("👤 Username", key="reg_username")
        reg_email = st.text_input("📧 Email", key="reg_email")
        reg_password = st.text_input("🔒 Passwort", type="password", key="reg_password")
        reg_confirm = st.text_input("🔒 Passwort bestätigen", type="password", key="reg_confirm")
        
        # Registrierung Button
        if st.button("🚀 Registrieren", use_container_width=True, key="register_btn"):
            
            # Validierung
            if not reg_username or not reg_email or not reg_password or not reg_confirm:
                st.error("❌ Bitte alle Felder ausfüllen!")
            
            elif reg_password != reg_confirm:
                st.error("❌ Passwörter stimmen nicht überein!")
            
            elif len(reg_password) < 6:
                st.error("❌ Passwort muss mindestens 6 Zeichen haben!")
            
            elif "@" not in reg_email or "." not in reg_email:
                st.error("❌ Ungültige Email-Adresse!")
            
            else:
                # Registrierung durchführen
                success, user_id_or_error = create_user(reg_username, reg_email, reg_password)
                
                if success:
                    st.success("✅ Registrierung erfolgreich!")
                    st.balloons()
                    st.info("💡 Wechsle zum **Login-Tab** um dich anzumelden!")
                else:
                    st.error(f"❌ {user_id_or_error}")
        
        st.markdown("---")
        st.info("💡 Nach der Registrierung hast du sofort Zugriff auf alle Features!")


# ==================== HAUPTFUNKTION ====================
def main():
    """Hauptfunktion für Auth-Seite"""
    
    # Session State initialisieren
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    
    # Zeige Auth-Seite
    if not st.session_state.logged_in:
        show_auth_page()
    else:
        st.success(f"✅ Eingeloggt als: {st.session_state.username}")
        if st.button("🚪 Logout"):
            st.session_state.logged_in = False
            st.rerun()


# Wenn direkt ausgeführt
if __name__ == "__main__":
    st.set_page_config(
        page_title="Trading Tool - Login",
        page_icon="🚀",
        layout="centered"
    )
    main()

