"""
Yahoo Finance Data Connector
Free, reliable source for global market data
"""

import yfinance as yf
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from services.base_connector import BaseDataConnector, ConnectorStatus
from models.market_data import (
    OHLCVData, Quote, Timeframe, MarketType, IndexData
)

logger = logging.getLogger(__name__)


class YahooFinanceConnector(BaseDataConnector):
    """Yahoo Finance data connector"""
    
    # Timeframe mapping
    TIMEFRAME_MAP = {
        Timeframe.ONE_MIN: "1m",
        Timeframe.FIVE_MIN: "5m",
        Timeframe.FIFTEEN_MIN: "15m",
        Timeframe.THIRTY_MIN: "30m",
        Timeframe.ONE_HOUR: "1h",
        Timeframe.ONE_DAY: "1d",
        Timeframe.ONE_WEEK: "1wk",
        Timeframe.ONE_MONTH: "1mo"
    }
    
    # Major indices mapping
    INDICES = {
        "NIFTY 50": "^NSEI",
        "NIFTY BANK": "^NSEBANK",
        "SENSEX": "^BSESN",
        "S&P 500": "^GSPC",
        "NASDAQ": "^IXIC",
        "DOW JONES": "^DJI",
        "FTSE 100": "^FTSE",
        "DAX": "^GDAXI",
        "NIKKEI 225": "^N225"
    }
    
    def __init__(self, config: dict = None):
        super().__init__("YahooFinance", config)
        self.rate_limit_delay = 0.5  # Yahoo is generous with rate limits
    
    async def connect(self) -> bool:
        """Yahoo Finance doesn't require explicit connection"""
        try:
            # Test connection with a simple quote
            test = yf.Ticker("AAPL")
            _ = test.info
            self.status = ConnectorStatus.CONNECTED
            logger.info(f"{self.name}: Connected successfully")
            return True
        except Exception as e:
            logger.error(f"{self.name}: Connection failed: {e}")
            self.status = ConnectorStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Yahoo Finance doesn't require explicit disconnection"""
        self.status = ConnectorStatus.DISCONNECTED
        return True
    
    async def get_quote(self, symbol: str) -> Optional[Quote]:
        """Get real-time quote from Yahoo Finance"""
        await self._rate_limit()
        
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            hist = ticker.history(period="2d")
            
            if hist.empty:
                logger.warning(f"{self.name}: No data for {symbol}")
                return None
            
            latest = hist.iloc[-1]
            previous = hist.iloc[-2] if len(hist) > 1 else latest
            
            quote = Quote(
                symbol=symbol,
                price=float(latest['Close']),
                change=float(latest['Close'] - previous['Close']),
                change_percent=float((latest['Close'] - previous['Close']) / previous['Close'] * 100),
                volume=int(latest['Volume']),
                high=float(latest['High']),
                low=float(latest['Low']),
                open=float(latest['Open']),
                previous_close=float(previous['Close']),
                timestamp=latest.name.to_pydatetime(),
                market_type=MarketType.EQUITY
            )
            
            return quote
            
        except Exception as e:
            logger.error(f"{self.name}: Failed to get quote for {symbol}: {e}")
            return None
    
    async def get_historical_data(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        """Get historical OHLCV data from Yahoo Finance"""
        await self._rate_limit()
        
        try:
            ticker = yf.Ticker(symbol)
            
            # Determine period or date range
            if start_date and end_date:
                hist = ticker.history(
                    start=start_date,
                    end=end_date,
                    interval=self.TIMEFRAME_MAP.get(timeframe, "1d")
                )
            else:
                # Use period-based fetch
                period_map = {
                    Timeframe.ONE_MIN: "7d",
                    Timeframe.FIVE_MIN: "60d",
                    Timeframe.FIFTEEN_MIN: "60d",
                    Timeframe.THIRTY_MIN: "60d",
                    Timeframe.ONE_HOUR: "730d",
                    Timeframe.ONE_DAY: "max",
                    Timeframe.ONE_WEEK: "max",
                    Timeframe.ONE_MONTH: "max"
                }
                hist = ticker.history(
                    period=period_map.get(timeframe, "1y"),
                    interval=self.TIMEFRAME_MAP.get(timeframe, "1d")
                )
            
            if hist.empty:
                logger.warning(f"{self.name}: No historical data for {symbol}")
                return []
            
            # Convert to OHLCVData
            ohlcv_list = []
            for timestamp, row in hist.iterrows():
                ohlcv = OHLCVData(
                    timestamp=timestamp.to_pydatetime(),
                    open=float(row['Open']),
                    high=float(row['High']),
                    low=float(row['Low']),
                    close=float(row['Close']),
                    volume=int(row['Volume'])
                )
                ohlcv_list.append(ohlcv)
            
            # Apply limit
            if limit and len(ohlcv_list) > limit:
                ohlcv_list = ohlcv_list[-limit:]
            
            logger.info(f"{self.name}: Fetched {len(ohlcv_list)} candles for {symbol}")
            return ohlcv_list
            
        except Exception as e:
            logger.error(f"{self.name}: Failed to get historical data for {symbol}: {e}")
            return []
    
    async def get_indices(self) -> List[IndexData]:
        """Get major indices data"""
        await self._rate_limit()
        
        indices_data = []
        
        for name, symbol in self.INDICES.items():
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period="2d")
                
                if hist.empty:
                    continue
                
                latest = hist.iloc[-1]
                previous = hist.iloc[-2] if len(hist) > 1 else latest
                
                index_data = IndexData(
                    name=name,
                    symbol=symbol,
                    value=float(latest['Close']),
                    change=float(latest['Close'] - previous['Close']),
                    change_percent=float((latest['Close'] - previous['Close']) / previous['Close'] * 100),
                    timestamp=latest.name.to_pydatetime()
                )
                
                indices_data.append(index_data)
                
            except Exception as e:
                logger.warning(f"{self.name}: Failed to get index {name}: {e}")
                continue
        
        logger.info(f"{self.name}: Fetched {len(indices_data)} indices")
        return indices_data
    
    async def search_symbols(self, query: str) -> List[dict]:
        """Search for symbols (limited functionality with yfinance)"""
        # Note: yfinance doesn't have built-in search, this is a placeholder
        # In production, you'd use a dedicated API or scraping
        return []
