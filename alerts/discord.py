"""
Discord Alert - Sends SOL/USDT trading alerts to Discord channels
"""

import os
import logging
from typing import Dict, Any
from datetime import datetime
import requests

logger = logging.getLogger(__name__)


class DiscordAlert:
    """Handles sending SOL/USDT alerts to Discord"""
    
    def __init__(self):
        self.webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
        
        if not self.webhook_url:
            logger.warning("Discord webhook URL not configured - alerts will be logged only")
        else:
            logger.info("Discord alert system initialized")
    
    def send_solusdt_alert(self, signal_data: Dict[str, Any], llm_result: Dict[str, Any]):
        """
        Send a SOL/USDT trading alert to Discord
        
        Args:
            signal_data: Parsed trading signal
            llm_result: LLM evaluation results
        """
        if not self.webhook_url:
            logger.warning("Discord webhook not configured, skipping alert")
            self._log_alert(signal_data, llm_result)
            return
        
        try:
            embed = self._create_solusdt_embed(signal_data, llm_result)
            
            payload = {
                "username": "SOL/USDT Alert Agent",
                "avatar_url": "https://i.imgur.com/your-avatar.png",
                "embeds": [embed]
            }
            
            response = requests.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 204:
                logger.info(f"Alert sent to Discord: {signal_data['direction']} @ {signal_data['current_price']}")
            else:
                logger.error(f"Failed to send Discord alert: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error sending Discord alert: {str(e)}")
            self._log_alert(signal_data, llm_result)
    
    def _create_solusdt_embed(self, signal_data: Dict[str, Any], 
                           llm_result: Dict[str, Any]) -> Dict[str, Any]:
        """Create Discord embed with SOL/USDT alert details"""
        
        # Determine color based on direction
        color = 0x00ff00 if signal_data['direction'] == 'LONG' else 0xff0000
        
        # Determine emoji based on setup grade
        setup_grade = llm_result.get('setup_grade', 'NO TRADE')
        grade_emoji = self._get_grade_emoji(setup_grade)
        
        embed = {
            "title": f"{grade_emoji} **{signal_data['direction']}** - SOL/USDT",
            "color": color,
            "fields": [
                {
                    "name": "💰 Current Price",
                    "value": f"**{signal_data['current_price']} USDT**",
                    "inline": True
                },
                {
                    "name": "🛑 Stop Loss",
                    "value": f"{signal_data['stop_loss']} USDT",
                    "inline": True
                },
                {
                    "name": "🎯 Take Profit",
                    "value": f"{signal_data['take_profit']} USDT",
                    "inline": True
                },
                {
                    "name": "\u200b",
                    "value": "\u200b",
                    "inline": False
                },
                {
                    "name": "📊 Setup Grade",
                    "value": f"**{setup_grade}**",
                    "inline": True
                },
                {
                    "name": "🎲 Confidence",
                    "value": f"{llm_result.get('confidence', 0)}/100",
                    "inline": True
                },
                {
                    "name": "\u200b",
                    "value": "\u200b",
                    "inline": False
                },
                {
                    "name": "📈 Strategy Alignment",
                    "value": "\u200b",
                    "inline": False
                },
                {
                    "name": "200 EMA",
                    "value": signal_data.get('ema_200', 'N/A'),
                    "inline": True
                },
                {
                    "name": "Impulse MACD",
                    "value": signal_data.get('impulse_macd', 'N/A'),
                    "inline": True
                },
                {
                    "name": "Volume",
                    "value": signal_data.get('volume', 'N/A'),
                    "inline": True
                },
                {
                    "name": "FVG",
                    "value": signal_data.get('fvg', 'N/A'),
                    "inline": True
                }
            ],
            "footer": {
                "text": f"SOL/USDT Alert Agent | 50x Leverage | 5m Timeframe | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            }
        }
        
        # Add notes if available
        if signal_data.get('notes'):
            embed['fields'].append({
                "name": "📝 Notes",
                "value": signal_data['notes'],
                "inline": False
            })
        
        return embed
    
    def _get_grade_emoji(self, grade: str) -> str:
        """Get emoji for setup grade"""
        grade_emojis = {
            "A+": "🌟",
            "A": "✨",
            "B": "✅",
            "C": "⚠️",
            "NO TRADE": "❌"
        }
        return grade_emojis.get(grade, "📊")
    
    def _log_alert(self, signal_data: Dict[str, Any], llm_result: Dict[str, Any]):
        """Log alert to file when Discord is not available"""
        logger.info("="*60)
        logger.info("SOL/USDT TRADING SIGNAL ALERT")
        logger.info("="*60)
        logger.info(f"Direction: {signal_data['direction']}")
        logger.info(f"Current Price: {signal_data['current_price']} USDT")
        logger.info(f"Stop Loss: {signal_data['stop_loss']} USDT")
        logger.info(f"Take Profit: {signal_data['take_profit']} USDT")
        logger.info(f"Setup Grade: {llm_result.get('setup_grade', 'N/A')}")
        logger.info(f"Confidence: {llm_result.get('confidence', 0)}/100")
        logger.info(f"200 EMA: {signal_data.get('ema_200', 'N/A')}")
        logger.info(f"Impulse MACD: {signal_data.get('impulse_macd', 'N/A')}")
        logger.info(f"Volume: {signal_data.get('volume', 'N/A')}")
        logger.info(f"FVG: {signal_data.get('fvg', 'N/A')}")
        if signal_data.get('notes'):
            logger.info(f"Notes: {signal_data['notes']}")
        logger.info("="*60)
    
    def send_error_alert(self, error_message: str):
        """Send an error alert to Discord"""
        if not self.webhook_url:
            logger.error(error_message)
            return
        
        try:
            embed = {
                "title": "⚠️ SOL/USDT Alert Agent Error",
                "description": error_message,
                "color": 0xff0000,
                "footer": {
                    "text": f"SOL/USDT Alert Agent | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                }
            }
            
            payload = {
                "username": "SOL/USDT Alert Agent",
                "embeds": [embed]
            }
            
            requests.post(self.webhook_url, json=payload)
            logger.info("Error alert sent to Discord")
            
        except Exception as e:
            logger.error(f"Error sending error alert: {str(e)}")
    
    def send_status_update(self, status_message: str):
        """Send a status update to Discord"""
        if not self.webhook_url:
            logger.info(status_message)
            return
        
        try:
            embed = {
                "title": "📊 SOL/USDT Alert Agent Status",
                "description": status_message,
                "color": 0x00aaff,
                "footer": {
                    "text": f"SOL/USDT Alert Agent | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                }
            }
            
            payload = {
                "username": "SOL/USDT Alert Agent",
                "embeds": [embed]
            }
            
            requests.post(self.webhook_url, json=payload)
            logger.info("Status update sent to Discord")
            
        except Exception as e:
            logger.error(f"Error sending status update: {str(e)}")
