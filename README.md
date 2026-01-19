# 🏆 MetalsBot - Bot Telegram pentru Monitorizare Metale Prețioase

Bot Telegram pentru monitorizarea în timp real a metalelor prețioase (aur, argint, cupru, platină, paladiu, uraniu, litiu), știrilor relevante și ETF-urilor aferente.

## ✨ Funcționalități

### 📊 Prețuri în Timp Real
- Aur (XAU), Argint (XAG), Cupru (XCU)
- Platină (XPT), Paladiu (XPD)
- Uraniu și Litiu (prin ETF-uri proxy)
- Variație procentuală față de ziua anterioară

### 📈 ETF-uri și Acțiuni
- **Aur**: GLD, IAU, GOLD, NEM
- **Argint**: SLV, PSLV, AG, WPM
- **Cupru**: COPX, CPER, FCX, SCCO
- **Uraniu**: URA, URNM, CCJ, UEC
- **Litiu**: LIT, BATT, ALB, SQM
- Și multe altele...

### 📰 Știri cu Interpretări
- Agregare din multiple surse (Kitco, Investing.com, Reuters)
- Analiză automată de sentiment (pozitiv/negativ/neutru)
- Detectarea metalelor menționate
- Interpretări automate pentru context

### 🚨 Alerte Automate
- **Alerte știri**: Notificări instant pentru știri importante
- **Alerte preț**: Notificări când prețul variază peste un prag
- Configurabile per utilizator

### 📋 Rapoarte
- Raport zilnic automat dimineața
- Raport la cerere cu toate datele

---

## 🚀 Instalare

### Cerințe
- Python 3.10 sau mai nou
- pip (Python package manager)
- Un cont Telegram
- Token de la @BotFather

### Pas 1: Obține Token-ul Telegram

1. Deschide Telegram și caută `@BotFather`
2. Trimite comanda `/newbot`
3. Urmează instrucțiunile și alege un nume pentru bot
4. Copiază token-ul primit (ex: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### Pas 2: Instalare

```bash
# Clonează sau copiază fișierele
mkdir metals_bot
cd metals_bot

# Creează un virtual environment (recomandat)
python -m venv venv

# Activează virtual environment
# Pe Linux/Mac:
source venv/bin/activate
# Pe Windows:
venv\Scripts\activate

# Instalează dependențele
pip install -r requirements.txt
```

### Pas 3: Configurare

Editează fișierul `config.py`:

```python
# OBLIGATORIU: Token-ul de la BotFather
TELEGRAM_BOT_TOKEN = "123456789:ABCdefGHIjklMNOpqrsTUVwxyz"

# OPȚIONAL: API keys pentru mai multe date
# Metals.dev - 100 req/lună gratuit (https://metals.dev)
METALS_DEV_API_KEY = "your_key_here"

# Alpha Vantage - 500 req/zi gratuit (https://www.alphavantage.co)
ALPHA_VANTAGE_API_KEY = "your_key_here"

# Ora raportului zilnic (format 24h)
DAILY_REPORT_HOUR = 8
DAILY_REPORT_MINUTE = 0
```

### Pas 4: Pornire

```bash
python bot.py
```

Dacă totul e configurat corect, vei vedea:
```
🚀 MetalsBot pornit!
📊 Raport zilnic programat la 8:00
🚨 Verificare știri la fiecare 30 minute
```

---

## 📱 Comenzi Disponibile

| Comandă | Descriere |
|---------|-----------|
| `/start` | Pornește botul și înregistrează utilizatorul |
| `/preturi` | Afișează prețurile curente ale metalelor |
| `/etf` | Afișează toate ETF-urile |
| `/etf aur` | Afișează doar ETF-urile pentru aur |
| `/stiri` | Afișează ultimele știri relevante |
| `/stiri cupru` | Știri filtrate pentru cupru |
| `/raport` | Generează raport complet |
| `/alerte on/off` | Activează/dezactivează alertele instant |
| `/setari` | Deschide meniul de setări |
| `/help` | Afișează ajutorul |

---

## 🖥️ Rulare pe Server (24/7)

### Opțiunea 1: VPS (Recomandat)

Poți rula botul pe un VPS ieftin (ex: Hetzner, DigitalOcean, Vultr - ~5€/lună).

```bash
# Instalează screen sau tmux pentru a păstra procesul activ
sudo apt install screen

# Pornește într-o sesiune screen
screen -S metalsbot
python bot.py

# Detașează cu Ctrl+A, apoi D
# Reconectează cu: screen -r metalsbot
```

### Opțiunea 2: Systemd Service (Linux)

Creează fișierul `/etc/systemd/system/metalsbot.service`:

```ini
[Unit]
Description=MetalsBot Telegram
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/home/your_username/metals_bot
ExecStart=/home/your_username/metals_bot/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Apoi:
```bash
sudo systemctl daemon-reload
sudo systemctl enable metalsbot
sudo systemctl start metalsbot
sudo systemctl status metalsbot
```

### Opțiunea 3: Railway/Render (Gratuit)

1. Creează un cont pe [Railway](https://railway.app) sau [Render](https://render.com)
2. Conectează repository-ul sau încarcă codul
3. Setează variabilele de mediu (TELEGRAM_BOT_TOKEN, etc.)
4. Deploy!

---

## 📁 Structura Proiectului

```
metals_bot/
├── bot.py              # Fișierul principal al botului
├── config.py           # Configurări și constante
├── prices.py           # Modul pentru prețuri
├── news.py             # Modul pentru știri
├── database.py         # Gestiune bază de date SQLite
├── requirements.txt    # Dependențe Python
├── README.md           # Documentație
├── metals_bot.db       # Baza de date (se creează automat)
└── metals_bot.log      # Log-uri (se creează automat)
```

---

## 🔧 Configurare Avansată

### Adăugare ETF-uri Noi

În `config.py`, adaugă în dicționarul `ETFS`:

```python
ETFS = {
    ...
    "TICKER": {"metal": "Categorie", "name": "Nume Complet"},
}
```

### Modificare Praguri Alerte

În `config.py`:

```python
ALERT_THRESHOLDS = {
    "XAU": 2.0,   # Alertă dacă aurul variază >2%
    "XAG": 3.0,   # Argintul e mai volatil
    ...
}
```

### Adăugare Cuvinte Cheie pentru Alerte

În `config.py`, modifică lista `ALERT_KEYWORDS`:

```python
ALERT_KEYWORDS = [
    "breaking", "urgent",
    "your_keyword_here",
    ...
]
```

---

## 🐛 Depanare

### Eroare: "Telegram bot token invalid"
- Verifică token-ul în `config.py`
- Asigură-te că nu ai spații în plus

### Eroare: "No module named..."
- Rulează `pip install -r requirements.txt`
- Verifică că ești în virtual environment

### Botul nu răspunde
- Verifică log-urile în `metals_bot.log`
- Asigură-te că botul rulează (`ps aux | grep bot.py`)

### Prețurile nu se actualizează
- Yahoo Finance poate avea delay de 15-20 minute
- Verifică conexiunea la internet
- API-urile gratuite au limite - verifică dacă ai depășit cota

---

## 📊 Surse de Date

| Sursă | Date | Limite |
|-------|------|--------|
| Yahoo Finance | Prețuri metale & ETF-uri | Nelimitat |
| Metals.dev | Prețuri spot metale | 100 req/lună gratuit |
| Kitco RSS | Știri | Nelimitat |
| Investing.com RSS | Știri | Nelimitat |

---

## 🤝 Contribuții

Feedback și sugestii sunt binevenite! Poți:
- Raporta bug-uri
- Sugera funcționalități noi
- Îmbunătăți codul

---

## ⚠️ Disclaimer

**Acest bot este doar pentru informare și educație.** 

- Nu oferă sfaturi de investiții
- Prețurile pot avea întârzieri
- Verifică întotdeauna datele din surse oficiale înainte de a lua decizii financiare
- Autorul nu este responsabil pentru pierderile financiare

---

## 📜 Licență

MIT License - Folosește liber, modifică și distribuie.

---

**Dezvoltat cu ❤️ pentru comunitatea de investitori în metale prețioase**
