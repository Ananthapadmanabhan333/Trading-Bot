"""
Technical Indicators Library
Comprehensive collection of technical analysis indicators
"""

import pandas as pd
import numpy as np
from typing import List, Tuple, Optional, Dict
import talib
import logging

from models.market_data import OHLCVData

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """
    Technical indicators calculator using TA-Lib and custom implementations
    """
    
    @staticmethod
    def _ohlcv_to_arrays(data: List[OHLCVData]) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Convert OHLCVData list to numpy arrays"""
        opens = np.array([d.open for d in data])
        highs = np.array([d.high for d in data])
        lows = np.array([d.low for d in data])
        closes = np.array([d.close for d in data])
        volumes = np.array([d.volume for d in data])
        
        return opens, highs, lows, closes, volumes
    
    # ==================== MOMENTUM INDICATORS ====================
    
    @staticmethod
    def rsi(data: List[OHLCVData], period: int = 14) -> np.ndarray:
        """
        Relative Strength Index
        
        Args:
            data: OHLCV data
            period: RSI period (default 14)
        
        Returns:
            RSI values
        """
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        rsi_values = talib.RSI(closes, timeperiod=period)
        return rsi_values
    
    @staticmethod
    def detect_rsi_divergence(
        data: List[OHLCVData],
        rsi_period: int = 14,
        lookback: int = 20
    ) -> Dict[str, List[int]]:
        """
        Detect RSI divergences (bullish and bearish)
        
        Returns:
            Dictionary with 'bullish' and 'bearish' divergence indices
        """
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        rsi_values = talib.RSI(closes, timeperiod=rsi_period)
        
        bullish_divergences = []
        bearish_divergences = []
        
        for i in range(lookback, len(data)):
            # Find local peaks and troughs
            price_window = closes[i-lookback:i+1]
            rsi_window = rsi_values[i-lookback:i+1]
            
            # Bullish divergence: price makes lower low, RSI makes higher low
            if i > 0:
                price_local_min_idx = np.argmin(price_window)
                rsi_local_min_idx = np.argmin(rsi_window)
                
                if price_local_min_idx < len(price_window) - 5:  # Not too recent
                    if (price_window[-1] < price_window[price_local_min_idx] and
                        rsi_window[-1] > rsi_window[rsi_local_min_idx]):
                        bullish_divergences.append(i)
            
            # Bearish divergence: price makes higher high, RSI makes lower high
            if i > 0:
                price_local_max_idx = np.argmax(price_window)
                rsi_local_max_idx = np.argmax(rsi_window)
                
                if price_local_max_idx < len(price_window) - 5:
                    if (price_window[-1] > price_window[price_local_max_idx] and
                        rsi_window[-1] < rsi_window[rsi_local_max_idx]):
                        bearish_divergences.append(i)
        
        return {
            'bullish': bullish_divergences,
            'bearish': bearish_divergences
        }
    
    @staticmethod
    def macd(
        data: List[OHLCVData],
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        MACD (Moving Average Convergence Divergence)
        
        Returns:
            Tuple of (macd_line, signal_line, histogram)
        """
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        macd_line, signal_line, histogram = talib.MACD(
            closes,
            fastperiod=fast_period,
            slowperiod=slow_period,
            signalperiod=signal_period
        )
        return macd_line, signal_line, histogram
    
    @staticmethod
    def stochastic(
        data: List[OHLCVData],
        k_period: int = 14,
        d_period: int = 3
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Stochastic Oscillator
        
        Returns:
            Tuple of (%K, %D)
        """
        _, highs, lows, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        slowk, slowd = talib.STOCH(
            highs, lows, closes,
            fastk_period=k_period,
            slowk_period=3,
            slowd_period=d_period
        )
        return slowk, slowd
    
    # ==================== TREND INDICATORS ====================
    
    @staticmethod
    def ema(data: List[OHLCVData], period: int = 20) -> np.ndarray:
        """Exponential Moving Average"""
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        return talib.EMA(closes, timeperiod=period)
    
    @staticmethod
    def sma(data: List[OHLCVData], period: int = 20) -> np.ndarray:
        """Simple Moving Average"""
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        return talib.SMA(closes, timeperiod=period)
    
    @staticmethod
    def detect_ma_crossover(
        data: List[OHLCVData],
        fast_period: int = 50,
        slow_period: int = 200
    ) -> Dict[str, List[int]]:
        """
        Detect moving average crossovers
        
        Returns:
            Dictionary with 'golden_cross' and 'death_cross' indices
        """
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        fast_ma = talib.SMA(closes, timeperiod=fast_period)
        slow_ma = talib.SMA(closes, timeperiod=slow_period)
        
        golden_crosses = []
        death_crosses = []
        
        for i in range(1, len(data)):
            # Golden cross: fast MA crosses above slow MA
            if fast_ma[i-1] <= slow_ma[i-1] and fast_ma[i] > slow_ma[i]:
                golden_crosses.append(i)
            
            # Death cross: fast MA crosses below slow MA
            elif fast_ma[i-1] >= slow_ma[i-1] and fast_ma[i] < slow_ma[i]:
                death_crosses.append(i)
        
        return {
            'golden_cross': golden_crosses,
            'death_cross': death_crosses
        }
    
    @staticmethod
    def adx(data: List[OHLCVData], period: int = 14) -> np.ndarray:
        """Average Directional Index (trend strength)"""
        _, highs, lows, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        return talib.ADX(highs, lows, closes, timeperiod=period)
    
    # ==================== VOLATILITY INDICATORS ====================
    
    @staticmethod
    def bollinger_bands(
        data: List[OHLCVData],
        period: int = 20,
        std_dev: float = 2.0
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Bollinger Bands
        
        Returns:
            Tuple of (upper_band, middle_band, lower_band)
        """
        _, _, _, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        upper, middle, lower = talib.BBANDS(
            closes,
            timeperiod=period,
            nbdevup=std_dev,
            nbdevdn=std_dev
        )
        return upper, middle, lower
    
    @staticmethod
    def atr(data: List[OHLCVData], period: int = 14) -> np.ndarray:
        """Average True Range (volatility)"""
        _, highs, lows, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        return talib.ATR(highs, lows, closes, timeperiod=period)
    
    # ==================== VOLUME INDICATORS ====================
    
    @staticmethod
    def vwap(data: List[OHLCVData]) -> np.ndarray:
        """
        Volume Weighted Average Price
        """
        _, highs, lows, closes, volumes = TechnicalIndicators._ohlcv_to_arrays(data)
        
        # Typical price
        typical_price = (highs + lows + closes) / 3
        
        # VWAP calculation
        cumulative_tp_volume = np.cumsum(typical_price * volumes)
        cumulative_volume = np.cumsum(volumes)
        
        vwap = cumulative_tp_volume / cumulative_volume
        
        return vwap
    
    @staticmethod
    def obv(data: List[OHLCVData]) -> np.ndarray:
        """On-Balance Volume"""
        _, _, _, closes, volumes = TechnicalIndicators._ohlcv_to_arrays(data)
        return talib.OBV(closes, volumes)
    
    # ==================== CUSTOM INDICATORS ====================
    
    @staticmethod
    def supertrend(
        data: List[OHLCVData],
        period: int = 10,
        multiplier: float = 3.0
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Supertrend Indicator
        
        Returns:
            Tuple of (supertrend_values, trend_direction)
            trend_direction: 1 for uptrend, -1 for downtrend
        """
        _, highs, lows, closes, _ = TechnicalIndicators._ohlcv_to_arrays(data)
        
        # Calculate ATR
        atr = talib.ATR(highs, lows, closes, timeperiod=period)
        
        # Calculate basic upper and lower bands
        hl_avg = (highs + lows) / 2
        upper_band = hl_avg + (multiplier * atr)
        lower_band = hl_avg - (multiplier * atr)
        
        # Initialize arrays
        supertrend = np.zeros(len(data))
        trend = np.zeros(len(data))
        
        # Calculate supertrend
        for i in range(period, len(data)):
            if closes[i] > upper_band[i-1]:
                supertrend[i] = lower_band[i]
                trend[i] = 1
            elif closes[i] < lower_band[i-1]:
                supertrend[i] = upper_band[i]
                trend[i] = -1
            else:
                supertrend[i] = supertrend[i-1]
                trend[i] = trend[i-1]
        
        return supertrend, trend
    
    @staticmethod
    def calculate_all_indicators(
        data: List[OHLCVData],
        indicators: Optional[List[str]] = None
    ) -> Dict[str, np.ndarray]:
        """
        Calculate multiple indicators at once
        
        Args:
            data: OHLCV data
            indicators: List of indicator names (None = all)
        
        Returns:
            Dictionary of indicator name -> values
        """
        if indicators is None:
            indicators = ['RSI', 'MACD', 'EMA_20', 'SMA_50', 'BB', 'ATR', 'VWAP']
        
        results = {}
        
        for indicator in indicators:
            try:
                if indicator == 'RSI':
                    results['RSI'] = TechnicalIndicators.rsi(data)
                elif indicator == 'MACD':
                    macd, signal, hist = TechnicalIndicators.macd(data)
                    results['MACD'] = macd
                    results['MACD_signal'] = signal
                    results['MACD_histogram'] = hist
                elif indicator.startswith('EMA'):
                    period = int(indicator.split('_')[1]) if '_' in indicator else 20
                    results[indicator] = TechnicalIndicators.ema(data, period)
                elif indicator.startswith('SMA'):
                    period = int(indicator.split('_')[1]) if '_' in indicator else 50
                    results[indicator] = TechnicalIndicators.sma(data, period)
                elif indicator == 'BB':
                    upper, middle, lower = TechnicalIndicators.bollinger_bands(data)
                    results['BB_upper'] = upper
                    results['BB_middle'] = middle
                    results['BB_lower'] = lower
                elif indicator == 'ATR':
                    results['ATR'] = TechnicalIndicators.atr(data)
                elif indicator == 'VWAP':
                    results['VWAP'] = TechnicalIndicators.vwap(data)
                elif indicator == 'ADX':
                    results['ADX'] = TechnicalIndicators.adx(data)
                elif indicator == 'SUPERTREND':
                    st, trend = TechnicalIndicators.supertrend(data)
                    results['SUPERTREND'] = st
                    results['SUPERTREND_trend'] = trend
                    
            except Exception as e:
                logger.error(f"Failed to calculate {indicator}: {e}")
                continue
        
        return results
