#!/usr/bin/env python3
"""
Script de configurare rapidă pentru MetalsBot
Rulează acest script pentru a configura botul înainte de prima utilizare.
"""

import os
import sys


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║   🏆 METALSBOT - SETUP WIZARD                           ║
║                                                          ║
║   Bot Telegram pentru Monitorizare Metale Prețioase     ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
""")


def check_python_version():
    print("📋 Verificare versiune Python...")
    if sys.version_info < (3, 10):
        print(f"❌ Python {sys.version_info.major}.{sys.version_info.minor} detectat.")
        print("   Ai nevoie de Python 3.10 sau mai nou.")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} - OK")
    return True


def check_dependencies():
    print("\n📦 Verificare dependențe...")
    
    required = [
        'telegram',
        'aiohttp', 
        'feedparser',
    ]
    
    missing = []
    for module in required:
        try:
            __import__(module)
            print(f"   ✅ {module}")
        except ImportError:
            print(f"   ❌ {module} - LIPSEȘTE")
            missing.append(module)
    
    if missing:
        print(f"\n⚠️  Instalează dependențele lipsă cu:")
        print(f"   pip install -r requirements.txt")
        return False
    
    print("✅ Toate dependențele sunt instalate")
    return True


def configure_token():
    print("\n🔑 Configurare Token Telegram")
    print("-" * 40)
    
    # Verificăm dacă există deja un token configurat
    try:
        from config import TELEGRAM_BOT_TOKEN
        if TELEGRAM_BOT_TOKEN and TELEGRAM_BOT_TOKEN != "YOUR_TELEGRAM_BOT_TOKEN":
            print(f"✅ Token deja configurat: {TELEGRAM_BOT_TOKEN[:10]}...")
            change = input("   Vrei să-l schimbi? (da/nu): ").lower()
            if change not in ['da', 'yes', 'y']:
                return True
    except:
        pass
    
    print("""
📝 Pentru a obține un token Telegram:
   1. Deschide Telegram și caută @BotFather
   2. Trimite comanda /newbot
   3. Urmează instrucțiunile
   4. Copiază token-ul primit
""")
    
    token = input("🔐 Introdu token-ul Telegram: ").strip()
    
    if not token:
        print("❌ Token-ul nu poate fi gol!")
        return False
    
    if not token.count(':') == 1:
        print("⚠️  Token-ul pare invalid. Format corect: 123456789:ABCdefGHI...")
        confirm = input("   Continui oricum? (da/nu): ").lower()
        if confirm not in ['da', 'yes', 'y']:
            return False
    
    # Actualizăm config.py
    try:
        with open('config.py', 'r') as f:
            content = f.read()
        
        content = content.replace(
            'TELEGRAM_BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"',
            f'TELEGRAM_BOT_TOKEN = "{token}"'
        )
        
        with open('config.py', 'w') as f:
            f.write(content)
        
        print("✅ Token salvat în config.py")
        return True
    except Exception as e:
        print(f"❌ Eroare la salvarea token-ului: {e}")
        return False


def configure_schedule():
    print("\n⏰ Configurare Raport Zilnic")
    print("-" * 40)
    
    print("La ce oră vrei să primești raportul zilnic?")
    print("(Format 24h, ex: 8 pentru 08:00)")
    
    try:
        hour = input("   Ora [default: 8]: ").strip()
        hour = int(hour) if hour else 8
        
        if not 0 <= hour <= 23:
            print("⚠️  Ora trebuie să fie între 0 și 23. Folosesc 8.")
            hour = 8
        
        # Actualizăm config.py
        with open('config.py', 'r') as f:
            content = f.read()
        
        # Găsim și înlocuim linia
        import re
        content = re.sub(
            r'DAILY_REPORT_HOUR = \d+',
            f'DAILY_REPORT_HOUR = {hour}',
            content
        )
        
        with open('config.py', 'w') as f:
            f.write(content)
        
        print(f"✅ Raportul zilnic va fi trimis la ora {hour}:00")
        return True
        
    except Exception as e:
        print(f"⚠️  Eroare: {e}. Folosesc ora implicită (8:00)")
        return True


def test_connection():
    print("\n🔌 Test conexiune...")
    print("-" * 40)
    
    try:
        import asyncio
        import aiohttp
        
        async def test():
            async with aiohttp.ClientSession() as session:
                # Test Yahoo Finance
                async with session.get(
                    "https://query1.finance.yahoo.com/v8/finance/chart/GLD",
                    timeout=10
                ) as resp:
                    if resp.status == 200:
                        print("   ✅ Yahoo Finance - OK")
                        return True
                    else:
                        print(f"   ❌ Yahoo Finance - Status {resp.status}")
                        return False
        
        result = asyncio.run(test())
        return result
        
    except Exception as e:
        print(f"   ❌ Eroare conexiune: {e}")
        return False


def print_summary():
    print("""
╔══════════════════════════════════════════════════════════╗
║                    SETUP COMPLET! 🎉                     ║
╚══════════════════════════════════════════════════════════╝

📋 Pași următori:

1. Pornește botul:
   python bot.py

2. Deschide Telegram și caută botul tău

3. Trimite /start pentru a începe

4. Comenzi disponibile:
   /preturi  - Prețuri metale
   /etf      - Prețuri ETF-uri  
   /stiri    - Ultimele știri
   /raport   - Raport complet
   /setari   - Preferințe

📖 Pentru documentație completă, citește README.md

""")


def main():
    print_banner()
    
    # Verificări
    if not check_python_version():
        return
    
    if not check_dependencies():
        print("\n⚠️  Instalează dependențele și rulează din nou setup.py")
        return
    
    # Configurare
    if not configure_token():
        print("\n❌ Setup întrerupt - token neconfigurat")
        return
    
    configure_schedule()
    
    # Test
    test_connection()
    
    # Sumar
    print_summary()


if __name__ == "__main__":
    main()
