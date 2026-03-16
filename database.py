import sqlite3
from datetime import datetime
import hashlib
import os

# Datenbank-Pfad
DB_PATH = "trading_tool.db"

# ============================================
# DATENBANK INITIALISIERUNG
# ============================================

def init_database():
    """Erstelle Datenbank und Tabellen"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Users Tabelle
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            subscription TEXT DEFAULT 'Free',
            bio TEXT,
            avatar TEXT
        )
    """)
    
    # Trades Tabelle
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            direction TEXT NOT NULL,
            entry_price REAL NOT NULL,
            exit_price REAL,
            entry_date TIMESTAMP NOT NULL,
            exit_date TIMESTAMP,
            position_size REAL NOT NULL,
            stop_loss REAL,
            take_profit REAL,
            profit_loss REAL DEFAULT 0,
            status TEXT DEFAULT 'open',
            notes TEXT,
            strategy TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Community Posts Tabelle
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS community_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            likes INTEGER DEFAULT 0,
            views INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Comments Tabelle
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES community_posts(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Likes Tabelle
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS post_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, user_id),
            FOREIGN KEY (post_id) REFERENCES community_posts(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Watchlist Tabelle
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    conn.commit()
    conn.close()
    
    print("✅ Datenbank initialisiert!")

# ============================================
# USER FUNKTIONEN
# ============================================

def create_user(username, email, password, subscription='Free'):
    """Erstelle neuen User - FIXED: subscription Parameter hinzugefügt"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Hash Passwort
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, subscription)
            VALUES (?, ?, ?, ?)
        """, (username, email, password_hash, subscription))
        
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        
        return True, user_id
    
    except sqlite3.IntegrityError:
        return False, "Username oder Email bereits vergeben!"
    except Exception as e:
        return False, str(e)

def verify_user(username, password):
    """Verifiziere User-Login"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        cursor.execute("""
            SELECT id, username, email FROM users
            WHERE username = ? AND password_hash = ?
        """, (username, password_hash))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return True, result[0], result[1]
        else:
            return False, None, None
    
    except Exception as e:
        return False, None, str(e)

def get_user_info(user_id):
    """Hole User-Informationen"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT username, email, subscription, created_at, bio, avatar
            FROM users WHERE id = ?
        """, (user_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'username': result[0],
                'email': result[1],
                'subscription': result[2],
                'created_at': result[3],
                'bio': result[4] or '',
                'avatar': result[5] or ''
            }
        return None
    
    except Exception as e:
        print(f"Fehler beim Laden der User-Info: {e}")
        return None

def update_user_profile(user_id, email=None, bio=None):
    """Update User-Profil"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        if email:
            cursor.execute("UPDATE users SET email = ? WHERE id = ?", (email, user_id))
        
        if bio is not None:
            cursor.execute("UPDATE users SET bio = ? WHERE id = ?", (bio, user_id))
        
        conn.commit()
        conn.close()
        
        return True, "Profil aktualisiert!"
    
    except Exception as e:
        return False, str(e)

def change_password(user_id, old_password, new_password):
    """Ändere Passwort"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Verifiziere altes Passwort
        old_hash = hashlib.sha256(old_password.encode()).hexdigest()
        cursor.execute("SELECT id FROM users WHERE id = ? AND password_hash = ?", (user_id, old_hash))
        
        if not cursor.fetchone():
            conn.close()
            return False, "Altes Passwort ist falsch!"
        
        # Setze neues Passwort
        new_hash = hashlib.sha256(new_password.encode()).hexdigest()
        cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
        
        conn.commit()
        conn.close()
        
        return True, "Passwort erfolgreich geändert!"
    
    except Exception as e:
        return False, str(e)

# ============================================
# TRADE FUNKTIONEN
# ============================================

def add_trade(user_id, symbol, direction, entry_price, position_size, stop_loss=None, take_profit=None, notes=None, strategy=None):
    """Füge neuen Trade hinzu"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO trades (user_id, symbol, direction, entry_price, position_size, 
                              stop_loss, take_profit, entry_date, notes, strategy)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, symbol, direction, entry_price, position_size, 
              stop_loss, take_profit, datetime.now(), notes, strategy))
        
        conn.commit()
        trade_id = cursor.lastrowid
        conn.close()
        
        return True, trade_id
    
    except Exception as e:
        return False, str(e)

def get_trades(user_id, status=None, limit=100):
    """Hole alle Trades eines Users"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        if status:
            cursor.execute("""
                SELECT * FROM trades
                WHERE user_id = ? AND status = ?
                ORDER BY entry_date DESC
                LIMIT ?
            """, (user_id, status, limit))
        else:
            cursor.execute("""
                SELECT * FROM trades
                WHERE user_id = ?
                ORDER BY entry_date DESC
                LIMIT ?
            """, (user_id, limit))
        
        columns = [description[0] for description in cursor.description]
        trades = []
        
        for row in cursor.fetchall():
            trades.append(dict(zip(columns, row)))
        
        conn.close()
        return trades
    
    except Exception as e:
        print(f"Fehler beim Laden der Trades: {e}")
        return []

# Aliase für verschiedene Trade-Abfragen
get_user_trades = get_trades
get_all_trades = lambda user_id: get_trades(user_id)
get_open_trades = lambda user_id: get_trades(user_id, status='open')
get_closed_trades = lambda user_id: get_trades(user_id, status='closed')

def get_trade_by_id(trade_id):
    """Hole einzelnen Trade"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM trades WHERE id = ?", (trade_id,))
        
        columns = [description[0] for description in cursor.description]
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(zip(columns, row))
        return None
    
    except Exception as e:
        print(f"Fehler: {e}")
        return None

def close_trade(trade_id, exit_price, exit_date=None):
    """Schließe einen Trade"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Hole Trade-Info
        cursor.execute("SELECT entry_price, position_size, direction FROM trades WHERE id = ?", (trade_id,))
        trade = cursor.fetchone()
        
        if not trade:
            conn.close()
            return False, "Trade nicht gefunden!"
        
        entry_price, position_size, direction = trade
        
        # Berechne P/L
        if direction.lower() == 'long':
            profit_loss = (exit_price - entry_price) * position_size
        else:
            profit_loss = (entry_price - exit_price) * position_size
        
        # Update Trade
        if exit_date is None:
            exit_date = datetime.now()
        
        cursor.execute("""
            UPDATE trades
            SET exit_price = ?, exit_date = ?, profit_loss = ?, status = 'closed'
            WHERE id = ?
        """, (exit_price, exit_date, profit_loss, trade_id))
        
        conn.commit()
        conn.close()
        
        return True, profit_loss
    
    except Exception as e:
        return False, str(e)

def update_trade(trade_id, **kwargs):
    """Update Trade-Daten"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Baue UPDATE Query dynamisch
        allowed_fields = ['symbol', 'direction', 'entry_price', 'exit_price', 
                         'position_size', 'stop_loss', 'take_profit', 'notes', 'strategy']
        
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if not updates:
            conn.close()
            return False, "Keine gültigen Felder zum Updaten!"
        
        values.append(trade_id)
        query = f"UPDATE trades SET {', '.join(updates)} WHERE id = ?"
        
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        
        return True, "Trade aktualisiert!"
    
    except Exception as e:
        return False, str(e)

def delete_trade(trade_id):
    """Lösche Trade"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM trades WHERE id = ?", (trade_id,))
        
        conn.commit()
        conn.close()
        
        return True, "Trade gelöscht!"
    
    except Exception as e:
        return False, str(e)

def get_user_stats(user_id):
    """Berechne User-Statistiken"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Offene Trades
        cursor.execute("SELECT COUNT(*) FROM trades WHERE user_id = ? AND status = 'open'", (user_id,))
        open_trades = cursor.fetchone()[0]
        
        # Heute P/L
        cursor.execute("""
            SELECT SUM(profit_loss) FROM trades
            WHERE user_id = ? AND status = 'closed'
            AND DATE(exit_date) = DATE('now')
        """, (user_id,))
        today_pl = cursor.fetchone()[0] or 0
        
        # Gesamt P/L
        cursor.execute("""
            SELECT SUM(profit_loss) FROM trades
            WHERE user_id = ? AND status = 'closed'
        """, (user_id,))
        total_pl = cursor.fetchone()[0] or 0
        
        # Win-Rate
        cursor.execute("""
            SELECT 
                COUNT(CASE WHEN profit_loss > 0 THEN 1 END) as wins,
                COUNT(*) as total
            FROM trades
            WHERE user_id = ? AND status = 'closed'
        """, (user_id,))
        
        result = cursor.fetchone()
        wins, total = result if result else (0, 0)
        win_rate = (wins / total * 100) if total > 0 else 0
        
        # Beste und schlechteste Trades
        cursor.execute("""
            SELECT MAX(profit_loss), MIN(profit_loss) FROM trades
            WHERE user_id = ? AND status = 'closed'
        """, (user_id,))
        
        best_worst = cursor.fetchone()
        best_trade = best_worst[0] or 0
        worst_trade = best_worst[1] or 0
        
        conn.close()
        
        return {
            'open_trades': open_trades,
            'today_pl': today_pl,
            'today_pl_pct': (today_pl / 10000 * 100) if today_pl else 0,
            'total_pl': total_pl,
            'win_rate': win_rate,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'total_trades': total
        }
    
    except Exception as e:
        print(f"Fehler beim Berechnen der Stats: {e}")
        return None

def get_trade_statistics(user_id, days=30):
    """Berechne detaillierte Trade-Statistiken für die letzten X Tage"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Alle geschlossenen Trades der letzten X Tage
        cursor.execute("""
            SELECT 
                symbol,
                direction,
                entry_price,
                exit_price,
                position_size,
                profit_loss,
                entry_date,
                exit_date,
                strategy
            FROM trades
            WHERE user_id = ? 
            AND status = 'closed'
            AND exit_date >= datetime('now', '-' || ? || ' days')
            ORDER BY exit_date DESC
        """, (user_id, days))
        
        columns = [description[0] for description in cursor.description]
        trades = []
        for row in cursor.fetchall():
            trades.append(dict(zip(columns, row)))
        
        # Berechne Statistiken
        if not trades:
            conn.close()
            return {
                'trades': [],
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_profit': 0,
                'total_loss': 0,
                'net_profit': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'best_trade': 0,
                'worst_trade': 0,
                'avg_trade_duration': 0
            }
        
        winning_trades = [t for t in trades if t['profit_loss'] > 0]
        losing_trades = [t for t in trades if t['profit_loss'] < 0]
        
        total_profit = sum(t['profit_loss'] for t in winning_trades)
        total_loss = abs(sum(t['profit_loss'] for t in losing_trades))
        net_profit = sum(t['profit_loss'] for t in trades)
        
        avg_win = total_profit / len(winning_trades) if winning_trades else 0
        avg_loss = total_loss / len(losing_trades) if losing_trades else 0
        
        profit_factor = total_profit / total_loss if total_loss > 0 else 0
        
        best_trade = max(t['profit_loss'] for t in trades)
        worst_trade = min(t['profit_loss'] for t in trades)
        
        # Durchschnittliche Trade-Dauer berechnen
        durations = []
        for t in trades:
            if t['entry_date'] and t['exit_date']:
                try:
                    entry = datetime.fromisoformat(t['entry_date'])
                    exit_time = datetime.fromisoformat(t['exit_date'])
                    duration = (exit_time - entry).total_seconds() / 3600  # in Stunden
                    durations.append(duration)
                except:
                    pass
        
        avg_duration = sum(durations) / len(durations) if durations else 0
        
        conn.close()
        
        return {
            'trades': trades,
            'total_trades': len(trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': (len(winning_trades) / len(trades) * 100) if trades else 0,
            'total_profit': total_profit,
            'total_loss': total_loss,
            'net_profit': net_profit,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'avg_trade_duration': avg_duration
        }
        
    except Exception as e:
        print(f"Fehler beim Berechnen der Trade-Statistiken: {e}")
        return None

# ============================================
# COMMUNITY FUNKTIONEN
# ============================================

def add_post(user_id, username, title, content, category):
    """Erstelle Community Post"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO community_posts (user_id, username, title, content, category)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, username, title, content, category))
        
        conn.commit()
        post_id = cursor.lastrowid
        conn.close()
        
        return True, post_id
    
    except Exception as e:
        return False, str(e)

# Alias
create_post = add_post

def get_posts(limit=50, category=None):
    """Hole alle Posts"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        if category:
            cursor.execute("""
                SELECT * FROM community_posts
                WHERE category = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (category, limit))
        else:
            cursor.execute("""
                SELECT * FROM community_posts
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
        
        columns = [description[0] for description in cursor.description]
        posts = []
        
        for row in cursor.fetchall():
            posts.append(dict(zip(columns, row)))
        
        conn.close()
        return posts
    
    except Exception as e:
        print(f"Fehler beim Laden der Posts: {e}")
        return []

# Alias
get_all_posts = get_posts

def get_post_by_id(post_id):
    """Hole einzelnen Post"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM community_posts WHERE id = ?", (post_id,))
        
        columns = [description[0] for description in cursor.description]
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(zip(columns, row))
        return None
    
    except Exception as e:
        print(f"Fehler: {e}")
        return None

def add_comment(post_id, user_id, username, content):
    """Füge Kommentar hinzu - FIXED: Richtige Tabelle 'comments'"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO comments (post_id, user_id, username, content)
            VALUES (?, ?, ?, ?)
        """, (post_id, user_id, username, content))
        
        conn.commit()
        comment_id = cursor.lastrowid
        conn.close()
        
        return True, comment_id
    
    except Exception as e:
        return False, str(e)

def get_comments(post_id):
    """Hole alle Kommentare eines Posts - FIXED: Richtige Tabelle 'comments'"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM comments
            WHERE post_id = ?
            ORDER BY created_at ASC
        """, (post_id,))
        
        columns = [description[0] for description in cursor.description]
        comments = []
        
        for row in cursor.fetchall():
            comments.append(dict(zip(columns, row)))
        
        conn.close()
        return comments
    
    except Exception as e:
        print(f"Fehler: {e}")
        return []

def delete_comment(comment_id, user_id):
    """Lösche einen Kommentar (nur eigener)"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            DELETE FROM comments 
            WHERE id = ? AND user_id = ?
        """, (comment_id, user_id))
        
        if cursor.rowcount == 0:
            conn.close()
            return False, "Kommentar nicht gefunden oder keine Berechtigung!"
        
        conn.commit()
        conn.close()
        
        return True, "Kommentar gelöscht!"
    
    except Exception as e:
        return False, str(e)

def like_post(post_id, user_id):
    """Like/Unlike einen Post"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Prüfe ob bereits geliked
        cursor.execute("SELECT id FROM post_likes WHERE post_id = ? AND user_id = ?", (post_id, user_id))
        
        if cursor.fetchone():
            # Unlike
            cursor.execute("DELETE FROM post_likes WHERE post_id = ? AND user_id = ?", (post_id, user_id))
            cursor.execute("UPDATE community_posts SET likes = likes - 1 WHERE id = ?", (post_id,))
            action = "unliked"
        else:
            # Like
            cursor.execute("INSERT INTO post_likes (post_id, user_id) VALUES (?, ?)", (post_id, user_id))
            cursor.execute("UPDATE community_posts SET likes = likes + 1 WHERE id = ?", (post_id,))
            action = "liked"
        
        conn.commit()
        conn.close()
        
        return True, action
    
    except Exception as e:
        return False, str(e)

def add_like(post_id, user_id):
    """Füge Like hinzu"""
    return like_post(post_id, user_id)

def remove_like(post_id, user_id):
    """Entferne Like"""
    return like_post(post_id, user_id)

def get_likes(post_id):
    """Hole alle Likes für einen Post"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT user_id, created_at 
            FROM post_likes 
            WHERE post_id = ?
            ORDER BY created_at DESC
        """, (post_id,))
        
        columns = [description[0] for description in cursor.description]
        likes = []
        for row in cursor.fetchall():
            likes.append(dict(zip(columns, row)))
        
        conn.close()
        return likes
    
    except Exception as e:
        print(f"Fehler beim Laden der Likes: {e}")
        return []

def increment_post_views(post_id):
    """Erhöhe View-Count"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("UPDATE community_posts SET views = views + 1 WHERE id = ?", (post_id,))
        
        conn.commit()
        conn.close()
        
        return True
    
    except Exception as e:
        print(f"Fehler: {e}")
        return False

# ============================================
# WATCHLIST FUNKTIONEN
# ============================================

def add_to_watchlist(user_id, symbol, notes=None):
    """Füge Symbol zur Watchlist hinzu"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO watchlist (user_id, symbol, notes)
            VALUES (?, ?, ?)
        """, (user_id, symbol, notes))
        
        conn.commit()
        conn.close()
        
        return True, "Zur Watchlist hinzugefügt!"
    
    except sqlite3.IntegrityError:
        return False, "Symbol bereits in Watchlist!"
    except Exception as e:
        return False, str(e)

def get_watchlist(user_id):
    """Hole Watchlist"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM watchlist
            WHERE user_id = ?
            ORDER BY added_at DESC
        """, (user_id,))
        
        columns = [description[0] for description in cursor.description]
        watchlist = []
        
        for row in cursor.fetchall():
            watchlist.append(dict(zip(columns, row)))
        
        conn.close()
        return watchlist
    
    except Exception as e:
        print(f"Fehler: {e}")
        return []

def remove_from_watchlist(watchlist_id):
    """Entferne aus Watchlist"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM watchlist WHERE id = ?", (watchlist_id,))
        
        conn.commit()
        conn.close()
        
        return True, "Aus Watchlist entfernt!"
    
    except Exception as e:
        return False, str(e)

# ============================================
# ALIASE FÜR KOMPATIBILITÄT
# ============================================

# Community
get_post_comments = get_comments
add_post_comment = add_comment
get_post_likes = get_likes
add_post_like = add_like

# ============================================
# INITIALISIERUNG BEIM IMPORT
# ============================================

if not os.path.exists(DB_PATH):
    print("🔧 Erstelle neue Datenbank...")
    init_database()
else:
    init_database()


