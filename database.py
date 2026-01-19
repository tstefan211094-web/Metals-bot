"""
Modul pentru baza de date - stochează utilizatori și preferințe
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional
from contextlib import contextmanager
import logging
from config import DATABASE_PATH

logger = logging.getLogger(__name__)


class Database:
    """Gestiune bază de date SQLite"""
    
    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path
        self._init_db()
    
    @contextmanager
    def get_connection(self):
        """Context manager pentru conexiune DB"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Eroare DB: {e}")
            raise
        finally:
            conn.close()
    
    def _init_db(self):
        """Inițializează tabelele"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Tabel utilizatori
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    chat_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    first_name TEXT,
                    language TEXT DEFAULT 'ro',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1,
                    daily_report BOOLEAN DEFAULT 1,
                    instant_alerts BOOLEAN DEFAULT 1,
                    preferences TEXT DEFAULT '{}'
                )
            """)
            
            # Tabel preferințe metale monitorizate
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_metals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    metal TEXT NOT NULL,
                    alert_threshold REAL DEFAULT 2.0,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(user_id, metal)
                )
            """)
            
            # Tabel ETF-uri monitorizate
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_etfs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    symbol TEXT NOT NULL,
                    alert_threshold REAL DEFAULT 3.0,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(user_id, symbol)
                )
            """)
            
            # Tabel istoricul prețurilor (pentru grafice)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    price REAL NOT NULL,
                    change_pct REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tabel știri văzute (pentru a evita duplicate)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS seen_news (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    title TEXT,
                    seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tabel alerte trimise
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sent_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    alert_type TEXT NOT NULL,
                    content TEXT,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)
            
            # Index pentru performanță
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_price_history_symbol ON price_history(symbol)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_price_history_timestamp ON price_history(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_seen_news_url ON seen_news(url)")
    
    # === OPERAȚII UTILIZATORI ===
    
    def add_user(self, chat_id: int, username: str = None, first_name: str = None) -> int:
        """Adaugă un utilizator nou sau actualizează unul existent"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (chat_id, username, first_name)
                VALUES (?, ?, ?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name,
                    last_active = CURRENT_TIMESTAMP,
                    is_active = 1
            """, (chat_id, username, first_name))
            
            cursor.execute("SELECT user_id FROM users WHERE chat_id = ?", (chat_id,))
            return cursor.fetchone()[0]
    
    def get_user(self, chat_id: int) -> Optional[Dict]:
        """Obține informații despre un utilizator"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE chat_id = ?", (chat_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    def get_active_users(self) -> List[Dict]:
        """Obține toți utilizatorii activi"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE is_active = 1")
            return [dict(row) for row in cursor.fetchall()]
    
    def get_users_for_daily_report(self) -> List[int]:
        """Obține chat_id-urile utilizatorilor care vor raport zilnic"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT chat_id FROM users 
                WHERE is_active = 1 AND daily_report = 1
            """)
            return [row[0] for row in cursor.fetchall()]
    
    def get_users_for_alerts(self) -> List[int]:
        """Obține chat_id-urile utilizatorilor care vor alerte instant"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT chat_id FROM users 
                WHERE is_active = 1 AND instant_alerts = 1
            """)
            return [row[0] for row in cursor.fetchall()]
    
    def update_user_preferences(self, chat_id: int, **kwargs):
        """Actualizează preferințele utilizatorului"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for key, value in kwargs.items():
                if key in ['daily_report', 'instant_alerts', 'language']:
                    cursor.execute(f"""
                        UPDATE users SET {key} = ? WHERE chat_id = ?
                    """, (value, chat_id))
    
    def deactivate_user(self, chat_id: int):
        """Dezactivează un utilizator"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET is_active = 0 WHERE chat_id = ?", (chat_id,))
    
    # === OPERAȚII METALE MONITORIZATE ===
    
    def get_user_metals(self, user_id: int) -> List[Dict]:
        """Obține metalele monitorizate de un utilizator"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT metal, alert_threshold 
                FROM user_metals 
                WHERE user_id = ?
            """, (user_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def add_user_metal(self, user_id: int, metal: str, threshold: float = 2.0):
        """Adaugă un metal la lista monitorizată"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_metals (user_id, metal, alert_threshold)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, metal) DO UPDATE SET
                    alert_threshold = excluded.alert_threshold
            """, (user_id, metal, threshold))
    
    def remove_user_metal(self, user_id: int, metal: str):
        """Elimină un metal din lista monitorizată"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM user_metals WHERE user_id = ? AND metal = ?
            """, (user_id, metal))
    
    # === OPERAȚII ETF-URI ===
    
    def get_user_etfs(self, user_id: int) -> List[Dict]:
        """Obține ETF-urile monitorizate de un utilizator"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT symbol, alert_threshold 
                FROM user_etfs 
                WHERE user_id = ?
            """, (user_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def add_user_etf(self, user_id: int, symbol: str, threshold: float = 3.0):
        """Adaugă un ETF la lista monitorizată"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_etfs (user_id, symbol, alert_threshold)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, symbol) DO UPDATE SET
                    alert_threshold = excluded.alert_threshold
            """, (user_id, symbol, threshold))
    
    # === OPERAȚII PREȚURI ===
    
    def save_price(self, symbol: str, price: float, change_pct: float = None):
        """Salvează un preț în istoric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO price_history (symbol, price, change_pct)
                VALUES (?, ?, ?)
            """, (symbol, price, change_pct))
    
    def get_price_history(self, symbol: str, days: int = 30) -> List[Dict]:
        """Obține istoricul prețurilor"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT price, change_pct, timestamp
                FROM price_history
                WHERE symbol = ?
                AND timestamp >= datetime('now', ?)
                ORDER BY timestamp ASC
            """, (symbol, f'-{days} days'))
            return [dict(row) for row in cursor.fetchall()]
    
    def cleanup_old_prices(self, days: int = 90):
        """Șterge prețurile vechi"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM price_history
                WHERE timestamp < datetime('now', ?)
            """, (f'-{days} days',))
    
    # === OPERAȚII ȘTIRI ===
    
    def is_news_seen(self, url: str) -> bool:
        """Verifică dacă o știre a fost văzută"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM seen_news WHERE url = ?", (url,))
            return cursor.fetchone() is not None
    
    def mark_news_seen(self, url: str, title: str = None):
        """Marchează o știre ca văzută"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO seen_news (url, title)
                VALUES (?, ?)
            """, (url, title))
    
    def cleanup_old_news(self, days: int = 7):
        """Șterge știrile vechi"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM seen_news
                WHERE seen_at < datetime('now', ?)
            """, (f'-{days} days',))
    
    # === OPERAȚII ALERTE ===
    
    def log_alert(self, user_id: int, alert_type: str, content: str):
        """Înregistrează o alertă trimisă"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sent_alerts (user_id, alert_type, content)
                VALUES (?, ?, ?)
            """, (user_id, alert_type, content))
    
    def get_recent_alerts(self, user_id: int, hours: int = 24) -> List[Dict]:
        """Obține alertele recente pentru un utilizator"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM sent_alerts
                WHERE user_id = ?
                AND sent_at >= datetime('now', ?)
                ORDER BY sent_at DESC
            """, (user_id, f'-{hours} hours'))
            return [dict(row) for row in cursor.fetchall()]
