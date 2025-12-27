"""
LLM Evaluator - Evaluates SOL/USDT trading signals using AI models
"""

import os
import logging
from typing import Dict, Any
from openai import OpenAI

logger = logging.getLogger(__name__)


class LLMEvaluator:
    """Evaluates SOL/USDT trading signals using Large Language Models"""
    
    def __init__(self):
        self.client = None
        self.api_key = os.getenv("OPENAI_API_KEY")
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
            logger.info("OpenAI client initialized")
        else:
            logger.warning("OpenAI API key not found, using mock evaluation")
    
    def evaluate_signal(self, signal_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a SOL/USDT trading signal using LLM
        
        Args:
            signal_data: Dictionary containing signal information with technical indicators
            
        Returns:
            Dictionary with evaluation results including score and formatted output
        """
        if not self.client:
            return self._mock_evaluate_signal(signal_data)
        
        try:
            # Construct prompt for the LLM
            prompt = self._construct_prompt(signal_data)
            
            # Call the LLM
            response = self.client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4"),
                messages=[
                    {
                        "role": "system",
                        "content": """You are an AI trading signal evaluator for SOL/USDT.

You do NOT predict price.
You evaluate setup quality and probability only.

Strategy Components (MANDATORY):
- 200 EMA for trend bias
- Impulse MACD for momentum
- Volume for confirmation
- Fair Value Gaps for continuation or reversal context

Rules:
- Longs favored above 200 EMA
- Shorts favored below 200 EMA
- Momentum must align with direction
- Volume must confirm
- FVGs must be logically respected
- Choppy or low-volume markets = NO TRADE

Risk Constraints:
- Stops must be tight and logical
- Stops at structure invalidation or FVG failure
- Take profit must be realistic for 5m movement
- If risk is too high for 50x leverage → NO TRADE

Output STRICTLY in this format:

PAIR: SOL/USDT
TIMEFRAME: 5m

SETUP GRADE: A+ / A / B / C / NO TRADE
DIRECTION: LONG / SHORT / NONE
CONFIDENCE: 0–100

CURRENT PRICE: <number>
STOP LOSS: <number>
TAKE PROFIT: <number>

STRATEGY ALIGNMENT:
- 200 EMA: above/below/neutral
- Impulse MACD: bullish/bearish/weak
- Volume: expanding/average/weak
- Fair Value Gap: bullish/bearish/none

FINAL DECISION: TAKE TRADE / SKIP TRADE

Prefer NO TRADE over weak setups.
Do not hallucinate.
Do not adjust strategy rules."""
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=800
            )
            
            # Parse the response
            evaluation_text = response.choices[0].message.content
            return self._parse_evaluation(evaluation_text)
            
        except Exception as e:
            logger.error(f"Error in LLM evaluation: {str(e)}")
            return {
                "score": 0,
                "raw_output": f"Evaluation failed: {str(e)}",
                "setup_grade": "NO TRADE",
                "direction": "NONE",
                "confidence": 0,
                "final_decision": "SKIP TRADE"
            }
    
    def _construct_prompt(self, signal_data: Dict[str, Any]) -> str:
        """Construct the prompt for the LLM"""
        prompt = f"""Evaluate the following SOL/USDT trading signal:

Market Data:
- Current Price: {signal_data.get('current_price', 'N/A')}
- Timeframe: 5-minute
- Leverage: 50x

Technical Indicators:
- 200 EMA: {signal_data.get('ema_200', 'N/A')}
- Impulse MACD: {signal_data.get('impulse_macd', 'N/A')}
- Volume: {signal_data.get('volume', 'N/A')}
- Fair Value Gap: {signal_data.get('fvg', 'N/A')}

Proposed Setup:
- Direction: {signal_data.get('direction', 'N/A')}
- Stop Loss: {signal_data.get('stop_loss', 'N/A')}
- Take Profit: {signal_data.get('take_profit', 'N/A')}

Additional Context:
- {signal_data.get('notes', 'No additional notes')}

Evaluate setup quality and probability. Output in the strict format specified."""
        return prompt
    
    def _parse_evaluation(self, evaluation_text: str) -> Dict[str, Any]:
        """Parse the LLM evaluation response"""
        result = {
            "raw_output": evaluation_text,
            "setup_grade": "NO TRADE",
            "direction": "NONE",
            "confidence": 0,
            "current_price": 0,
            "stop_loss": 0,
            "take_profit": 0,
            "strategy_alignment": {},
            "final_decision": "SKIP TRADE"
        }
        
        lines = evaluation_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Parse SETUP GRADE
            if "SETUP GRADE:" in line:
                result["setup_grade"] = line.split(":")[1].strip()
            
            # Parse DIRECTION
            elif "DIRECTION:" in line:
                result["direction"] = line.split(":")[1].strip()
            
            # Parse CONFIDENCE
            elif "CONFIDENCE:" in line:
                try:
                    result["confidence"] = int(line.split(":")[1].strip())
                except ValueError:
                    pass
            
            # Parse CURRENT PRICE
            elif "CURRENT PRICE:" in line:
                try:
                    result["current_price"] = float(line.split(":")[1].strip())
                except ValueError:
                    pass
            
            # Parse STOP LOSS
            elif "STOP LOSS:" in line:
                try:
                    result["stop_loss"] = float(line.split(":")[1].strip())
                except ValueError:
                    pass
            
            # Parse TAKE PROFIT
            elif "TAKE PROFIT:" in line:
                try:
                    result["take_profit"] = float(line.split(":")[1].strip())
                except ValueError:
                    pass
            
            # Parse FINAL DECISION
            elif "FINAL DECISION:" in line:
                result["final_decision"] = line.split(":")[1].strip()
            
            # Parse STRATEGY ALIGNMENT
            elif "200 EMA:" in line:
                result["strategy_alignment"]["ema_200"] = line.split(":")[1].strip()
            elif "Impulse MACD:" in line:
                result["strategy_alignment"]["impulse_macd"] = line.split(":")[1].strip()
            elif "Volume:" in line and "STRATEGY" not in line:
                result["strategy_alignment"]["volume"] = line.split(":")[1].strip()
            elif "Fair Value Gap:" in line:
                result["strategy_alignment"]["fvg"] = line.split(":")[1].strip()
        
        # Calculate score based on setup grade and confidence
        grade_scores = {
            "A+": 95,
            "A": 85,
            "B": 70,
            "C": 50,
            "NO TRADE": 0
        }
        result["score"] = grade_scores.get(result["setup_grade"], 0)
        
        return result
    
    def _mock_evaluate_signal(self, signal_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock evaluation when no API key is available"""
        logger.info("Using mock LLM evaluation")
        
        # Simple rule-based mock evaluation
        direction = signal_data.get('direction', '').upper()
        ema_200 = signal_data.get('ema_200', '').lower()
        
        score = 0
        setup_grade = "NO TRADE"
        final_decision = "SKIP TRADE"
        
        # Check 200 EMA alignment
        if direction == "LONG" and "above" in ema_200:
            score += 30
        elif direction == "SHORT" and "below" in ema_200:
            score += 30
        else:
            score += 10
        
        # Add base score for other factors
        score += 20
        
        # Determine grade
        if score >= 80:
            setup_grade = "A"
            final_decision = "TAKE TRADE"
        elif score >= 60:
            setup_grade = "B"
            final_decision = "TAKE TRADE"
        elif score >= 40:
            setup_grade = "C"
            final_decision = "SKIP TRADE"
        else:
            setup_grade = "NO TRADE"
            final_decision = "SKIP TRADE"
        
        return {
            "score": score,
            "setup_grade": setup_grade,
            "direction": direction,
            "confidence": min(score + 10, 100),
            "current_price": signal_data.get('current_price', 0),
            "stop_loss": signal_data.get('stop_loss', 0),
            "take_profit": signal_data.get('take_profit', 0),
            "strategy_alignment": {
                "ema_200": ema_200,
                "impulse_macd": "neutral",
                "volume": "average",
                "fvg": "none"
            },
            "final_decision": final_decision,
            "raw_output": "Mock evaluation - no API key configured"
        }
