"""
Bot Telegram pentru Monitorizare Metale Prețioase
=================================================
Comenzi disponibile:
/start - Pornește botul și înregistrează utilizatorul
/preturi - Afișează prețurile curente ale metalelor
/etf [metal] - Afișează prețurile ETF-urilor (opțional filtrat pe metal)
/stiri [metal] - Afișează ultimele știri (opțional filtrat pe metal)
/raport - Generează raport complet
/alerte [on/off] - Activează/dezactivează alertele
/setari - Setări și preferințe
/help - Ajutor
"""

import asyncio
import logging
from datetime import datetime, time
from typing import Optional
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    ContextTypes, MessageHandler, filters
)
from telegram.constants import ParseMode

from config import (
    TELEGRAM_BOT_TOKEN, METALS, SPECIAL_METALS, ETFS,
    DAILY_REPORT_HOUR, DAILY_REPORT_MINUTE, NEWS_CHECK_INTERVAL,
    ALERT_THRESHOLDS
)
from prices import PricesFetcher, format_price_message, format_etf_message
from news import NewsAggregator, format_news_message, format_alert_message, generate_interpretation
from database import Database

# Configurare logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('metals_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Instanțe globale
db = Database()
prices_fetcher = PricesFetcher()
news_aggregator = NewsAggregator()


# === COMENZI DE BAZĂ ===

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /start"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    # Înregistrăm utilizatorul
    user_id = db.add_user(
        chat_id=chat_id,
        username=user.username,
        first_name=user.first_name
    )
    
    # Adăugăm metalele default pentru monitorizare
    default_metals = ["XAU", "XAG", "XCU", "XPT", "XPD", "URANIUM", "LITHIUM"]
    for metal in default_metals:
        threshold = ALERT_THRESHOLDS.get(metal, 2.0)
        db.add_user_metal(user_id, metal, threshold)
    
    welcome_message = f"""
🏆 *Bun venit la MetalsBot, {user.first_name}!*

Sunt botul tău personal pentru monitorizarea metalelor prețioase și a pieței de acțiuni aferente.

📊 *Metale monitorizate:*
🥇 Aur | 🥈 Argint | 🔶 Cupru
⚪ Platină | 🔘 Paladiu
☢️ Uraniu | 🔋 Litiu

📈 *Funcții disponibile:*
• Prețuri în timp real
• Știri cu interpretări
• ETF-uri și acțiuni
• Rapoarte zilnice
• Alerte instant

*Comenzi principale:*
/preturi - Prețuri curente
/etf - Prețuri ETF-uri
/stiri - Ultimele știri
/raport - Raport complet
/setari - Preferințele tale
/help - Ajutor detaliat

_Vei primi automat:_
✅ Raport zilnic la ora {DAILY_REPORT_HOUR}:00
✅ Alerte pentru știri importante
✅ Alerte pentru variații mari de preț
"""
    
    await update.message.reply_text(
        welcome_message, 
        parse_mode=ParseMode.MARKDOWN
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /help"""
    help_text = """
📖 *GHID METALSBOT*

*Comenzi pentru prețuri:*
• `/preturi` - Prețurile tuturor metalelor
• `/etf` - Toate ETF-urile
• `/etf aur` - ETF-uri doar pentru aur
• `/etf uraniu` - ETF-uri pentru uraniu

*Comenzi pentru știri:*
• `/stiri` - Ultimele știri relevante
• `/stiri aur` - Știri despre aur
• `/stiri cupru` - Știri despre cupru

*Rapoarte:*
• `/raport` - Raport complet cu prețuri, știri și analiză

*Setări:*
• `/setari` - Deschide meniul de setări
• `/alerte on` - Activează alertele instant
• `/alerte off` - Dezactivează alertele

*ETF-uri disponibile:*
🥇 Aur: GLD, IAU, GOLD, NEM
🥈 Argint: SLV, PSLV, AG, WPM
🔶 Cupru: COPX, CPER, FCX, SCCO
☢️ Uraniu: URA, URNM, CCJ, UEC
🔋 Litiu: LIT, BATT, ALB, SQM

*Surse de date:*
• Prețuri: Yahoo Finance, Metals.dev
• Știri: Kitco, Investing.com, Reuters

_Feedback? Probleme? Contactează dezvoltatorul._
"""
    await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)


# === COMENZI PREȚURI ===

async def prices_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /preturi"""
    await update.message.reply_text("⏳ Se încarcă prețurile...", parse_mode=ParseMode.MARKDOWN)
    
    try:
        prices = await prices_fetcher.get_all_prices()
        message = format_price_message(prices)
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        logger.error(f"Eroare la obținerea prețurilor: {e}")
        await update.message.reply_text(
            "❌ Eroare la obținerea prețurilor. Încearcă din nou mai târziu."
        )


async def etf_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /etf [metal]"""
    await update.message.reply_text("⏳ Se încarcă ETF-urile...", parse_mode=ParseMode.MARKDOWN)
    
    # Verificăm dacă e filtru pe metal
    metal_filter = None
    if context.args:
        metal_input = " ".join(context.args).lower()
        metal_map = {
            "aur": "Aur", "gold": "Aur",
            "argint": "Argint", "silver": "Argint",
            "cupru": "Cupru", "copper": "Cupru",
            "platina": "Platină", "platinum": "Platină",
            "paladiu": "Paladiu", "palladium": "Paladiu",
            "uraniu": "Uraniu", "uranium": "Uraniu",
            "litiu": "Litiu", "lithium": "Litiu",
        }
        metal_filter = metal_map.get(metal_input)
    
    try:
        etf_prices = await prices_fetcher.get_etf_prices()
        message = format_etf_message(etf_prices, metal_filter)
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        logger.error(f"Eroare la obținerea ETF-urilor: {e}")
        await update.message.reply_text(
            "❌ Eroare la obținerea prețurilor ETF. Încearcă din nou mai târziu."
        )


# === COMENZI ȘTIRI ===

async def news_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /stiri [metal]"""
    await update.message.reply_text("⏳ Se caută știri...", parse_mode=ParseMode.MARKDOWN)
    
    metal_filter = None
    if context.args:
        metal_input = " ".join(context.args).lower()
        metal_map = {
            "aur": "Aur", "gold": "Aur",
            "argint": "Argint", "silver": "Argint",
            "cupru": "Cupru", "copper": "Cupru",
            "platina": "Platină", "platinum": "Platină",
            "paladiu": "Paladiu", "palladium": "Paladiu",
            "uraniu": "Uraniu", "uranium": "Uraniu",
            "litiu": "Litiu", "lithium": "Litiu",
        }
        metal_filter = metal_map.get(metal_input)
    
    try:
        news_list = await news_aggregator.fetch_all_news(hours_back=48)
        
        if metal_filter:
            news_list = news_aggregator.filter_by_metal(news_list, metal_filter)
        
        message = format_news_message(news_list, max_items=7)
        await update.message.reply_text(
            message, 
            parse_mode=ParseMode.MARKDOWN,
            disable_web_page_preview=True
        )
        
        # Dacă avem știri, oferim interpretări pentru prima
        if news_list and news_list[0].relevance_score > 3:
            interpretation = generate_interpretation(news_list[0])
            if interpretation:
                await update.message.reply_text(
                    f"💡 *Interpretare pentru știrea principală:*\n{interpretation}",
                    parse_mode=ParseMode.MARKDOWN
                )
    
    except Exception as e:
        logger.error(f"Eroare la obținerea știrilor: {e}")
        await update.message.reply_text(
            "❌ Eroare la obținerea știrilor. Încearcă din nou mai târziu."
        )


# === RAPORT COMPLET ===

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /raport - generează raport complet"""
    await update.message.reply_text("📊 *Se generează raportul complet...*", parse_mode=ParseMode.MARKDOWN)
    
    try:
        # 1. Prețuri metale
        prices = await prices_fetcher.get_all_prices()
        price_msg = format_price_message(prices)
        await update.message.reply_text(price_msg, parse_mode=ParseMode.MARKDOWN)
        
        await asyncio.sleep(0.5)
        
        # 2. Top ETF-uri (cele mai active)
        etf_prices = await prices_fetcher.get_etf_prices()
        # Sortăm după variație absolută
        sorted_etfs = dict(sorted(
            etf_prices.items(), 
            key=lambda x: abs(x[1].get('change_pct', 0)), 
            reverse=True
        )[:10])  # Top 10
        
        etf_msg = "📈 *TOP 10 ETF-URI (după variație)*\n\n"
        for symbol, data in sorted_etfs.items():
            change = data.get('change_pct', 0)
            trend = "🔺" if change > 0 else "🔻" if change < 0 else "➖"
            etf_msg += f"`{symbol}` ({data.get('metal', 'N/A')}): ${data.get('price', 0):.2f} {trend} {change:+.2f}%\n"
        
        await update.message.reply_text(etf_msg, parse_mode=ParseMode.MARKDOWN)
        
        await asyncio.sleep(0.5)
        
        # 3. Știri importante
        news_list = await news_aggregator.fetch_all_news(hours_back=24)
        alerts = news_aggregator.get_alerts(news_list)
        
        if alerts:
            alerts_msg = "🚨 *ALERTE ȘTIRI (ultimele 24h)*\n\n"
            for news in alerts[:5]:
                alerts_msg += f"• {news.title[:60]}...\n"
                alerts_msg += f"  _{', '.join(news.metals_mentioned) if news.metals_mentioned else 'General'}_\n\n"
            await update.message.reply_text(alerts_msg, parse_mode=ParseMode.MARKDOWN)
        
        # 4. Sumar final
        summary = """
📋 *SUMAR RAPORT*

"""
        # Calculăm tendința generală
        metal_changes = [
            prices.get('metals', {}).get(m, {}).get('change_pct', 0) 
            for m in ['XAU', 'XAG', 'XCU']
        ]
        avg_change = sum(metal_changes) / len(metal_changes) if metal_changes else 0
        
        if avg_change > 1:
            summary += "🟢 *Tendință generală: POZITIVĂ*\n"
            summary += "Metalele prețioase sunt în creștere.\n"
        elif avg_change < -1:
            summary += "🔴 *Tendință generală: NEGATIVĂ*\n"
            summary += "Metalele prețioase sunt în scădere.\n"
        else:
            summary += "⚪ *Tendință generală: NEUTRĂ*\n"
            summary += "Piața este stabilă.\n"
        
        summary += f"\n_Raport generat la {datetime.now().strftime('%Y-%m-%d %H:%M')}_"
        
        await update.message.reply_text(summary, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        logger.error(f"Eroare la generarea raportului: {e}")
        await update.message.reply_text(
            "❌ Eroare la generarea raportului. Încearcă din nou."
        )


# === SETĂRI ===

async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /setari"""
    user = db.get_user(update.effective_chat.id)
    
    if not user:
        await update.message.reply_text("❌ Utilizator negăsit. Folosește /start")
        return
    
    daily_status = "✅ Activ" if user.get('daily_report') else "❌ Inactiv"
    alerts_status = "✅ Active" if user.get('instant_alerts') else "❌ Inactive"
    
    keyboard = [
        [
            InlineKeyboardButton(
                f"📊 Raport zilnic: {daily_status}", 
                callback_data="toggle_daily"
            )
        ],
        [
            InlineKeyboardButton(
                f"🚨 Alerte instant: {alerts_status}", 
                callback_data="toggle_alerts"
            )
        ],
        [
            InlineKeyboardButton("📋 Metalele mele", callback_data="my_metals"),
            InlineKeyboardButton("📈 ETF-urile mele", callback_data="my_etfs")
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    settings_text = f"""
⚙️ *SETĂRI*

👤 Utilizator: {user.get('first_name', 'N/A')}
📊 Raport zilnic: {daily_status}
🚨 Alerte instant: {alerts_status}
⏰ Ora raport: {DAILY_REPORT_HOUR}:00

_Apasă butoanele pentru a modifica setările._
"""
    
    await update.message.reply_text(
        settings_text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=reply_markup
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru butoanele inline"""
    query = update.callback_query
    await query.answer()
    
    chat_id = query.message.chat.id
    data = query.data
    
    if data == "toggle_daily":
        user = db.get_user(chat_id)
        new_value = not user.get('daily_report', True)
        db.update_user_preferences(chat_id, daily_report=new_value)
        status = "activat" if new_value else "dezactivat"
        await query.edit_message_text(
            f"✅ Raportul zilnic a fost {status}.\n\nFolosește /setari pentru mai multe opțiuni.",
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif data == "toggle_alerts":
        user = db.get_user(chat_id)
        new_value = not user.get('instant_alerts', True)
        db.update_user_preferences(chat_id, instant_alerts=new_value)
        status = "activate" if new_value else "dezactivate"
        await query.edit_message_text(
            f"✅ Alertele instant au fost {status}.\n\nFolosește /setari pentru mai multe opțiuni.",
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif data == "my_metals":
        user = db.get_user(chat_id)
        metals = db.get_user_metals(user['user_id'])
        
        if metals:
            text = "📋 *Metalele tale monitorizate:*\n\n"
            for m in metals:
                info = METALS.get(m['metal']) or SPECIAL_METALS.get(m['metal'], {})
                emoji = info.get('emoji', '🔸')
                name = info.get('name', m['metal'])
                text += f"{emoji} {name} (alertă la ±{m['alert_threshold']}%)\n"
        else:
            text = "Nu ai metale configurate. Folosește /start pentru configurare implicită."
        
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN)
    
    elif data == "my_etfs":
        text = "📈 *ETF-uri disponibile pentru monitorizare:*\n\n"
        for symbol, info in list(ETFS.items())[:15]:  # Primele 15
            text += f"`{symbol}` - {info['name']} ({info['metal']})\n"
        text += "\n_Folosește /etf pentru a vedea prețurile._"
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN)


async def alerts_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler pentru /alerte on/off"""
    if not context.args:
        user = db.get_user(update.effective_chat.id)
        status = "active" if user and user.get('instant_alerts') else "inactive"
        await update.message.reply_text(
            f"🚨 Alertele instant sunt *{status}*.\n\n"
            f"Folosește `/alerte on` sau `/alerte off` pentru a schimba.",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    action = context.args[0].lower()
    if action in ['on', 'da', 'yes', 'activ']:
        db.update_user_preferences(update.effective_chat.id, instant_alerts=True)
        await update.message.reply_text("✅ Alertele instant au fost *activate*.", parse_mode=ParseMode.MARKDOWN)
    elif action in ['off', 'nu', 'no', 'inactiv']:
        db.update_user_preferences(update.effective_chat.id, instant_alerts=False)
        await update.message.reply_text("✅ Alertele instant au fost *dezactivate*.", parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text("❓ Folosește `/alerte on` sau `/alerte off`.", parse_mode=ParseMode.MARKDOWN)


# === FUNCȚII DE PROGRAMARE ===

async def send_daily_report(context: ContextTypes.DEFAULT_TYPE):
    """Trimite raportul zilnic tuturor utilizatorilor abonați"""
    logger.info("Trimit raportul zilnic...")
    
    try:
        # Obținem datele
        prices = await prices_fetcher.get_all_prices()
        price_msg = format_price_message(prices)
        
        news_list = await news_aggregator.fetch_all_news(hours_back=24)
        news_msg = format_news_message(news_list[:5], max_items=5)
        
        report = f"""
🌅 *RAPORT ZILNIC - {datetime.now().strftime('%d %B %Y')}*

{price_msg}

{news_msg}

_Comandă /raport pentru raport complet._
"""
        
        # Obținem utilizatorii abonați
        chat_ids = db.get_users_for_daily_report()
        
        for chat_id in chat_ids:
            try:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=report,
                    parse_mode=ParseMode.MARKDOWN,
                    disable_web_page_preview=True
                )
                await asyncio.sleep(0.1)  # Evităm rate limiting
            except Exception as e:
                logger.warning(f"Nu am putut trimite raportul către {chat_id}: {e}")
        
        logger.info(f"Raport zilnic trimis la {len(chat_ids)} utilizatori")
        
    except Exception as e:
        logger.error(f"Eroare la trimiterea raportului zilnic: {e}")


async def check_news_alerts(context: ContextTypes.DEFAULT_TYPE):
    """Verifică știrile noi și trimite alerte"""
    logger.debug("Verific știri noi pentru alerte...")
    
    try:
        news_list = await news_aggregator.fetch_all_news(hours_back=2)
        alerts = news_aggregator.get_alerts(news_list)
        
        if not alerts:
            return
        
        # Obținem utilizatorii care vor alerte
        chat_ids = db.get_users_for_alerts()
        
        for news in alerts[:3]:  # Max 3 alerte odată
            # Verificăm dacă știrea a fost deja trimisă
            if db.is_news_seen(news.link):
                continue
            
            db.mark_news_seen(news.link, news.title)
            
            alert_msg = format_alert_message(news)
            interpretation = generate_interpretation(news)
            
            full_msg = alert_msg
            if interpretation:
                full_msg += f"\n💡 *Interpretare:*\n{interpretation}"
            
            for chat_id in chat_ids:
                try:
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=full_msg,
                        parse_mode=ParseMode.MARKDOWN,
                        disable_web_page_preview=True
                    )
                    await asyncio.sleep(0.1)
                except Exception as e:
                    logger.warning(f"Nu am putut trimite alerta către {chat_id}: {e}")
        
    except Exception as e:
        logger.error(f"Eroare la verificarea alertelor: {e}")


async def check_price_alerts(context: ContextTypes.DEFAULT_TYPE):
    """Verifică variațiile de preț și trimite alerte"""
    logger.debug("Verific variații de preț...")
    
    try:
        prices = await prices_fetcher.get_all_prices()
        
        # Verificăm variațiile
        alerts = []
        
        for symbol, data in prices.get('metals', {}).items():
            change = abs(data.get('change_pct', 0))
            threshold = ALERT_THRESHOLDS.get(symbol, 2.0)
            
            if change >= threshold:
                metal_info = METALS.get(symbol, {})
                alerts.append({
                    'symbol': symbol,
                    'name': metal_info.get('name', symbol),
                    'emoji': metal_info.get('emoji', '🔸'),
                    'price': data.get('price', 0),
                    'change': data.get('change_pct', 0),
                })
        
        if not alerts:
            return
        
        # Construim mesajul
        alert_msg = "🚨 *ALERTĂ VARIAȚIE PREȚ*\n\n"
        for a in alerts:
            trend = "🔺 CREȘTE" if a['change'] > 0 else "🔻 SCADE"
            alert_msg += f"{a['emoji']} *{a['name']}*: ${a['price']:,.2f}\n"
            alert_msg += f"   {trend} cu {abs(a['change']):.2f}%\n\n"
        
        alert_msg += f"_Alertă generată la {datetime.now().strftime('%H:%M')}_"
        
        # Trimitem la utilizatori
        chat_ids = db.get_users_for_alerts()
        
        for chat_id in chat_ids:
            try:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=alert_msg,
                    parse_mode=ParseMode.MARKDOWN
                )
            except Exception as e:
                logger.warning(f"Nu am putut trimite alerta de preț către {chat_id}: {e}")
        
    except Exception as e:
        logger.error(f"Eroare la verificarea prețurilor: {e}")


# === MAIN ===

def main():
    """Funcția principală"""
    if TELEGRAM_BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("❌ EROARE: Configurează TELEGRAM_BOT_TOKEN în config.py!")
        print("   Obține un token de la @BotFather pe Telegram")
        return
    
    # Creăm aplicația
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Adăugăm handlere pentru comenzi
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("preturi", prices_command))
    application.add_handler(CommandHandler("etf", etf_command))
    application.add_handler(CommandHandler("stiri", news_command))
    application.add_handler(CommandHandler("raport", report_command))
    application.add_handler(CommandHandler("setari", settings_command))
    application.add_handler(CommandHandler("alerte", alerts_command))
    
    # Handler pentru butoane
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Programăm raportul zilnic
    job_queue = application.job_queue
    
    # Raport zilnic la ora configurată (folosim timezone local)
    report_time = time(hour=DAILY_REPORT_HOUR, minute=DAILY_REPORT_MINUTE)
    job_queue.run_daily(
        send_daily_report,
        time=report_time,
        name="daily_report"
    )
    
    # Verificare știri la fiecare 30 minute
    job_queue.run_repeating(
        check_news_alerts,
        interval=NEWS_CHECK_INTERVAL * 60,  # Convertim în secunde
        first=60,  # Prima verificare după 1 minut
        name="news_alerts"
    )
    
    # Verificare prețuri la fiecare oră (în timpul orelor de piață)
    job_queue.run_repeating(
        check_price_alerts,
        interval=3600,  # 1 oră
        first=300,  # Prima verificare după 5 minute
        name="price_alerts"
    )
    
    logger.info("🚀 MetalsBot pornit!")
    logger.info(f"📊 Raport zilnic programat la {DAILY_REPORT_HOUR}:{DAILY_REPORT_MINUTE:02d}")
    logger.info(f"🚨 Verificare știri la fiecare {NEWS_CHECK_INTERVAL} minute")
    
    # Pornim botul
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
