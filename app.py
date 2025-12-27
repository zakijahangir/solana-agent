"""
SOL/USDT Alert Agent - Main Application Entry Point
"""

import os
import logging
from dotenv import load_dotenv

from data.webhook_receiver import WebhookReceiver
from ai.llm_evaluator import LLMEvaluator
from ai.risk_auditor import RiskAuditor
from utils.parser import DataParser
from utils.rules import TradingRules
from alerts.discord import DiscordAlert

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class SolusdtAlertAgent:
    """Main agent class for processing SOL/USDT trading signals"""
    
    def __init__(self):
        self.parser = DataParser()
        self.rules = TradingRules()
        self.llm_evaluator = LLMEvaluator()
        self.risk_auditor = RiskAuditor()
        self.discord_alert = DiscordAlert()
        self.webhook_receiver = WebhookReceiver()
        
    def process_signal(self, signal_data):
        """
        Process a SOL/USDT trading signal through the entire pipeline:
        1. Parse the signal data
        2. Apply trading rules
        3. Evaluate with LLM
        4. Validate LLM evaluation
        5. Send alert if valid
        """
        try:
            # Step 1: Parse the signal
            parsed_signal = self.parser.parse_signal(signal_data)
            logger.info(f"Parsed signal: {self.parser.format_signal_for_display(parsed_signal)}")
            
            # Step 2: Apply trading rules
            if not self.rules.validate_signal(parsed_signal):
                violations = self.rules.get_violations(parsed_signal)
                logger.warning(f"Signal failed trading rules: {violations}")
                return False
            
            # Step 3: LLM Evaluation
            llm_result = self.llm_evaluator.evaluate_signal(parsed_signal)
            logger.info(f"LLM evaluation: Grade={llm_result.get('setup_grade')}, Score={llm_result.get('score')}")
            
            # Step 4: Validate LLM evaluation
            if not self.rules.validate_llm_evaluation(llm_result):
                logger.warning(f"LLM evaluation failed validation: {llm_result.get('final_decision')}")
                return False
            
            # Step 5: Send alert if passes all checks
            if llm_result.get('final_decision') == 'TAKE TRADE':
                self.discord_alert.send_solusdt_alert(parsed_signal, llm_result)
                logger.info("Alert sent successfully")
                return True
            else:
                logger.warning(f"Signal rejected by LLM: {llm_result.get('final_decision')}")
                return False
                
        except Exception as e:
            logger.error(f"Error processing signal: {str(e)}")
            return False
    
    def start_webhook_server(self, port=5000):
        """Start the webhook server to receive trading signals"""
        logger.info(f"Starting SOL/USDT webhook server on port {port}")
        self.webhook_receiver.start_server(port, self.process_signal)


def main():
    """Main entry point"""
    agent = SolusdtAlertAgent()
    
    # Start the webhook server
    agent.start_webhook_server()


if __name__ == "__main__":
    main()
