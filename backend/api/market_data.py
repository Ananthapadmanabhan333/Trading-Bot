"""
Market Data API Router
Endpoints for real-time and historical market data
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import datetime

from services.data_collector import get_data_collector, DataCollector
from services.data_normalizer import DataNormalizer
from models.market_data import (
    Quote, HistoricalDataRequest, HistoricalDataResponse,
    OHLCVData, IndexData, Timeframe
)

router = APIRouter()


@router.get("/quote/{symbol}", response_model=Quote)
async def get_quote(
    symbol: str,
    collector: DataCollector = Depends(get_data_collector)
):
    """Get real-time quote for a symbol"""
    quote = await collector.get_quote(symbol)
    
    if not quote:
        raise HTTPException(status_code=404, detail=f"Quote not found for {symbol}")
    
    # Normalize the quote data
    normalized_quote = DataNormalizer.normalize_quote(quote)
    
    return normalized_quote


@router.get("/quotes", response_model=List[Quote])
async def get_multiple_quotes(
    symbols: str = Query(..., description="Comma-separated list of symbols"),
    collector: DataCollector = Depends(get_data_collector)
):
    """Get quotes for multiple symbols"""
    symbol_list = [s.strip() for s in symbols.split(",")]
    quotes_dict = await collector.get_multiple_quotes(symbol_list)
    
    # Normalize all quotes
    normalized_quotes = [
        DataNormalizer.normalize_quote(quote)
        for quote in quotes_dict.values()
    ]
    
    return normalized_quotes


@router.get("/historical/{symbol}", response_model=HistoricalDataResponse)
async def get_historical_data(
    symbol: str,
    timeframe: Timeframe = Query(Timeframe.ONE_DAY, description="Timeframe: 1m, 5m, 15m, 1h, 1D"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(100, le=5000),
    collector: DataCollector = Depends(get_data_collector)
):
    """Get historical OHLCV data"""
    data = await collector.get_historical_data(
        symbol=symbol,
        timeframe=timeframe,
        start_date=start_date,
        end_date=end_date,
        limit=limit
    )
    
    if not data:
        raise HTTPException(status_code=404, detail=f"No historical data found for {symbol}")
    
    # Normalize the data
    normalized_data = DataNormalizer.normalize_ohlcv(data, fill_gaps=True)
    
    return HistoricalDataResponse(
        symbol=symbol,
        timeframe=timeframe,
        data=normalized_data,
        count=len(normalized_data)
    )


@router.get("/indices", response_model=List[IndexData])
async def get_indices(collector: DataCollector = Depends(get_data_collector)):
    """Get major indices data"""
    indices = await collector.get_indices()
    
    if not indices:
        raise HTTPException(status_code=503, detail="Indices data unavailable")
    
    return indices


@router.get("/status")
async def get_connector_status(collector: DataCollector = Depends(get_data_collector)):
    """Get status of all data connectors"""
    return {
        "connectors": collector.get_connector_status()
    }

