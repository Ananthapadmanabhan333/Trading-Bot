"""
Market Data Models
Pydantic models and SQLAlchemy ORM models for market data
"""

from sqlalchemy import Column, String, DECIMAL, BigInteger, Integer, Index
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from enum import Enum
import uuid

from app.database import Base


# Enums
class Timeframe(str, Enum):
    TICK = "tick"
    ONE_MIN = "1m"
    FIVE_MIN = "5m"
    FIFTEEN_MIN = "15m"
    THIRTY_MIN = "30m"
    ONE_HOUR = "1h"
    FOUR_HOUR = "4h"
    ONE_DAY = "1D"
    ONE_WEEK = "1W"
    ONE_MONTH = "1M"


class MarketType(str, Enum):
    EQUITY = "equity"
    INDEX = "index"
    FUTURES = "futures"
    OPTIONS = "options"
    FOREX = "forex"
    CRYPTO = "crypto"


# SQLAlchemy ORM Models
class MarketData(Base):
    """Market data hypertable (TimescaleDB)"""
    __tablename__ = "market_data"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, primary_key=True)
    timestamp = Column(TIMESTAMP(timezone=True), nullable=False, primary_key=True)
    open = Column(DECIMAL(20, 6))
    high = Column(DECIMAL(20, 6))
    low = Column(DECIMAL(20, 6))
    close = Column(DECIMAL(20, 6))
    volume = Column(BigInteger)
    timeframe = Column(String(10), nullable=False, primary_key=True)
    
    __table_args__ = (
        Index('idx_market_data_symbol', 'symbol', 'timestamp'),
        Index('idx_market_data_timeframe', 'timeframe', 'timestamp'),
    )


class OptionChain(Base):
    """Options chain data"""
    __tablename__ = "option_chain"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(20), nullable=False)
    expiry_date = Column(TIMESTAMP(timezone=True), nullable=False)
    strike_price = Column(DECIMAL(20, 6), nullable=False)
    option_type = Column(String(2), nullable=False)  # CE or PE
    timestamp = Column(TIMESTAMP(timezone=True), nullable=False)
    
    # Option Greeks
    open_interest = Column(BigInteger)
    change_in_oi = Column(BigInteger)
    implied_volatility = Column(DECIMAL(10, 4))
    delta = Column(DECIMAL(10, 6))
    gamma = Column(DECIMAL(10, 6))
    theta = Column(DECIMAL(10, 6))
    vega = Column(DECIMAL(10, 6))
    
    # Price data
    ltp = Column(DECIMAL(20, 6))
    bid = Column(DECIMAL(20, 6))
    ask = Column(DECIMAL(20, 6))
    volume = Column(BigInteger)


# Pydantic Models for API
class OHLCVData(BaseModel):
    """OHLCV candlestick data"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2024-02-10T09:15:00Z",
                "open": 21500.50,
                "high": 21550.75,
                "low": 21480.25,
                "close": 21530.00,
                "volume": 1250000
            }
        }


class Quote(BaseModel):
    """Real-time quote data"""
    symbol: str
    price: float
    change: float
    change_percent: float
    volume: int
    high: float
    low: float
    open: float
    previous_close: float
    timestamp: datetime
    market_type: MarketType = MarketType.EQUITY
    
    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "RELIANCE",
                "price": 2450.75,
                "change": 25.50,
                "change_percent": 1.05,
                "volume": 5000000,
                "high": 2465.00,
                "low": 2430.00,
                "open": 2440.00,
                "previous_close": 2425.25,
                "timestamp": "2024-02-10T15:30:00Z",
                "market_type": "equity"
            }
        }


class HistoricalDataRequest(BaseModel):
    """Request model for historical data"""
    symbol: str
    timeframe: Timeframe = Timeframe.ONE_DAY
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    limit: int = Field(default=100, le=5000)


class HistoricalDataResponse(BaseModel):
    """Response model for historical data"""
    symbol: str
    timeframe: Timeframe
    data: List[OHLCVData]
    count: int


class IndexData(BaseModel):
    """Index data model"""
    name: str
    symbol: str
    value: float
    change: float
    change_percent: float
    timestamp: datetime


class OptionGreeks(BaseModel):
    """Option Greeks data"""
    delta: float
    gamma: float
    theta: float
    vega: float
    implied_volatility: float


class OptionData(BaseModel):
    """Option chain data"""
    symbol: str
    strike_price: float
    expiry_date: datetime
    option_type: str  # CE or PE
    ltp: float
    open_interest: int
    change_in_oi: int
    volume: int
    greeks: Optional[OptionGreeks] = None
    timestamp: datetime


class MarketBreadth(BaseModel):
    """Market breadth indicators"""
    advances: int
    declines: int
    unchanged: int
    advance_decline_ratio: float
    new_highs: int
    new_lows: int
    timestamp: datetime


class FIIDIIData(BaseModel):
    """FII/DII flow data"""
    date: datetime
    fii_buy: float
    fii_sell: float
    fii_net: float
    dii_buy: float
    dii_sell: float
    dii_net: float
    category: str  # equity, debt, hybrid
