"""
Chart Pattern Detection
Algorithms for detecting common chart patterns
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from scipy.signal import find_peaks, argrelextrema
from dataclasses import dataclass
from datetime import datetime
import logging

from models.market_data import OHLCVData

logger = logging.getLogger(__name__)


@dataclass
class PatternResult:
    """Result of pattern detection"""
    pattern_type: str
    confidence: float  # 0.0 to 1.0
    start_idx: int
    end_idx: int
    key_points: List[Tuple[int, float]]  # List of (index, price) tuples
    metadata: Dict


class PatternDetector:
    """
    Chart pattern detection using price action analysis
    """
    
    @staticmethod
    def _find_peaks_and_troughs(
        data: List[OHLCVData],
        order: int = 5
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Find local peaks (highs) and troughs (lows)
        
        Returns:
            Tuple of (peak_indices, trough_indices)
        """
        closes = np.array([d.close for d in data])
        highs = np.array([d.high for d in data])
        lows = np.array([d.low for d in data])
        
        # Find peaks (local maxima)
        peaks = argrelextrema(highs, np.greater, order=order)[0]
        
        # Find troughs (local minima)
        troughs = argrelextrema(lows, np.less, order=order)[0]
        
        return peaks, troughs
    
    # ==================== HEAD & SHOULDERS ====================
    
    @staticmethod
    def detect_head_and_shoulders(
        data: List[OHLCVData],
        min_pattern_length: int = 20
    ) -> List[PatternResult]:
        """
        Detect Head and Shoulders pattern
        Pattern: Left Shoulder - Head - Right Shoulder with neckline
        """
        patterns = []
        
        if len(data) < min_pattern_length:
            return patterns
        
        peaks, troughs = PatternDetector._find_peaks_and_troughs(data)
        highs = np.array([d.high for d in data])
        lows = np.array([d.low for d in data])
        
        # Need at least 3 peaks for H&S
        if len(peaks) < 3:
            return patterns
        
        # Look for pattern: peak1 < peak2 > peak3, where peak1 ≈ peak3
        for i in range(len(peaks) - 2):
            left_shoulder_idx = peaks[i]
            head_idx = peaks[i + 1]
            right_shoulder_idx = peaks[i + 2]
            
            left_shoulder = highs[left_shoulder_idx]
            head = highs[head_idx]
            right_shoulder = highs[right_shoulder_idx]
            
            # Head should be higher than shoulders
            if head <= left_shoulder or head <= right_shoulder:
                continue
            
            # Shoulders should be roughly equal (within 5%)
            shoulder_diff = abs(left_shoulder - right_shoulder) / left_shoulder
            if shoulder_diff > 0.05:
                continue
            
            # Find neckline (troughs between shoulders)
            neckline_troughs = [t for t in troughs if left_shoulder_idx < t < right_shoulder_idx]
            if len(neckline_troughs) < 2:
                continue
            
            neckline_level = np.mean([lows[t] for t in neckline_troughs])
            
            # Calculate confidence based on pattern symmetry
            symmetry = 1.0 - shoulder_diff
            height_ratio = (head - neckline_level) / head
            confidence = min(symmetry * height_ratio * 2, 1.0)
            
            pattern = PatternResult(
                pattern_type="Head and Shoulders",
                confidence=confidence,
                start_idx=left_shoulder_idx,
                end_idx=right_shoulder_idx,
                key_points=[
                    (left_shoulder_idx, left_shoulder),
                    (head_idx, head),
                    (right_shoulder_idx, right_shoulder)
                ],
                metadata={
                    "neckline": neckline_level,
                    "target": neckline_level - (head - neckline_level)
                }
            )
            patterns.append(pattern)
        
        return patterns
    
    @staticmethod
    def detect_inverse_head_and_shoulders(
        data: List[OHLCVData],
        min_pattern_length: int = 20
    ) -> List[PatternResult]:
        """
        Detect Inverse Head and Shoulders pattern (bullish)
        """
        patterns = []
        
        if len(data) < min_pattern_length:
            return patterns
        
        peaks, troughs = PatternDetector._find_peaks_and_troughs(data)
        lows = np.array([d.low for d in data])
        highs = np.array([d.high for d in data])
        
        if len(troughs) < 3:
            return patterns
        
        for i in range(len(troughs) - 2):
            left_shoulder_idx = troughs[i]
            head_idx = troughs[i + 1]
            right_shoulder_idx = troughs[i + 2]
            
            left_shoulder = lows[left_shoulder_idx]
            head = lows[head_idx]
            right_shoulder = lows[right_shoulder_idx]
            
            # Head should be lower than shoulders
            if head >= left_shoulder or head >= right_shoulder:
                continue
            
            # Shoulders should be roughly equal
            shoulder_diff = abs(left_shoulder - right_shoulder) / left_shoulder
            if shoulder_diff > 0.05:
                continue
            
            # Find neckline
            neckline_peaks = [p for p in peaks if left_shoulder_idx < p < right_shoulder_idx]
            if len(neckline_peaks) < 2:
                continue
            
            neckline_level = np.mean([highs[p] for p in neckline_peaks])
            
            symmetry = 1.0 - shoulder_diff
            height_ratio = (neckline_level - head) / neckline_level
            confidence = min(symmetry * height_ratio * 2, 1.0)
            
            pattern = PatternResult(
                pattern_type="Inverse Head and Shoulders",
                confidence=confidence,
                start_idx=left_shoulder_idx,
                end_idx=right_shoulder_idx,
                key_points=[
                    (left_shoulder_idx, left_shoulder),
                    (head_idx, head),
                    (right_shoulder_idx, right_shoulder)
                ],
                metadata={
                    "neckline": neckline_level,
                    "target": neckline_level + (neckline_level - head)
                }
            )
            patterns.append(pattern)
        
        return patterns
    
    # ==================== DOUBLE TOPS/BOTTOMS ====================
    
    @staticmethod
    def detect_double_top(
        data: List[OHLCVData],
        tolerance: float = 0.02
    ) -> List[PatternResult]:
        """
        Detect Double Top pattern (bearish reversal)
        """
        patterns = []
        peaks, troughs = PatternDetector._find_peaks_and_troughs(data)
        highs = np.array([d.high for d in data])
        lows = np.array([d.low for d in data])
        
        if len(peaks) < 2:
            return patterns
        
        for i in range(len(peaks) - 1):
            first_peak_idx = peaks[i]
            second_peak_idx = peaks[i + 1]
            
            first_peak = highs[first_peak_idx]
            second_peak = highs[second_peak_idx]
            
            # Peaks should be roughly equal
            peak_diff = abs(first_peak - second_peak) / first_peak
            if peak_diff > tolerance:
                continue
            
            # Find trough between peaks
            between_troughs = [t for t in troughs if first_peak_idx < t < second_peak_idx]
            if not between_troughs:
                continue
            
            trough_idx = between_troughs[0]
            trough_level = lows[trough_idx]
            
            # Calculate confidence
            symmetry = 1.0 - peak_diff
            depth = (first_peak - trough_level) / first_peak
            confidence = min(symmetry * depth * 2, 1.0)
            
            pattern = PatternResult(
                pattern_type="Double Top",
                confidence=confidence,
                start_idx=first_peak_idx,
                end_idx=second_peak_idx,
                key_points=[
                    (first_peak_idx, first_peak),
                    (trough_idx, trough_level),
                    (second_peak_idx, second_peak)
                ],
                metadata={
                    "support": trough_level,
                    "target": trough_level - (first_peak - trough_level)
                }
            )
            patterns.append(pattern)
        
        return patterns
    
    @staticmethod
    def detect_double_bottom(
        data: List[OHLCVData],
        tolerance: float = 0.02
    ) -> List[PatternResult]:
        """
        Detect Double Bottom pattern (bullish reversal)
        """
        patterns = []
        peaks, troughs = PatternDetector._find_peaks_and_troughs(data)
        lows = np.array([d.low for d in data])
        highs = np.array([d.high for d in data])
        
        if len(troughs) < 2:
            return patterns
        
        for i in range(len(troughs) - 1):
            first_trough_idx = troughs[i]
            second_trough_idx = troughs[i + 1]
            
            first_trough = lows[first_trough_idx]
            second_trough = lows[second_trough_idx]
            
            # Troughs should be roughly equal
            trough_diff = abs(first_trough - second_trough) / first_trough
            if trough_diff > tolerance:
                continue
            
            # Find peak between troughs
            between_peaks = [p for p in peaks if first_trough_idx < p < second_trough_idx]
            if not between_peaks:
                continue
            
            peak_idx = between_peaks[0]
            peak_level = highs[peak_idx]
            
            symmetry = 1.0 - trough_diff
            depth = (peak_level - first_trough) / peak_level
            confidence = min(symmetry * depth * 2, 1.0)
            
            pattern = PatternResult(
                pattern_type="Double Bottom",
                confidence=confidence,
                start_idx=first_trough_idx,
                end_idx=second_trough_idx,
                key_points=[
                    (first_trough_idx, first_trough),
                    (peak_idx, peak_level),
                    (second_trough_idx, second_trough)
                ],
                metadata={
                    "resistance": peak_level,
                    "target": peak_level + (peak_level - first_trough)
                }
            )
            patterns.append(pattern)
        
        return patterns
    
    # ==================== TRIANGLES ====================
    
    @staticmethod
    def detect_triangle_patterns(
        data: List[OHLCVData],
        min_touches: int = 4
    ) -> List[PatternResult]:
        """
        Detect triangle patterns (ascending, descending, symmetrical)
        """
        patterns = []
        
        if len(data) < 20:
            return patterns
        
        peaks, troughs = PatternDetector._find_peaks_and_troughs(data)
        highs = np.array([d.high for d in data])
        lows = np.array([d.low for d in data])
        
        if len(peaks) < 2 or len(troughs) < 2:
            return patterns
        
        # Fit trendlines to peaks and troughs
        if len(peaks) >= 2:
            peak_slope, peak_intercept = np.polyfit(peaks, highs[peaks], 1)
        else:
            return patterns
        
        if len(troughs) >= 2:
            trough_slope, trough_intercept = np.polyfit(troughs, lows[troughs], 1)
        else:
            return patterns
        
        # Determine triangle type
        if abs(peak_slope) < 0.001 and trough_slope > 0.001:
            pattern_type = "Ascending Triangle"
        elif abs(trough_slope) < 0.001 and peak_slope < -0.001:
            pattern_type = "Descending Triangle"
        elif peak_slope < -0.001 and trough_slope > 0.001:
            pattern_type = "Symmetrical Triangle"
        else:
            return patterns
        
        start_idx = min(peaks[0], troughs[0])
        end_idx = max(peaks[-1], troughs[-1])
        
        # Calculate confidence based on trendline fit
        confidence = 0.7  # Base confidence
        
        pattern = PatternResult(
            pattern_type=pattern_type,
            confidence=confidence,
            start_idx=start_idx,
            end_idx=end_idx,
            key_points=[(p, highs[p]) for p in peaks] + [(t, lows[t]) for t in troughs],
            metadata={
                "upper_trendline": (peak_slope, peak_intercept),
                "lower_trendline": (trough_slope, trough_intercept)
            }
        )
        patterns.append(pattern)
        
        return patterns
    
    # ==================== MASTER DETECTION METHOD ====================
    
    @staticmethod
    def detect_all_patterns(data: List[OHLCVData]) -> List[PatternResult]:
        """
        Detect all chart patterns
        
        Returns:
            List of all detected patterns sorted by confidence
        """
        all_patterns = []
        
        # Head and Shoulders
        all_patterns.extend(PatternDetector.detect_head_and_shoulders(data))
        all_patterns.extend(PatternDetector.detect_inverse_head_and_shoulders(data))
        
        # Double Tops/Bottoms
        all_patterns.extend(PatternDetector.detect_double_top(data))
        all_patterns.extend(PatternDetector.detect_double_bottom(data))
        
        # Triangles
        all_patterns.extend(PatternDetector.detect_triangle_patterns(data))
        
        # Sort by confidence
        all_patterns.sort(key=lambda p: p.confidence, reverse=True)
        
        logger.info(f"Detected {len(all_patterns)} chart patterns")
        return all_patterns
