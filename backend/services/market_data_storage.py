"""
Market Data Storage Service
Handles storing and retrieving market data from TimescaleDB
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from models.market_data import MarketData, OHLCVData, Timeframe
from app.database import get_db

logger = logging.getLogger(__name__)


class MarketDataStorage:
    """Service for storing and retrieving market data"""
    
    @staticmethod
    async def store_ohlcv_batch(
        db: AsyncSession,
        symbol: str,
        timeframe: Timeframe,
        data: List[OHLCVData]
    ) -> int:
        """
        Store a batch of OHLCV data
        Returns number of records inserted
        """
        
        if not data:
            return 0
        
        try:
            # Create MarketData objects
            market_data_objects = []
            for ohlcv in data:
                md = MarketData(
                    symbol=symbol,
                    timestamp=ohlcv.timestamp,
                    open=ohlcv.open,
                    high=ohlcv.high,
                    low=ohlcv.low,
                    close=ohlcv.close,
                    volume=ohlcv.volume,
                    timeframe=timeframe.value
                )
                market_data_objects.append(md)
            
            # Bulk insert (upsert on conflict)
            db.add_all(market_data_objects)
            await db.commit()
            
            logger.info(f"Stored {len(market_data_objects)} candles for {symbol} ({timeframe.value})")
            return len(market_data_objects)
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to store OHLCV data: {e}")
            raise
    
    @staticmethod
    async def get_ohlcv(
        db: AsyncSession,
        symbol: str,
        timeframe: Timeframe,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        """
        Retrieve OHLCV data from database
        """
        
        try:
            # Build query
            query = select(MarketData).where(
                and_(
                    MarketData.symbol == symbol,
                    MarketData.timeframe == timeframe.value
                )
            )
            
            # Add date filters
            if start_date:
                query = query.where(MarketData.timestamp >= start_date)
            if end_date:
                query = query.where(MarketData.timestamp <= end_date)
            
            # Order by timestamp descending and limit
            query = query.order_by(desc(MarketData.timestamp)).limit(limit)
            
            # Execute query
            result = await db.execute(query)
            records = result.scalars().all()
            
            # Convert to OHLCVData
            ohlcv_list = []
            for record in reversed(records):  # Reverse to get chronological order
                ohlcv = OHLCVData(
                    timestamp=record.timestamp,
                    open=float(record.open),
                    high=float(record.high),
                    low=float(record.low),
                    close=float(record.close),
                    volume=int(record.volume)
                )
                ohlcv_list.append(ohlcv)
            
            logger.info(f"Retrieved {len(ohlcv_list)} candles for {symbol} ({timeframe.value})")
            return ohlcv_list
            
        except Exception as e:
            logger.error(f"Failed to retrieve OHLCV data: {e}")
            return []
    
    @staticmethod
    async def get_latest_timestamp(
        db: AsyncSession,
        symbol: str,
        timeframe: Timeframe
    ) -> Optional[datetime]:
        """
        Get the latest timestamp for a symbol/timeframe combination
        Useful for incremental data updates
        """
        
        try:
            query = select(MarketData.timestamp).where(
                and_(
                    MarketData.symbol == symbol,
                    MarketData.timeframe == timeframe.value
                )
            ).order_by(desc(MarketData.timestamp)).limit(1)
            
            result = await db.execute(query)
            timestamp = result.scalar_one_or_none()
            
            return timestamp
            
        except Exception as e:
            logger.error(f"Failed to get latest timestamp: {e}")
            return None
    
    @staticmethod
    async def delete_old_data(
        db: AsyncSession,
        symbol: str,
        timeframe: Timeframe,
        before_date: datetime
    ) -> int:
        """
        Delete old data before a certain date
        Returns number of records deleted
        """
        
        try:
            query = select(MarketData).where(
                and_(
                    MarketData.symbol == symbol,
                    MarketData.timeframe == timeframe.value,
                    MarketData.timestamp < before_date
                )
            )
            
            result = await db.execute(query)
            records = result.scalars().all()
            
            for record in records:
                await db.delete(record)
            
            await db.commit()
            
            logger.info(f"Deleted {len(records)} old candles for {symbol} ({timeframe.value})")
            return len(records)
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to delete old data: {e}")
            return 0
