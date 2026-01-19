"""
Modul pentru obținerea prețurilor metalelor și ETF-urilor
"""

import aiohttp
import asyncio
from datetime import datetime
from typing import Dict, List
import logging

from config import METALS, SPECIAL_METALS, ETFS

logger = logging.getLogger(__name__)


class PricesFetcher:
    """Clasă pentru obținerea prețurilor"""
    
    def __init__(self):
        self.timeout = aiohttp.ClientTimeout(total=15)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    
    async def get_metal_prices(self) -> Dict:
        """Obține prețurile metalelor de la Yahoo Finance"""
        prices = {}
        
        yahoo_symbols = {
            "GC=F": "XAU",
            "SI=F": "XAG",
            "PL=F": "XPT",
            "PA=F": "XPD",
            "HG=F": "XCU",
        }
        
        try:
            connector = aiohttp.TCPConnector(ssl=False)
            async with aiohttp.ClientSession(
                timeout=self.timeout, 
                headers=self.headers,
                connector=connector
            ) as session:
                for yahoo_symbol, metal_symbol in yahoo_symbols.items():
                    try:
                        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}?interval=1d&range=2d"
                        
                        async with session.get(url) as response:
                            if response.status == 200:
                                data = await response.json()
                                result = data.get("chart", {}).get("result", [])
                                
                                if result:
                                    meta = result[0].get("meta", {})
                                    current_price = meta.get("regularMarketPrice", 0)
                                    prev_close = meta.get("previousClose", current_price)
                                    
                                    change_pct = 0
                                    if prev_close and prev_close > 0:
                                        change_pct = ((current_price - prev_close) / prev_close) * 100
                                    
                                    prices[metal_symbol] = {
                                        "price": round(current_price, 2),
                                        "currency": "USD",
                                        "change_pct": round(change_pct, 2),
                                    }
                        
                        await asyncio.sleep(0.3)
                        
                    except Exception as e:
                        logger.warning(f"Error {yahoo_symbol}: {e}")
        
        except Exception as e:
            logger.error(f"Session error: {e}")
        
        return prices
    
    async def get_etf_prices(self, symbols: List[str] = None) -> Dict:
        """Obține prețurile ETF-urilor"""
        if symbols is None:
            symbols = list(ETFS.keys())[:15]
        
        prices = {}
        
        try:
            connector = aiohttp.TCPConnector(ssl=False)
            async with aiohttp.ClientSession(
                timeout=self.timeout,
                headers=self.headers,
                connector=connector
            ) as session:
                for symbol in symbols:
                    try:
                        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"
                        
                        async with session.get(url) as response:
                            if response.status == 200:
                                data = await response.json()
                                result = data.get("chart", {}).get("result", [])
                                
                                if result:
                                    meta = result[0].get("meta", {})
                                    current_price = meta.get("regularMarketPrice", 0)
                                    prev_close = meta.get("previousClose", current_price)
                                    
                                    change_pct = 0
                                    if prev_close and prev_close > 0:
                                        change_pct = ((current_price - prev_close) / prev_close) * 100
                                    
                                    prices[symbol] = {
                                        "price": round(current_price, 2),
                                        "change_pct": round(change_pct, 2),
                                        "name": ETFS.get(symbol, {}).get("name", symbol),
                                        "metal": ETFS.get(symbol, {}).get("metal", "N/A"),
                                    }
                        
                        await asyncio.sleep(0.2)
                        
                    except Exception as e:
                        logger.warning(f"Error ETF {symbol}: {e}")
        
        except Exception as e:
            logger.error(f"ETF error: {e}")
        
        return prices
    
    async def get_all_prices(self) -> Dict:
        """Obține toate prețurile"""
        metals = await self.get_metal_prices()
        return {"metals": metals, "special": {}}


def format_price_message(prices: Dict, include_etfs: bool = False) -> str:
    """Formatează prețurile pentru Telegram"""
    lines = [
        "📊 *PREȚURI METALE*",
        f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        ""
    ]
    
    metals_data = prices.get("metals", {})
    
    if not metals_data:
        lines.append("⚠️ Nu s-au putut obține prețurile. Încearcă din nou.")
        return "\n".join(lines)
    
    for symbol, data in metals_data.items():
        metal_info = METALS.get(symbol, {})
        emoji = metal_info.get("emoji", "🔸")
        name = metal_info.get("name", symbol)
        unit = metal_info.get("unit", "oz")
        
        price = data.get("price", 0)
        change = data.get("change_pct", 0)
        
        trend = "🔺" if change > 0 else "🔻" if change < 0 else "➖"
        change_str = f"{'+' if change > 0 else ''}{change:.2f}%"
        
        lines.append(f"{emoji} *{name}*: ${price:,.2f}/{unit} {trend} {change_str}")
    
    return "\n".join(lines)


def format_etf_message(etf_prices: Dict, metal_filter: str = None) -> str:
    """Formatează prețurile ETF-urilor"""
    lines = [
        "📈 *PREȚURI ETF-URI*",
        f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        ""
    ]
    
    if not etf_prices:
        lines.append("⚠️ Nu s-au putut obține prețurile ETF.")
        return "\n".join(lines)
    
    by_metal = {}
    for symbol, data in etf_prices.items():
        metal = data.get("metal", "Altele")
        if metal_filter and metal.lower() != metal_filter.lower():
            continue
        if metal not in by_metal:
            by_metal[metal] = []
        by_metal[metal].append((symbol, data))
    
    for metal, etfs in sorted(by_metal.items()):
        lines.append(f"*{metal}*")
        for symbol, data in etfs:
            price = data.get("price", 0)
            change = data.get("change_pct", 0)
            trend = "🔺" if change > 0 else "🔻" if change < 0 else "➖"
            change_str = f"{'+' if change > 0 else ''}{change:.2f}%"
            lines.append(f"  `{symbol}`: ${price:.2f} {trend} {change_str}")
        lines.append("")
    
    return "\n".join(lines)