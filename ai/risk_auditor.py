"""
Risk Auditor - Assesses and manages risk for trading signals
"""

import os
import logging
from typing import Dict, Any
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class RiskAuditor:
    """Audits trading signals for risk management"""
    
    def __init__(self):
        self.max_risk_per_trade = float(os.getenv("MAX_RISK_PER_TRADE", 2.0))  # Percentage
        self.max_daily_risk = float(os.getenv("MAX_DAILY_RISK", 5.0))  # Percentage
        self.min_llm_score = int(os.getenv("MIN_LLM_SCORE", 70))
        self.trades_file = "logs/trades.csv"
        
    def assess_risk(self, signal_data: Dict[str, Any], llm_evaluation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform comprehensive risk assessment on a trading signal
        
        Args:
            signal_data: Dictionary containing signal information
            llm_evaluation: Dictionary with LLM evaluation results
            
        Returns:
            Dictionary with risk assessment results and approval status
        """
        risk_factors = {}
        
        # Check 1: LLM Score Threshold
        llm_score = llm_evaluation.get('score', 0)
        if llm_score < self.min_llm_score:
            return {
                'approved': False,
                'reason': f'LLM score ({llm_score}) below minimum threshold ({self.min_llm_score})',
                'risk_level': 'high',
                'risk_score': 100
            }
        
        # Check 2: Risk/Reward Ratio
        risk_reward = signal_data.get('risk_reward', 1.0)
        if risk_reward < 1.5:
            return {
                'approved': False,
                'reason': f'Risk/Reward ratio ({risk_reward}) too low (minimum: 1.5)',
                'risk_level': 'high',
                'risk_score': 85
            }
        
        # Check 3: Stop Loss Distance
        entry_price = signal_data.get('entry_price', 0)
        stop_loss = signal_data.get('stop_loss', 0)
        if entry_price > 0 and stop_loss > 0:
            sl_distance_pct = abs((stop_loss - entry_price) / entry_price * 100)
            if sl_distance_pct > self.max_risk_per_trade:
                return {
                    'approved': False,
                    'reason': f'Stop loss distance ({sl_distance_pct:.2f}%) exceeds max risk ({self.max_risk_per_trade}%)',
                    'risk_level': 'high',
                    'risk_score': 90
                }
            risk_factors['sl_distance'] = sl_distance_pct
        
        # Check 4: Daily Risk Exposure
        daily_risk = self._calculate_daily_risk()
        if daily_risk >= self.max_daily_risk:
            return {
                'approved': False,
                'reason': f'Daily risk exposure ({daily_risk:.2f}%) already at maximum ({self.max_daily_risk}%)',
                'risk_level': 'high',
                'risk_score': 95
            }
        
        # Check 5: Market Conditions (simplified)
        market_risk = self._assess_market_risk(signal_data)
        
        # Calculate overall risk score (0-100, lower is better)
        risk_score = self._calculate_risk_score(risk_factors, llm_score, market_risk)
        
        # Determine approval based on risk score
        approved = risk_score < 60
        
        # Determine risk level
        if risk_score < 30:
            risk_level = 'low'
        elif risk_score < 60:
            risk_level = 'medium'
        else:
            risk_level = 'high'
        
        return {
            'approved': approved,
            'reason': f'Risk score: {risk_score:.1f}/100' if approved else f'Risk score ({risk_score:.1f}/100) too high',
            'risk_level': risk_level,
            'risk_score': risk_score,
            'daily_risk_exposure': daily_risk,
            'risk_factors': risk_factors
        }
    
    def _calculate_daily_risk(self) -> float:
        """Calculate today's risk exposure from completed trades"""
        try:
            if not os.path.exists(self.trades_file):
                return 0.0
            
            df = pd.read_csv(self.trades_file)
            
            # Filter for today's trades
            today = datetime.now().strftime('%Y-%m-%d')
            today_trades = df[df['date'].str.contains(today)]
            
            # Calculate total risk
            total_risk = today_trades['risk_amount'].sum() if 'risk_amount' in df.columns else 0.0
            
            return total_risk
            
        except Exception as e:
            logger.error(f"Error calculating daily risk: {str(e)}")
            return 0.0
    
    def _assess_market_risk(self, signal_data: Dict[str, Any]) -> float:
        """
        Assess market risk based on signal data
        This is a simplified version - in production, you'd use real market data
        """
        market_risk = 0.5  # Base risk
        
        # Increase risk for volatile symbols
        symbol = signal_data.get('symbol', '').upper()
        if 'BTC' in symbol or 'ETH' in symbol:
            market_risk += 0.1
        
        # Adjust based on timeframe
        timeframe = signal_data.get('timeframe', '').lower()
        if '1m' in timeframe or '5m' in timeframe:
            market_risk += 0.2
        elif '1h' in timeframe or '4h' in timeframe:
            market_risk += 0.1
        
        return min(market_risk, 1.0)
    
    def _calculate_risk_score(self, risk_factors: Dict[str, float], llm_score: int, market_risk: float) -> float:
        """
        Calculate overall risk score (0-100, lower is better)
        """
        score = 0.0
        
        # LLM Score impact (inverse - higher score = lower risk)
        llm_risk = (100 - llm_score) * 0.3
        score += llm_risk
        
        # Stop loss distance impact
        if 'sl_distance' in risk_factors:
            sl_risk = risk_factors['sl_distance'] * 2.5
            score += sl_risk
        
        # Market risk impact
        market_risk_score = market_risk * 20
        score += market_risk_score
        
        # Daily risk exposure impact
        daily_risk = self._calculate_daily_risk()
        daily_risk_score = (daily_risk / self.max_daily_risk) * 15
        score += daily_risk_score
        
        return min(score, 100.0)
    
    def log_trade(self, signal_data: Dict[str, Any], risk_assessment: Dict[str, Any]):
        """Log the trade to CSV for tracking"""
        try:
            trade_record = {
                'timestamp': datetime.now().isoformat(),
                'date': datetime.now().strftime('%Y-%m-%d'),
                'symbol': signal_data.get('symbol', 'N/A'),
                'action': signal_data.get('action', 'N/A'),
                'entry_price': signal_data.get('entry_price', 0),
                'stop_loss': signal_data.get('stop_loss', 0),
                'take_profit': signal_data.get('take_profit', 0),
                'risk_reward': signal_data.get('risk_reward', 0),
                'llm_score': risk_assessment.get('llm_score', 0),
                'risk_score': risk_assessment.get('risk_score', 0),
                'approved': risk_assessment.get('approved', False),
                'risk_amount': risk_factors.get('sl_distance', 0) if 'risk_factors' in locals() else 0
            }
            
            # Append to CSV
            df = pd.DataFrame([trade_record])
            df.to_csv(self.trades_file, mode='a', header=not os.path.exists(self.trades_file), index=False)
            
            logger.info(f"Trade logged: {signal_data.get('symbol')}")
            
        except Exception as e:
            logger.error(f"Error logging trade: {str(e)}")
