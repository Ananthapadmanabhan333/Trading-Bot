"""
Alpha Vantage Data Connector
Premium data source with excellent API coverage
"""

import aiohttp
from typing import List, Optional
from datetime import datetime
import logging

from app.config import settings
from services.base_connector import BaseDataConnector, ConnectorStatus
from models.market_data import (
    OHLCVData, Quote, Timeframe, MarketType, IndexData
)

logger = logging.getLogger(__name__)


class AlphaVantageConnector(BaseDataConnector):
    """Alpha Vantage data connector"""
    
    BASE_URL = "https://www.alphavantage.co/query"
    
    # Timeframe mapping
    TIMEFRAME_MAP = {
        Timeframe.ONE_MIN: "1min",
        Timeframe.FIVE_MIN: "5min",
        Timeframe.FIFTEEN_MIN: "15min",
        Timeframe.THIRTY_MIN: "30min",
        Timeframe.ONE_HOUR: "60min",
        Timeframe.ONE_DAY: "daily",
        Timeframe.ONE_WEEK: "weekly",
        Timeframe.ONE_MONTH: "monthly"
    }
    
    def __init__(self, config: dict = None):
        super().__init__("AlphaVantage", config)
        self.api_key = config.get("api_key") if config else settings.ALPHA_VANTAGE_API_KEY
        self.rate_limit_delay = 12.0  # Free tier: 5 calls/minute
        self.session = None
        
        if not self.api_key:
            logger.warning(f"{self.name}: No API key provided")
    
    async def connect(self) -> bool:
        """Initialize HTTP session"""
        try:
            self.session = aiohttp.ClientSession()
            self.status = ConnectorStatus.CONNECTED
            logger.info(f"{self.name}: Connected successfully")
            return True
        except Exception as e:
            logger.error(f"{self.name}: Connection failed: {e}")
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Close HTTP session"""
        if self.session:
            await self.session.close()
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def _make_request(self, params: dict) -> Optional[dict]:
        """Make API request with error handling"""
        if not self.session:
            await self.connect()
        
        params["apikey"] = self.api_key
        
        try:
            await self._rate_limit()
            
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Check for API errors
                    if "Error Message" in data:
                        logger.error(f"{self.name}: API error: {data['Error Message']}")
                        return None
                    
                    if "Note" in data:
                        logger.warning(f"{self.name}: Rate limit hit")
                        self.status = ConnectorStatus.RATE_LIMITED
                        return None
                    
                    return data
                else:
                    logger.error(f"{self.name}: HTTP {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"{self.name}: Request failed: {e}")
            return None
    
    async def get_quote(self, symbol: str) -> Optional[Quote]:
        """Get real-time quote from Alpha Vantage"""
        params = {
            "function": "GLOBAL_QUOTE",
            "symbol": symbol
        }
        
        data = await self._make_request(params)
        
        if not data or "Global Quote" not in data:
            return None
        
        quote_data = data["Global Quote"]
        
        if not quote_data:
            return None
        
        try:
            price = float(quote_data.get("05. price", 0))
            change = float(quote_data.get("09. change", 0))
            change_percent = float(quote_data.get("10. change percent", "0").replace("%", ""))
            
            quote = Quote(
                symbol=symbol,
                price=price,
                change=change,
                change_percent=change_percent,
                volume=int(quote_data.get("06. volume", 0)),
                high=float(quote_data.get("03. high", 0)),
                low=float(quote_data.get("04. low", 0)),
                open=float(quote_data.get("02. open", 0)),
                previous_close=float(quote_data.get("08. previous close", 0)),
                timestamp=datetime.now(),
                market_type=MarketType.EQUITY
            )
            
            return quote
            
        except Exception as e:
            logger.error(f"{self.name}: Failed to parse quote for {symbol}: {e}")
            return None
    
    async def get_historical_data(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        """Get historical OHLCV data from Alpha Vantage"""
        
        # Determine function based on timeframe
        if timeframe in [Timeframe.ONE_MIN, Timeframe.FIVE_MIN, 
                        Timeframe.FIFTEEN_MIN, Timeframe.THIRTY_MIN, Timeframe.ONE_HOUR]:
            function = "TIME_SERIES_INTRADAY"
            interval = self.TIMEFRAME_MAP[timeframe]
            params = {
                "function": function,
                "symbol": symbol,
                "interval": interval,
                "outputsize": "full"
            }
        elif timeframe == Timeframe.ONE_DAY:
            function = "TIME_SERIES_DAILY"
            params = {
                "function": function,
                "symbol": symbol,
                "outputsize": "full"
            }
        elif timeframe == Timeframe.ONE_WEEK:
            function = "TIME_SERIES_WEEKLY"
            params = {
                "function": function,
                "symbol": symbol
            }
        elif timeframe == Timeframe.ONE_MONTH:
            function = "TIME_SERIES_MONTHLY"
            params = {
                "function": function,
                "symbol": symbol
            }
        else:
            logger.error(f"{self.name}: Unsupported timeframe {timeframe}")
            return []
        
        data = await self._make_request(params)
        
        if not data:
            return []
        
        # Find the time series key
        time_series_key = None
        for key in data.keys():
            if "Time Series" in key:
                time_series_key = key
                break
        
        if not time_series_key:
            logger.warning(f"{self.name}: No time series data for {symbol}")
            return []
        
        time_series = data[time_series_key]
        
        ohlcv_list = []
        for timestamp_str, values in time_series.items():
            try:
                timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S") \
                    if " " in timestamp_str else datetime.strptime(timestamp_str, "%Y-%m-%d")
                
                # Filter by date range if provided
                if start_date and timestamp < start_date:
                    continue
                if end_date and timestamp > end_date:
                    continue
                
                ohlcv = OHLCVData(
                    timestamp=timestamp,
                    open=float(values.get("1. open", 0)),
                    high=float(values.get("2. high", 0)),
                    low=float(values.get("3. low", 0)),
                    close=float(values.get("4. close", 0)),
                    volume=int(values.get("5. volume", 0))
                )
                ohlcv_list.append(ohlcv)
                
            except Exception as e:
                logger.warning(f"{self.name}: Failed to parse candle: {e}")
                continue
        
        # Sort by timestamp and apply limit
        ohlcv_list.sort(key=lambda x: x.timestamp)
        if limit and len(ohlcv_list) > limit:
            ohlcv_list = ohlcv_list[-limit:]
        
        logger.info(f"{self.name}: Fetched {len(ohlcv_list)} candles for {symbol}")
        return ohlcv_list
    
    async def get_indices(self) -> List[IndexData]:
        """Get major indices data"""
        # Alpha Vantage doesn't have a dedicated indices endpoint
        # Would need to query individual index symbols
        logger.warning(f"{self.name}: Indices not implemented")
        return []
    
    async def search_symbols(self, query: str) -> List[dict]:
        """Search for symbols"""
        params = {
            "function": "SYMBOL_SEARCH",
            "keywords": query
        }
        
        data = await self._make_request(params)
        
        if not data or "bestMatches" not in data:
            return []
        
        results = []
        for match in data["bestMatches"]:
            results.append({
                "symbol": match.get("1. symbol"),
                "name": match.get("2. name"),
                "type": match.get("3. type"),
                "region": match.get("4. region"),
                "currency": match.get("8. currency")
            })
        
        return results
