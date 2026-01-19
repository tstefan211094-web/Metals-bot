import os
"""
Configurare Bot Telegram - Monitorizare Metale
"""

# === TELEGRAM ===
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "8239934046:AAEXRCNcXjxMfeDnU85e4QOcZdRLNipuH9A")

# === METALE MONITORIZATE ===
METALS = {
    "XAU": {"name": "Aur", "emoji": "🥇", "unit": "oz"},
    "XAG": {"name": "Argint", "emoji": "🥈", "unit": "oz"},
    "XCU": {"name": "Cupru", "emoji": "🔶", "unit": "lb"},
    "XPT": {"name": "Platină", "emoji": "⚪", "unit": "oz"},
    "XPD": {"name": "Paladiu", "emoji": "🔘", "unit": "oz"},
}

# Metale speciale (necesită surse diferite)
SPECIAL_METALS = {
    "URANIUM": {"name": "Uraniu", "emoji": "☢️", "unit": "lb"},
    "LITHIUM": {"name": "Litiu", "emoji": "🔋", "unit": "kg"},
}

# === ETF-URI MONITORIZATE ===
ETFS = {
    # Aur
    "GLD": {"metal": "Aur", "name": "SPDR Gold Shares"},
    "IAU": {"metal": "Aur", "name": "iShares Gold Trust"},
    "GOLD": {"metal": "Aur", "name": "Barrick Gold Corp"},
    "NEM": {"metal": "Aur", "name": "Newmont Corporation"},
    
    # Argint
    "SLV": {"metal": "Argint", "name": "iShares Silver Trust"},
    "PSLV": {"metal": "Argint", "name": "Sprott Physical Silver"},
    "AG": {"metal": "Argint", "name": "First Majestic Silver"},
    "WPM": {"metal": "Argint", "name": "Wheaton Precious Metals"},
    
    # Cupru
    "COPX": {"metal": "Cupru", "name": "Global X Copper Miners ETF"},
    "CPER": {"metal": "Cupru", "name": "United States Copper Index"},
    "FCX": {"metal": "Cupru", "name": "Freeport-McMoRan"},
    "SCCO": {"metal": "Cupru", "name": "Southern Copper Corp"},
    
    # Platină & Paladiu
    "PPLT": {"metal": "Platină", "name": "abrdn Physical Platinum"},
    "PALL": {"metal": "Paladiu", "name": "abrdn Physical Palladium"},
    "SPPP": {"metal": "Platină/Paladiu", "name": "Sprott Physical Platinum & Palladium"},
    
    # Uraniu
    "URA": {"metal": "Uraniu", "name": "Global X Uranium ETF"},
    "URNM": {"metal": "Uraniu", "name": "Sprott Uranium Miners ETF"},
    "URNJ": {"metal": "Uraniu", "name": "Sprott Junior Uranium Miners"},
    "NLR": {"metal": "Uraniu", "name": "VanEck Uranium+Nuclear Energy"},
    "CCJ": {"metal": "Uraniu", "name": "Cameco Corporation"},
    "UEC": {"metal": "Uraniu", "name": "Uranium Energy Corp"},
    
    # Litiu
    "LIT": {"metal": "Litiu", "name": "Global X Lithium & Battery Tech"},
    "BATT": {"metal": "Litiu", "name": "Amplify Lithium & Battery Tech"},
    "ALB": {"metal": "Litiu", "name": "Albemarle Corporation"},
    "SQM": {"metal": "Litiu", "name": "Sociedad Química y Minera"},
    "LTHM": {"metal": "Litiu", "name": "Livent Corporation"},
}

# === SURSE DE ȘTIRI (RSS FEEDS) ===
RSS_FEEDS = {
    "kitco_gold": "https://www.kitco.com/rss/gold.rss",
    "kitco_silver": "https://www.kitco.com/rss/silver.rss",
    "kitco_mining": "https://www.kitco.com/rss/mining.rss",
    "investing_commodities": "https://www.investing.com/rss/news_14.rss",
    "reuters_metals": "https://www.reuters.com/news/archive/metalsMktRpt",
}

# === API KEYS (Gratuite) ===
# Metals.dev - 100 requests/month gratuit
METALS_DEV_API_KEY = "YOUR_METALS_DEV_API_KEY"  # https://metals.dev/

# Alpha Vantage - pentru ETF-uri (500 requests/day gratuit)
ALPHA_VANTAGE_API_KEY = "YOUR_ALPHA_VANTAGE_KEY"  # https://www.alphavantage.co/

# Financial Modeling Prep - pentru ETF-uri alternativ
FMP_API_KEY = "YOUR_FMP_API_KEY"  # https://financialmodelingprep.com/

# === PROGRAMARE ===
# Ora raportului zilnic (format 24h, timezone local)
DAILY_REPORT_HOUR = 8
DAILY_REPORT_MINUTE = 0

# Interval verificare știri (minute)
NEWS_CHECK_INTERVAL = 30

# === PRAGURI ALERTE ===
ALERT_THRESHOLDS = {
    "XAU": 2.0,   # Alertă dacă aurul variază >2% într-o zi
    "XAG": 3.0,   # Argintul e mai volatil
    "XCU": 2.5,
    "XPT": 2.5,
    "XPD": 3.0,
    "URANIUM": 5.0,
    "LITHIUM": 5.0,
}

# Cuvinte cheie pentru alerte importante din știri
ALERT_KEYWORDS = [
    # Evenimente majore
    "breaking", "urgent", "alert",
    "fed", "federal reserve", "interest rate", "rate hike", "rate cut",
    "inflation", "cpi", "recession",
    
    # Metale
    "gold surge", "gold crash", "gold rally",
    "silver surge", "silver crash",
    "copper demand", "copper shortage",
    "uranium price", "nuclear", "reactor",
    "lithium demand", "ev battery", "electric vehicle",
    
    # Geopolitică
    "sanctions", "trade war", "tariff",
    "china", "russia", "ukraine",
    "mining strike", "supply disruption",
    
    # Companii majore
    "barrick", "newmont", "cameco", "freeport",
]

# === DATABASE ===
DATABASE_PATH = "metals_bot.db"

# === LOGGING ===
LOG_FILE = "metals_bot.log"
LOG_LEVEL = "INFO"
