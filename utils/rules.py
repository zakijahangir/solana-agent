"""
Trading Rules - Defines and validates SOL/USDT trading rules and criteria
"""

import os
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class TradingRules:
    """Manages SOL/USDT trading rules and validation criteria"""
    
    def __init__(self):
        # Load rule thresholds from environment or use defaults
        self.max_stop_loss_pct = float(os.getenv("MAX_STOP_LOSS_PCT", 2.0))  # Max 2% for 50x leverage
        self.min_setup_grade = os.getenv("MIN_SETUP_GRADE", "B")  # Minimum A or B
        self.min_confidence = int(os.getenv("MIN_CONFIDENCE", 70))  # Minimum LLM confidence
        
        # Setup grade hierarchy
        self.grade_hierarchy = ["NO TRADE", "C", "B", "A", "A+"]
        
        logger.info("SOL/USDT trading rules initialized")
        logger.info(f"Max SL: {self.max_stop_loss_pct}%, Min Grade: {self.min_setup_grade}")
    
    def validate_signal(self, signal_data: Dict[str, Any]) -> bool:
        """
        Validate a SOL/USDT trading signal against all trading rules
        
        Args:
            signal_data: Parsed trading signal dictionary
            
        Returns:
            True if signal passes all rules, False otherwise
        """
        validations = [
            self._check_stop_loss_width,
            self._check_direction_consistency,
            self._check_risk_reward_ratio,
            self._check_volume_quality,
            self._check_ema_alignment,
            self._check_fvg_validity
        ]
        
        for validation in validations:
            if not validation(signal_data):
                return False
        
        logger.info(f"Signal passed all trading rules: {signal_data['direction']}")
        return True
    
    def _check_stop_loss_width(self, signal_data: Dict[str, Any]) -> bool:
        """Check if stop loss is tight enough for 50x leverage"""
        current_price = signal_data.get('current_price', 0)
        stop_loss = signal_data.get('stop_loss', 0)
        
        if current_price <= 0 or stop_loss <= 0:
            logger.warning("Invalid price or stop loss")
            return False
        
        # Calculate stop loss distance as percentage
        sl_distance_pct = abs((stop_loss - current_price) / current_price * 100)
        
        if sl_distance_pct > self.max_stop_loss_pct:
            logger.warning(f"Stop loss too wide: {sl_distance_pct:.2f}% (max: {self.max_stop_loss_pct}%)")
            return False
        
        return True
    
    def _check_direction_consistency(self, signal_data: Dict[str, Any]) -> bool:
        """Check if direction is consistent with 200 EMA"""
        direction = signal_data.get('direction', '')
        ema_200 = signal_data.get('ema_200', '').lower()
        
        # Longs favored above 200 EMA
        if direction == 'LONG' and 'below' in ema_200:
            logger.warning(f"LONG signal but price below 200 EMA: {ema_200}")
            return False
        
        # Shorts favored below 200 EMA
        if direction == 'SHORT' and 'above' in ema_200:
            logger.warning(f"SHORT signal but price above 200 EMA: {ema_200}")
            return False
        
        return True
    
    def _check_risk_reward_ratio(self, signal_data: Dict[str, Any]) -> bool:
        """Check if risk/reward ratio is acceptable for 5m timeframe"""
        current_price = signal_data.get('current_price', 0)
        stop_loss = signal_data.get('stop_loss', 0)
        take_profit = signal_data.get('take_profit', 0)
        direction = signal_data.get('direction', '')
        
        if current_price <= 0 or stop_loss <= 0 or take_profit <= 0:
            logger.warning("Invalid prices for R/R calculation")
            return False
        
        # Calculate risk and reward
        if direction == 'LONG':
            risk = current_price - stop_loss
            reward = take_profit - current_price
        else:  # SHORT
            risk = stop_loss - current_price
            reward = current_price - take_profit
        
        if risk <= 0 or reward <= 0:
            logger.warning("Invalid risk/reward calculation")
            return False
        
        # For 5m timeframe, minimum R/R should be 1.5
        risk_reward = reward / risk
        if risk_reward < 1.5:
            logger.warning(f"R/R ratio too low: {risk_reward:.2f} (min: 1.5)")
            return False
        
        # For 5m, very high R/R (>3.0) may be unrealistic
        if risk_reward > 3.0:
            logger.warning(f"R/R ratio too high for 5m: {risk_reward:.2f}")
            return False
        
        return True
    
    def _check_volume_quality(self, signal_data: Dict[str, Any]) -> bool:
        """Check if volume supports the trade"""
        volume = signal_data.get('volume', '').lower()
        
        # Choppy or low-volume markets = NO TRADE
        if 'weak' in volume or 'low' in volume:
            logger.warning(f"Volume too weak for trade: {volume}")
            return False
        
        return True
    
    def _check_ema_alignment(self, signal_data: Dict[str, Any]) -> bool:
        """Check if EMA provides clear bias"""
        ema_200 = signal_data.get('ema_200', '').lower()
        
        # Neutral EMA is acceptable but less ideal
        if 'neutral' in ema_200:
            logger.info("200 EMA is neutral - proceed with caution")
            return True
        
        return True
    
    def _check_fvg_validity(self, signal_data: Dict[str, Any]) -> bool:
        """Check if Fair Value Gap aligns with direction"""
        direction = signal_data.get('direction', '')
        fvg = signal_data.get('fvg', '').lower()
        
        # FVG must logically respect direction
        if direction == 'LONG' and 'bearish' in fvg:
            logger.warning(f"LONG signal but FVG is bearish: {fvg}")
            return False
        
        if direction == 'SHORT' and 'bullish' in fvg:
            logger.warning(f"SHORT signal but FVG is bullish: {fvg}")
            return False
        
        # No FVG is acceptable
        if 'none' in fvg:
            logger.info("No Fair Value Gap present")
            return True
        
        return True
    
    def validate_llm_evaluation(self, llm_evaluation: Dict[str, Any]) -> bool:
        """
        Validate the LLM evaluation results
        
        Args:
            llm_evaluation: LLM evaluation results
            
        Returns:
            True if evaluation meets criteria, False otherwise
        """
        setup_grade = llm_evaluation.get('setup_grade', 'NO TRADE')
        confidence = llm_evaluation.get('confidence', 0)
        final_decision = llm_evaluation.get('final_decision', 'SKIP TRADE')
        
        # Check setup grade
        min_grade_index = self.grade_hierarchy.index(self.min_setup_grade)
        setup_grade_index = self.grade_hierarchy.index(setup_grade)
        
        if setup_grade_index < min_grade_index:
            logger.warning(f"Setup grade too low: {setup_grade} (min: {self.min_setup_grade})")
            return False
        
        # Check confidence
        if confidence < self.min_confidence:
            logger.warning(f"Confidence too low: {confidence} (min: {self.min_confidence})")
            return False
        
        # Check final decision
        if final_decision != 'TAKE TRADE':
            logger.warning(f"LLM decision: {final_decision}")
            return False
        
        return True
    
    def get_violations(self, signal_data: Dict[str, Any]) -> List[str]:
        """
        Get a list of rule violations for a signal
        Useful for debugging and providing feedback
        """
        violations = []
        
        # Check stop loss width
        current_price = signal_data.get('current_price', 0)
        stop_loss = signal_data.get('stop_loss', 0)
        if current_price > 0 and stop_loss > 0:
            sl_distance_pct = abs((stop_loss - current_price) / current_price * 100)
            if sl_distance_pct > self.max_stop_loss_pct:
                violations.append(f"Stop loss too wide: {sl_distance_pct:.2f}%")
        
        # Check direction consistency
        direction = signal_data.get('direction', '')
        ema_200 = signal_data.get('ema_200', '').lower()
        if direction == 'LONG' and 'below' in ema_200:
            violations.append("LONG signal but price below 200 EMA")
        elif direction == 'SHORT' and 'above' in ema_200:
            violations.append("SHORT signal but price above 200 EMA")
        
        # Check volume
        volume = signal_data.get('volume', '').lower()
        if 'weak' in volume or 'low' in volume:
            violations.append("Volume too weak for trading")
        
        return violations
