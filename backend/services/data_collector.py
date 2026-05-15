"""
Data Collector Orchestrator
Manages multiple data connectors with fallback logic
"""

from typing import List, Optional, Dict
from datetime import datetime
import logging
import asyncio

from services.base_connector import BaseDataConnector, ConnectorStatus
from services.yahoo_connector import YahooFinanceConnector
from services.alpha_vantage_connector import AlphaVantageConnector
from models.market_data import (
    OHLCVData, Quote, Timeframe, IndexData, OptionData
)
from app.config import settings

logger = logging.getLogger(__name__)


class DataCollector:
    """
    Orchestrates multiple data connectors with fallback logic
    Ensures data availability even if primary sources fail
    """
    
    def __init__(self):
        self.connectors: List[BaseDataConnector] = []
        self.primary_connector: Optional[BaseDataConnector] = None
        self._initialize_connectors()
    
    def _initialize_connectors(self):
        """Initialize all available connectors"""
        
        # Yahoo Finance (primary - free and reliable)
        yahoo = YahooFinanceConnector()
        self.connectors.append(yahoo)
        self.primary_connector = yahoo
        
        # Alpha Vantage (fallback - requires API key)
        if settings.ALPHA_VANTAGE_API_KEY:
            alpha_vantage = AlphaVantageConnector()
            self.connectors.append(alpha_vantage)
        
        logger.info(f"Initialized {len(self.connectors)} data connectors")
    
    async def connect_all(self):
        """Connect all connectors"""
        tasks = [connector.connect() for connector in self.connectors]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        connected = sum(1 for r in results if r is True)
        logger.info(f"Connected {connected}/{len(self.connectors)} connectors")
    
    async def disconnect_all(self):
        """Disconnect all connectors"""
        tasks = [connector.disconnect() for connector in self.connectors]
        await asyncio.gather(*tasks, return_exceptions=True)
        logger.info("All connectors disconnected")
    
    async def get_quote(self, symbol: str) -> Optional[Quote]:
        """
        Get real-time quote with fallback logic
        Tries primary connector first, then falls back to others
        """
        
        # Try primary connector first
        if self.primary_connector and self.primary_connector.is_connected():
            quote = await self.primary_connector.get_quote(symbol)
            if quote:
                return quote
        
        # Fallback to other connectors
        for connector in self.connectors:
            if connector == self.primary_connector:
                continue
            
            if not connector.is_connected():
                continue
            
            try:
                quote = await connector.get_quote(symbol)
                if quote:
                    logger.info(f"Quote for {symbol} fetched from fallback: {connector.name}")
                    return quote
            except Exception as e:
                logger.warning(f"Fallback connector {connector.name} failed: {e}")
                continue
        
        logger.error(f"Failed to get quote for {symbol} from all connectors")
        return None
    
    async def get_historical_data(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        """
        Get historical data with fallback logic
        """
        
        # Try primary connector first
        if self.primary_connector and self.primary_connector.is_connected():
            data = await self.primary_connector.get_historical_data(
                symbol, timeframe, start_date, end_date, limit
            )
            if data:
                return data
        
        # Fallback to other connectors
        for connector in self.connectors:
            if connector == self.primary_connector:
                continue
            
            if not connector.is_connected():
                continue
            
            try:
                data = await connector.get_historical_data(
                    symbol, timeframe, start_date, end_date, limit
                )
                if data:
                    logger.info(f"Historical data for {symbol} fetched from fallback: {connector.name}")
                    return data
            except Exception as e:
                logger.warning(f"Fallback connector {connector.name} failed: {e}")
                continue
        
        logger.error(f"Failed to get historical data for {symbol} from all connectors")
        return []
    
    async def get_indices(self) -> List[IndexData]:
        """Get indices data with fallback logic"""
        
        # Try primary connector first
        if self.primary_connector and self.primary_connector.is_connected():
            indices = await self.primary_connector.get_indices()
            if indices:
                return indices
        
        # Fallback to other connectors
        for connector in self.connectors:
            if connector == self.primary_connector:
                continue
            
            if not connector.is_connected():
                continue
            
            try:
                indices = await connector.get_indices()
                if indices:
                    logger.info(f"Indices fetched from fallback: {connector.name}")
                    return indices
            except Exception as e:
                logger.warning(f"Fallback connector {connector.name} failed: {e}")
                continue
        
        logger.error("Failed to get indices from all connectors")
        return []
    
    async def get_multiple_quotes(self, symbols: List[str]) -> Dict[str, Quote]:
        """Get quotes for multiple symbols concurrently"""
        tasks = [self.get_quote(symbol) for symbol in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        quotes = {}
        for symbol, result in zip(symbols, results):
            if isinstance(result, Quote):
                quotes[symbol] = result
            elif isinstance(result, Exception):
                logger.error(f"Failed to get quote for {symbol}: {result}")
        
        return quotes
    
    def get_connector_status(self) -> Dict[str, str]:
        """Get status of all connectors"""
        return {
            connector.name: connector.get_status().value
            for connector in self.connectors
        }


# Global data collector instance
_data_collector: Optional[DataCollector] = None


async def get_data_collector() -> DataCollector:
    """Get or create global data collector instance"""
    global _data_collector
    
    if _data_collector is None:
        _data_collector = DataCollector()
        await _data_collector.connect_all()
    
    return _data_collector


async def shutdown_data_collector():
    """Shutdown global data collector"""
    global _data_collector
    
    if _data_collector:
        await _data_collector.disconnect_all()
        _data_collector = None
