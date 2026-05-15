"""
Base Data Connector
Abstract base class for all market data connectors
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import asyncio
from enum import Enum

from models.market_data import (
    OHLCVData, Quote, Timeframe, MarketType,
    OptionData, IndexData
)

logger = logging.getLogger(__name__)


class ConnectorStatus(str, Enum):
    """Connector status"""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class BaseDataConnector(ABC):
    """
    Abstract base class for market data connectors
    All data providers must implement this interface
    """
    
    def __init__(self, name: str, config: Dict[str, Any] = None):
        self.name = name
        self.config = config or {}
        self.status = ConnectorStatus.DISCONNECTED
        self.rate_limit_delay = 1.0  # seconds between requests
        self.max_retries = 3
        self.retry_delay = 5.0
        self.last_request_time = 0
        
        logger.info(f"Initialized {self.name} connector")
    
    async def _rate_limit(self):
        """Enforce rate limiting"""
        current_time = asyncio.get_event_loop().time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay - time_since_last_request)
        
        self.last_request_time = asyncio.get_event_loop().time()
    
    async def _retry_on_failure(self, func, *args, **kwargs):
        """Retry logic for failed requests"""
        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.warning(
                    f"{self.name}: Attempt {attempt + 1}/{self.max_retries} failed: {e}"
                )
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                else:
                    logger.error(f"{self.name}: All retry attempts failed")
                    raise
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to data source
        Returns True if successful
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """
        Close connection to data source
        Returns True if successful
        """
        pass
    
    @abstractmethod
    async def get_quote(self, symbol: str) -> Optional[Quote]:
        """
        Get real-time quote for a symbol
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE", "AAPL")
        
        Returns:
            Quote object or None if failed
        """
        pass
    
    @abstractmethod
    async def get_historical_data(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        """
        Get historical OHLCV data
        
        Args:
            symbol: Stock symbol
            timeframe: Candlestick timeframe
            start_date: Start date (optional)
            end_date: End date (optional)
            limit: Maximum number of candles
        
        Returns:
            List of OHLCV data
        """
        pass
    
    @abstractmethod
    async def get_indices(self) -> List[IndexData]:
        """
        Get major indices data
        
        Returns:
            List of index data
        """
        pass
    
    async def get_option_chain(
        self,
        symbol: str,
        expiry_date: Optional[datetime] = None
    ) -> List[OptionData]:
        """
        Get option chain data (optional, not all providers support this)
        
        Args:
            symbol: Underlying symbol
            expiry_date: Option expiry date
        
        Returns:
            List of option data
        """
        raise NotImplementedError(f"{self.name} does not support option chain data")
    
    async def search_symbols(self, query: str) -> List[Dict[str, str]]:
        """
        Search for symbols (optional)
        
        Args:
            query: Search query
        
        Returns:
            List of matching symbols with metadata
        """
        raise NotImplementedError(f"{self.name} does not support symbol search")
    
    def is_connected(self) -> bool:
        """Check if connector is connected"""
        return self.status == ConnectorStatus.CONNECTED
    
    def get_status(self) -> ConnectorStatus:
        """Get current connector status"""
        return self.status
    
    def __repr__(self):
        return f"<{self.__class__.__name__}(name='{self.name}', status='{self.status}')>"
