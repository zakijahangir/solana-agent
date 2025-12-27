"""
Webhook Receiver - Handles incoming webhook requests with trading signals
"""

import logging
from typing import Dict, Any, Callable
from flask import Flask, request, jsonify

logger = logging.getLogger(__name__)


class WebhookReceiver:
    """Receives and processes webhook requests"""
    
    def __init__(self):
        self.app = Flask(__name__)
        self._setup_routes()
        logger.info("Webhook receiver initialized")
    
    def _normalize_field_names(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize field names to match project conventions
        
        Args:
            data: Dictionary with potentially different field names
            
        Returns:
            Dictionary with normalized field names
        """
        # Create a copy to avoid modifying original
        normalized = data.copy()
        
        # Map alternate field names to standard names
        field_mapping = {
            "fair_value_gap": "fvg",
            "entry_price": "current_price",
            "symbol": "current_price",  # For backward compatibility
        }
        
        # Apply normalization
        for old_name, new_name in field_mapping.items():
            if old_name in normalized and new_name not in normalized:
                normalized[new_name] = normalized[old_name]
                # Remove old field if different
                if old_name != new_name:
                    del normalized[old_name]
        
        return normalized
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/health', methods=['GET'])
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'service': 'AI Trading Signal Agent'
            }), 200
        
        @self.app.route('/webhook', methods=['POST'])
        def receive_webhook():
            """Main webhook endpoint for receiving SOL/USDT trading signals"""
            try:
                # Get JSON data from request
                signal_data = request.get_json()
                
                if not signal_data:
                    logger.warning("Received empty webhook request")
                    return jsonify({
                        'error': 'No data provided'
                    }), 400
                
                # Validate required market data fields
                required_fields = [
                    "current_price",
                    "ema_200",
                    "impulse_macd",
                    "volume",
                    "fair_value_gap"  # Will be normalized to 'fvg'
                ]
                
                for field in required_fields:
                    if field not in signal_data:
                        return jsonify({
                            'error': f'Missing required field: {field}'
                        }), 400
                
                # Normalize field names
                signal_data = self._normalize_field_names(signal_data)
                
                # Validate required trading fields
                trading_fields = ["direction", "stop_loss", "take_profit"]
                missing_trading_fields = [f for f in trading_fields if f not in signal_data]
                if missing_trading_fields:
                    return jsonify({
                        'error': f'Missing required trading fields: {", ".join(missing_trading_fields)}'
                    }), 400
                
                logger.info(f"Received webhook signal: {signal_data.get('direction', 'unknown')} @ {signal_data.get('current_price', 'N/A')}")
                
                # Process the signal (callback will be set when starting server)
                if hasattr(self, 'signal_callback') and self.signal_callback:
                    result = self.signal_callback(signal_data)
                    
                    if result:
                        return jsonify({
                            'status': 'success',
                            'message': 'Signal processed successfully'
                        }), 200
                    else:
                        return jsonify({
                            'status': 'rejected',
                            'message': 'Signal rejected by evaluation'
                        }), 200
                else:
                    logger.error("No signal callback registered")
                    return jsonify({
                        'error': 'Server not properly configured'
                    }), 500
                    
            except Exception as e:
                logger.error(f"Error processing webhook: {str(e)}")
                return jsonify({
                    'error': f'Internal server error: {str(e)}'
                }), 500
        
        @self.app.errorhandler(404)
        def not_found(error):
            return jsonify({'error': 'Endpoint not found'}), 404
        
        @self.app.errorhandler(500)
        def internal_error(error):
            return jsonify({'error': 'Internal server error'}), 500
    
    def start_server(self, port: int = 5000, signal_callback: Callable = None):
        """
        Start the Flask webhook server
        
        Args:
            port: Port number to listen on
            signal_callback: Callback function to process received signals
        """
        if signal_callback:
            self.signal_callback = signal_callback
        
        logger.info(f"Starting webhook server on port {port}")
        
        try:
            # Run the Flask app
            self.app.run(
                host='0.0.0.0',
                port=port,
                debug=False,
                threaded=True
            )
        except KeyboardInterrupt:
            logger.info("Server stopped by user")
        except Exception as e:
            logger.error(f"Error starting server: {str(e)}")
            raise
    
    def get_app(self):
        """Return the Flask app instance (useful for testing)"""
        return self.app


def create_test_signal(direction: str = "LONG") -> Dict[str, Any]:
    """
    Create a test SOL/USDT trading signal for development/testing
    
    Args:
        direction: LONG or SHORT
        
    Returns:
        Dictionary with sample SOL/USDT trading signal data
    """
    import random
    
    base_price = 145.50  # Sample SOL price
    
    if direction == "LONG":
        return {
            'current_price': base_price,
            'direction': 'LONG',
            'stop_loss': base_price * 0.99,  # ~1% below (within 2% limit)
            'take_profit': base_price * 1.015,  # ~1.5% above
            'ema_200': 'above (bullish)',
            'impulse_macd': 'bullish',
            'volume': 'expanding',
            'fvg': 'bullish',
            'notes': 'Test LONG signal for SOL/USDT'
        }
    else:  # SHORT
        return {
            'current_price': base_price,
            'direction': 'SHORT',
            'stop_loss': base_price * 1.01,  # ~1% above (within 2% limit)
            'take_profit': base_price * 0.985,  # ~1.5% below
            'ema_200': 'below (bearish)',
            'impulse_macd': 'bearish',
            'volume': 'expanding',
            'fvg': 'bearish',
            'notes': 'Test SHORT signal for SOL/USDT'
        }
