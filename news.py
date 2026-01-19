"""
Modul pentru obținerea și analiza știrilor despre metale
"""

import aiohttp
import asyncio
import feedparser
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from dataclasses import dataclass
from config import RSS_FEEDS, ALERT_KEYWORDS

logger = logging.getLogger(__name__)


@dataclass
class NewsItem:
    """Structură pentru o știre"""
    title: str
    summary: str
    link: str
    published: datetime
    source: str
    relevance_score: int = 0
    metals_mentioned: List[str] = None
    is_alert: bool = False
    sentiment: str = "neutral"  # positive, negative, neutral
    
    def __post_init__(self):
        if self.metals_mentioned is None:
            self.metals_mentioned = []


class NewsAggregator:
    """Agregator de știri din multiple surse"""
    
    def __init__(self):
        self.seen_urls = set()  # Pentru a evita duplicatele
        self.cache = []
        self.cache_time = None
        self.cache_duration = timedelta(minutes=15)
    
    async def fetch_all_news(self, hours_back: int = 24) -> List[NewsItem]:
        """Obține știri din toate sursele"""
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        all_news = []
        
        tasks = [
            self._fetch_rss_feed(name, url)
            for name, url in RSS_FEEDS.items()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Eroare la obținerea știrilor: {result}")
                continue
            all_news.extend(result)
        
        # Filtrăm după timp și eliminăm duplicatele
        filtered_news = []
        for news in all_news:
            if news.link in self.seen_urls:
                continue
            if news.published < cutoff_time:
                continue
            
            self.seen_urls.add(news.link)
            
            # Analizăm știrea
            self._analyze_news(news)
            filtered_news.append(news)
        
        # Sortăm după relevanță și timp
        filtered_news.sort(key=lambda x: (x.relevance_score, x.published), reverse=True)
        
        return filtered_news
    
    async def _fetch_rss_feed(self, name: str, url: str) -> List[NewsItem]:
        """Obține știri dintr-un feed RSS"""
        news_items = []
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        content = await response.text()
                        feed = feedparser.parse(content)
                        
                        for entry in feed.entries:
                            try:
                                # Parsăm data publicării
                                published = datetime.now()
                                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                                    published = datetime(*entry.published_parsed[:6])
                                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                                    published = datetime(*entry.updated_parsed[:6])
                                
                                # Extragem sumarul
                                summary = ""
                                if hasattr(entry, 'summary'):
                                    summary = self._clean_html(entry.summary)
                                elif hasattr(entry, 'description'):
                                    summary = self._clean_html(entry.description)
                                
                                news_item = NewsItem(
                                    title=entry.title if hasattr(entry, 'title') else "Fără titlu",
                                    summary=summary[:500],  # Limităm la 500 caractere
                                    link=entry.link if hasattr(entry, 'link') else "",
                                    published=published,
                                    source=name
                                )
                                
                                news_items.append(news_item)
                                
                            except Exception as e:
                                logger.warning(f"Eroare la parsarea știrii: {e}")
                                continue
        
        except asyncio.TimeoutError:
            logger.warning(f"Timeout la feed-ul {name}")
        except Exception as e:
            logger.warning(f"Eroare la feed-ul {name}: {e}")
        
        return news_items
    
    def _clean_html(self, text: str) -> str:
        """Elimină tag-urile HTML din text"""
        clean = re.sub(r'<[^>]+>', '', text)
        clean = re.sub(r'\s+', ' ', clean)
        return clean.strip()
    
    def _analyze_news(self, news: NewsItem):
        """Analizează o știre pentru relevanță și sentiment"""
        text = f"{news.title} {news.summary}".lower()
        
        # Detectăm metalele menționate
        metal_keywords = {
            "Aur": ["gold", "aur", "xau", "bullion"],
            "Argint": ["silver", "argint", "xag"],
            "Cupru": ["copper", "cupru", "xcu"],
            "Platină": ["platinum", "platina", "xpt"],
            "Paladiu": ["palladium", "paladiu", "xpd"],
            "Uraniu": ["uranium", "uraniu", "nuclear", "reactor"],
            "Litiu": ["lithium", "litiu", "battery", "ev", "electric vehicle"],
        }
        
        for metal, keywords in metal_keywords.items():
            if any(kw in text for kw in keywords):
                news.metals_mentioned.append(metal)
        
        # Calculăm scorul de relevanță
        news.relevance_score = len(news.metals_mentioned) * 2
        
        # Verificăm dacă e o alertă importantă
        for keyword in ALERT_KEYWORDS:
            if keyword.lower() in text:
                news.relevance_score += 3
                news.is_alert = True
        
        # Analizăm sentimentul (simplu)
        positive_words = [
            "surge", "rally", "gain", "rise", "jump", "soar", "boom",
            "bullish", "optimistic", "growth", "demand", "recovery"
        ]
        negative_words = [
            "crash", "drop", "fall", "decline", "plunge", "sink",
            "bearish", "pessimistic", "recession", "crisis", "collapse"
        ]
        
        positive_count = sum(1 for w in positive_words if w in text)
        negative_count = sum(1 for w in negative_words if w in text)
        
        if positive_count > negative_count:
            news.sentiment = "positive"
        elif negative_count > positive_count:
            news.sentiment = "negative"
        else:
            news.sentiment = "neutral"
    
    def get_alerts(self, news_list: List[NewsItem]) -> List[NewsItem]:
        """Returnează doar știrile importante (alerte)"""
        return [n for n in news_list if n.is_alert]
    
    def filter_by_metal(self, news_list: List[NewsItem], metal: str) -> List[NewsItem]:
        """Filtrează știrile după metal"""
        return [n for n in news_list if metal in n.metals_mentioned]


def format_news_message(news_list: List[NewsItem], max_items: int = 5) -> str:
    """Formatează știrile pentru afișare în Telegram"""
    if not news_list:
        return "📰 Nu sunt știri noi relevante în acest moment."
    
    lines = [
        "📰 *ULTIMELE ȘTIRI*",
        f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        ""
    ]
    
    for i, news in enumerate(news_list[:max_items], 1):
        # Emoji pentru sentiment
        sentiment_emoji = {
            "positive": "🟢",
            "negative": "🔴",
            "neutral": "⚪"
        }.get(news.sentiment, "⚪")
        
        # Emoji pentru alertă
        alert_mark = "🚨 " if news.is_alert else ""
        
        # Metalele menționate
        metals = ", ".join(news.metals_mentioned) if news.metals_mentioned else "General"
        
        # Timpul de când a fost publicată
        time_ago = datetime.now() - news.published
        if time_ago.days > 0:
            time_str = f"{time_ago.days}z"
        elif time_ago.seconds >= 3600:
            time_str = f"{time_ago.seconds // 3600}h"
        else:
            time_str = f"{time_ago.seconds // 60}m"
        
        lines.append(f"{alert_mark}{sentiment_emoji} *{news.title[:80]}*")
        lines.append(f"   📍 {metals} | ⏰ {time_str} | 📡 {news.source}")
        
        if news.summary:
            summary_short = news.summary[:150] + "..." if len(news.summary) > 150 else news.summary
            lines.append(f"   _{summary_short}_")
        
        lines.append(f"   🔗 [Citește mai mult]({news.link})")
        lines.append("")
    
    if len(news_list) > max_items:
        lines.append(f"_...și încă {len(news_list) - max_items} știri. Folosește /stiri [metal] pentru filtrare._")
    
    return "\n".join(lines)


def format_alert_message(news: NewsItem) -> str:
    """Formatează o alertă pentru notificare instant"""
    sentiment_emoji = {
        "positive": "🟢 POZITIV",
        "negative": "🔴 NEGATIV",
        "neutral": "⚪ NEUTRU"
    }.get(news.sentiment, "⚪ NEUTRU")
    
    metals = ", ".join(news.metals_mentioned) if news.metals_mentioned else "General"
    
    message = f"""
🚨 *ALERTĂ ȘTIRI IMPORTANTE*

📰 *{news.title}*

{news.summary[:300]}{"..." if len(news.summary) > 300 else ""}

📊 Sentiment: {sentiment_emoji}
📍 Metale: {metals}
📡 Sursă: {news.source}
🔗 [Citește articolul complet]({news.link})

_Alertă generată automat de MetalsBot_
"""
    return message


def generate_interpretation(news: NewsItem) -> str:
    """Generează o interpretare simplă a știrii"""
    text = f"{news.title} {news.summary}".lower()
    
    interpretations = []
    
    # Analizăm contextul
    if "fed" in text or "federal reserve" in text or "interest rate" in text:
        if "hike" in text or "raise" in text or "increase" in text:
            interpretations.append("⚠️ Creșterea dobânzilor tinde să fie negativă pentru aur (inversă cu dolarul)")
        elif "cut" in text or "lower" in text or "decrease" in text:
            interpretations.append("💡 Scăderea dobânzilor tinde să fie pozitivă pentru metale prețioase")
    
    if "inflation" in text:
        if "rise" in text or "surge" in text or "high" in text:
            interpretations.append("💡 Inflația ridicată stimulează cererea de aur ca protecție")
    
    if "china" in text:
        if "demand" in text or "import" in text:
            interpretations.append("💡 Cererea din China poate susține prețurile metalelor industriale")
    
    if "ev" in text or "electric vehicle" in text or "battery" in text:
        interpretations.append("💡 Creșterea EV stimulează cererea de litiu și cupru")
    
    if "nuclear" in text or "reactor" in text:
        if "new" in text or "build" in text or "expand" in text:
            interpretations.append("💡 Expansiunea nucleară susține prețul uraniului")
    
    if "supply" in text and ("shortage" in text or "disruption" in text or "deficit" in text):
        interpretations.append("⚠️ Problemele de aprovizionare pot duce la creșterea prețurilor")
    
    if "sanctions" in text or "tariff" in text:
        interpretations.append("⚠️ Sancțiunile/tarifele pot afecta lanțurile de aprovizionare")
    
    if not interpretations:
        return "📊 _Urmărește evoluția pieței pentru mai mult context._"
    
    return "\n".join(interpretations)
