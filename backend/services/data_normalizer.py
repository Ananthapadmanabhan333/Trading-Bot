"""
Data Normalizer
Standardizes data from different sources and handles data quality
"""

from typing import List, Optional
from datetime import datetime, timezone
import logging
import pandas as pd
import numpy as np

from models.market_data import OHLCVData, Quote

logger = logging.getLogger(__name__)


class DataNormalizer:
    """
    Normalizes and validates market data from different sources
    Handles missing data, outliers, and timezone conversions
    """
    
    @staticmethod
    def normalize_ohlcv(data: List[OHLCVData], fill_gaps: bool = True) -> List[OHLCVData]:
        """
        Normalize OHLCV data
        - Ensure chronological order
        - Fill missing data gaps
        - Remove duplicates
        - Detect and handle outliers
        """
        
        if not data:
            return []
        
        # Convert to DataFrame for easier manipulation
        df = pd.DataFrame([
            {
                'timestamp': d.timestamp,
                'open': d.open,
                'high': d.high,
                'low': d.low,
                'close': d.close,
                'volume': d.volume
            }
            for d in data
        ])
        
        # Sort by timestamp
        df = df.sort_values('timestamp')
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['timestamp'], keep='last')
        
        # Ensure timezone awareness
        if df['timestamp'].dt.tz is None:
            df['timestamp'] = df['timestamp'].dt.tz_localize('UTC')
        else:
            df['timestamp'] = df['timestamp'].dt.tz_convert('UTC')
        
        # Validate OHLC relationships
        df = DataNormalizer._validate_ohlc(df)
        
        # Fill missing gaps if requested
        if fill_gaps:
            df = DataNormalizer._fill_gaps(df)
        
        # Detect and handle outliers
        df = DataNormalizer._handle_outliers(df)
        
        # Convert back to OHLCVData objects
        normalized_data = []
        for _, row in df.iterrows():
            ohlcv = OHLCVData(
                timestamp=row['timestamp'],
                open=float(row['open']),
                high=float(row['high']),
                low=float(row['low']),
                close=float(row['close']),
                volume=int(row['volume'])
            )
            normalized_data.append(ohlcv)
        
        logger.info(f"Normalized {len(normalized_data)} OHLCV candles")
        return normalized_data
    
    @staticmethod
    def _validate_ohlc(df: pd.DataFrame) -> pd.DataFrame:
        """
        Validate OHLC relationships
        Ensure: high >= max(open, close) and low <= min(open, close)
        """
        
        # Fix high values
        df['high'] = df[['high', 'open', 'close']].max(axis=1)
        
        # Fix low values
        df['low'] = df[['low', 'open', 'close']].min(axis=1)
        
        return df
    
    @staticmethod
    def _fill_gaps(df: pd.DataFrame) -> pd.DataFrame:
        """
        Fill missing data gaps using forward fill
        """
        
        # Set timestamp as index
        df = df.set_index('timestamp')
        
        # Resample to regular intervals (infer frequency)
        # This will create rows for missing timestamps
        try:
            freq = pd.infer_freq(df.index)
            if freq:
                df = df.resample(freq).ffill()
        except Exception as e:
            logger.warning(f"Could not infer frequency for gap filling: {e}")
        
        # Reset index
        df = df.reset_index()
        
        return df
    
    @staticmethod
    def _handle_outliers(df: pd.DataFrame, threshold: float = 3.0) -> pd.DataFrame:
        """
        Detect and handle outliers using Z-score method
        Replace outliers with interpolated values
        """
        
        for column in ['open', 'high', 'low', 'close']:
            # Calculate Z-scores
            mean = df[column].mean()
            std = df[column].std()
            
            if std == 0:
                continue
            
            z_scores = np.abs((df[column] - mean) / std)
            
            # Identify outliers
            outliers = z_scores > threshold
            
            if outliers.any():
                logger.warning(f"Found {outliers.sum()} outliers in {column}")
                
                # Replace outliers with interpolated values
                df.loc[outliers, column] = np.nan
                df[column] = df[column].interpolate(method='linear')
        
        return df
    
    @staticmethod
    def normalize_quote(quote: Quote) -> Quote:
        """
        Normalize quote data
        - Ensure timezone awareness
        - Validate price relationships
        """
        
        # Ensure timezone awareness
        if quote.timestamp.tzinfo is None:
            quote.timestamp = quote.timestamp.replace(tzinfo=timezone.utc)
        else:
            quote.timestamp = quote.timestamp.astimezone(timezone.utc)
        
        # Validate high/low relationships
        quote.high = max(quote.high, quote.price, quote.open)
        quote.low = min(quote.low, quote.price, quote.open)
        
        # Recalculate change if needed
        if quote.previous_close > 0:
            quote.change = quote.price - quote.previous_close
            quote.change_percent = (quote.change / quote.previous_close) * 100
        
        return quote
    
    @staticmethod
    def detect_data_quality_issues(data: List[OHLCVData]) -> Dict[str, int]:
        """
        Detect data quality issues
        Returns a dictionary with issue counts
        """
        
        issues = {
            'missing_values': 0,
            'zero_volume': 0,
            'invalid_ohlc': 0,
            'duplicates': 0,
            'gaps': 0
        }
        
        if not data:
            return issues
        
        df = pd.DataFrame([
            {
                'timestamp': d.timestamp,
                'open': d.open,
                'high': d.high,
                'low': d.low,
                'close': d.close,
                'volume': d.volume
            }
            for d in data
        ])
        
        # Check for missing values
        issues['missing_values'] = df.isnull().sum().sum()
        
        # Check for zero volume
        issues['zero_volume'] = (df['volume'] == 0).sum()
        
        # Check for invalid OHLC
        invalid_high = (df['high'] < df[['open', 'close']].max(axis=1)).sum()
        invalid_low = (df['low'] > df[['open', 'close']].min(axis=1)).sum()
        issues['invalid_ohlc'] = invalid_high + invalid_low
        
        # Check for duplicates
        issues['duplicates'] = df.duplicated(subset=['timestamp']).sum()
        
        # Check for time gaps
        df = df.sort_values('timestamp')
        time_diffs = df['timestamp'].diff()
        if len(time_diffs) > 1:
            median_diff = time_diffs.median()
            large_gaps = (time_diffs > median_diff * 2).sum()
            issues['gaps'] = large_gaps
        
        return issues
