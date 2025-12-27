"""
Data Parser - Parses and validates SOL/USDT trading signal data
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class DataParser:
    """Parses and validates SOL/USDT trading signal data"""
    
    def __init__(self):
        self.required_fields = ['current_price', 'direction', 'stop_loss', 'take_profit']
        self.valid_directions = ['LONG', 'SHORT']
        logger.info("Data parser initialized for SOL/USDT")
    
    def parse_signal(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse raw SOL/USDT trading signal data into a standardized format
        
        Args:
            raw_data: Raw signal data from webhook
            
        Returns:
            Parsed and normalized signal dictionary
        """
        try:
            parsed = {}
            
            # Parse current price
            parsed['current_price'] = self._parse_price(raw_data.get('current_price'))
            
            # Parse direction
            parsed['direction'] = self._parse_direction(raw_data.get('direction'))
            
            # Parse stop loss and take profit
            parsed['stop_loss'] = self._parse_price(raw_data.get('stop_loss'))
            parsed['take_profit'] = self._parse_price(raw_data.get('take_profit'))
            
            # Parse technical indicators
            parsed['ema_200'] = self._parse_ema(raw_data.get('ema_200', ''), raw_data.get('current_price'))
            parsed['impulse_macd'] = self._parse_macd(raw_data.get('impulse_macd', ''))
            parsed['volume'] = self._parse_volume(raw_data.get('volume', ''))
            parsed['fvg'] = self._parse_fvg(raw_data.get('fvg', ''))
            
            # Parse additional fields
            parsed['notes'] = raw_data.get('notes', '')
            parsed['timestamp'] = raw_data.get('timestamp', '')
            parsed['source'] = raw_data.get('source', 'webhook')
            
            # Validate parsed data
            validation_errors = self._validate_parsed_data(parsed)
            if validation_errors:
                logger.warning(f"Validation errors: {validation_errors}")
            
            logger.info(f"Successfully parsed signal: {parsed['direction']} @ {parsed['current_price']}")
            return parsed
            
        except Exception as e:
            logger.error(f"Error parsing signal: {str(e)}")
            raise ValueError(f"Failed to parse signal: {str(e)}")
    
    def _parse_price(self, price: Any) -> Optional[float]:
        """Parse price value"""
        if price is None or price == '':
            raise ValueError("Price is required")
        
        try:
            price_float = float(price)
            if price_float <= 0:
                raise ValueError("Price must be positive")
            return price_float
        except (ValueError, TypeError):
            logger.error(f"Invalid price value: {price}")
            raise ValueError(f"Invalid price value: {price}")
    
    def _parse_direction(self, direction: str) -> str:
        """Parse and validate trading direction"""
        if not direction:
            raise ValueError("Direction is required")
        
        direction = direction.upper().strip()
        
        if direction not in self.valid_directions:
            raise ValueError(f"Direction must be either 'LONG' or 'SHORT', got: {direction}")
        
        return direction
    
    def _parse_ema(self, ema: str, current_price: float) -> str:
        """Parse 200 EMA indicator - normalize to above/below/neutral"""
        if not ema:
            return "neutral"
        
        ema = str(ema).lower().strip()
        
        # If it's a numeric value, compare to current price
        try:
            ema_value = float(ema)
            if ema_value < current_price:
                return "above (bullish)"
            elif ema_value > current_price:
                return "below (bearish)"
            else:
                return "neutral"
        except ValueError:
            # If it's already text, normalize it
            if "above" in ema or "bullish" in ema:
                return "above (bullish)"
            elif "below" in ema or "bearish" in ema:
                return "below (bearish)"
            else:
                return ema
    
    def _parse_macd(self, macd: str) -> str:
        """Parse Impulse MACD indicator"""
        if not macd:
            return "neutral"
        
        macd = str(macd).lower().strip()
        
        if "bullish" in macd or "positive" in macd or "buy" in macd:
            return "bullish"
        elif "bearish" in macd or "negative" in macd or "sell" in macd:
            return "bearish"
        elif "weak" in macd or "low" in macd:
            return "weak"
        else:
            return macd
    
    def _parse_volume(self, volume: str) -> str:
        """Parse Volume indicator"""
        if not volume:
            return "average"
        
        volume = str(volume).lower().strip()
        
        if "high" in volume or "expanding" in volume or "strong" in volume or "above" in volume:
            return "expanding"
        elif "low" in volume or "weak" in volume or "below" in volume:
            return "weak"
        elif "average" in volume or "normal" in volume:
            return "average"
        else:
            # If it's a numeric value, assume it's a factor
            try:
                vol_factor = float(volume)
                if vol_factor > 1.5:
                    return "expanding"
                elif vol_factor < 0.5:
                    return "weak"
                else:
                    return "average"
            except ValueError:
                return volume
    
    def _parse_fvg(self, fvg: str) -> str:
        """Parse Fair Value Gap indicator"""
        if not fvg:
            return "none"
        
        fvg = str(fvg).lower().strip()
        
        if "bullish" in fvg or "buy" in fvg or "long" in fvg or "up" in fvg:
            return "bullish"
        elif "bearish" in fvg or "sell" in fvg or "short" in fvg or "down" in fvg:
            return "bearish"
        elif "none" in fvg or "no" in fvg:
            return "none"
        else:
            return fvg
    
    def _validate_parsed_data(self, parsed: Dict[str, Any]) -> list:
        """Validate parsed signal data"""
        errors = []
        
        # Check required fields
        if not parsed['current_price']:
            errors.append("Missing current price")
        
        if not parsed['direction']:
            errors.append("Missing direction")
        
        if parsed['stop_loss'] is None or parsed['stop_loss'] <= 0:
            errors.append("Invalid stop loss")
        
        if parsed['take_profit'] is None or parsed['take_profit'] <= 0:
            errors.append("Invalid take profit")
        
        # Check stop loss and take profit logic based on direction
        if parsed['direction'] == 'LONG':
            if parsed['stop_loss'] >= parsed['current_price']:
                errors.append("Stop loss must be below current price for LONG")
            if parsed['take_profit'] <= parsed['current_price']:
                errors.append("Take profit must be above current price for LONG")
        else:  # SHORT
            if parsed['stop_loss'] <= parsed['current_price']:
                errors.append("Stop loss must be above current price for SHORT")
            if parsed['take_profit'] >= parsed['current_price']:
                errors.append("Take profit must be below current price for SHORT")
        
        # Check if stop loss is too wide for 50x leverage
        if parsed['current_price'] > 0:
            sl_distance_pct = abs((parsed['stop_loss'] - parsed['current_price']) / parsed['current_price'] * 100)
            if sl_distance_pct > 2.0:  # More than 2% is too risky for 50x
                errors.append(f"Stop loss too wide ({sl_distance_pct:.2f}%) for 50x leverage")
        
        return errors
    
    def format_signal_for_display(self, parsed: Dict[str, Any]) -> str:
        """Format parsed signal for display/logging"""
        return (
            f"Direction: {parsed['direction']} | "
            f"Price: {parsed['current_price']} | "
            f"SL: {parsed['stop_loss']} | "
            f"TP: {parsed['take_profit']} | "
            f"200 EMA: {parsed['ema_200']} | "
            f"MACD: {parsed['impulse_macd']} | "
            f"Volume: {parsed['volume']} | "
            f"FVG: {parsed['fvg']}"
        )
