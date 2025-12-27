# SOL/USDT Alert Agent

An intelligent trading signal agent specifically designed for SOL/USDT on 5-minute timeframe with 50x leverage. Uses AI/LLM to evaluate setup quality and applies strict risk management rules.

## Trading Strategy

### Market Conditions
- **Pair**: SOL/USDT
- **Timeframe**: 5-minute
- **Leverage**: 50x

### Strategy Components (MANDATORY)
- **200 EMA** - Trend bias indicator
- **Impulse MACD** - Momentum confirmation
- **Volume** - Volume analysis for trade confirmation
- **Fair Value Gaps (FVG)** - Continuation or reversal context

### Trading Rules
- **Longs favored** when price is above 200 EMA
- **Shorts favored** when price is below 200 EMA
- **Momentum** must align with direction
- **Volume** must confirm the trade
- **FVGs** must be logically respected
- **Choppy or low-volume markets** = NO TRADE

### Risk Constraints
- **Stop Loss**: Must be tight and logical (max 2% for 50x leverage)
- **Stop Loss Placement**: At structure invalidation or FVG failure
- **Take Profit**: Must be realistic for 5m movement
- **Risk/Reward**: Minimum 1.5, maximum 3.0 (realistic for 5m)
- **High Risk** for 50x leverage → NO TRADE

## Project Structure

```
ai_trading_signal_agent/
├── app.py                      # Main application entry point
├── ai/
│   ├── llm_evaluator.py       # LLM-based signal evaluation
│   └── risk_auditor.py        # Risk assessment and management
├── data/
│   └── webhook_receiver.py    # Flask webhook server
├── utils/
│   ├── parser.py              # Data parsing and validation
│   └── rules.py               # SOL/USDT trading rules engine
├── alerts/
│   └── discord.py             # Discord notification system
├── logs/
│   └── trades.csv             # Trade log file
├── requirements.txt           # Python dependencies
├── .env                       # Environment variables
└── README.md                  # This file
```

## Features

- **Webhook Receiver**: Flask-based server to receive SOL/USDT signals
- **AI Evaluation**: Uses OpenAI GPT models to evaluate setup quality
- **Strict Risk Management**: 2% max stop loss for 50x leverage
- **Strategy Validation**: Ensures all strategy components are met
- **Discord Alerts**: Rich embed alerts with complete analysis
- **Trade Logging**: CSV-based logging of all processed signals

## Setup Instructions

### 1. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
cd ai_trading_signal_agent
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
cd ai_trading_signal_agent
venv\Scripts\activate.bat
```

**Linux/Mac:**
```bash
cd ai_trading_signal_agent
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Edit the `.env` file and add your API keys:

- **OpenAI API Key**: Get from https://platform.openai.com/api-keys
- **Discord Webhook URL**: Create a webhook in your Discord server settings

### 4. Run the Application

```bash
python app.py
```

The webhook server will start on port 5000 (or the port specified in `.env`).

## Usage

### Sending a SOL/USDT Trading Signal

Send a POST request to `http://localhost:5000/webhook` with JSON data:

```bash
curl -X POST http://localhost:5000/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "current_price": 145.50,
    "direction": "LONG",
    "stop_loss": 144.80,
    "take_profit": 146.50,
    "ema_200": "above (bullish)",
    "impulse_macd": "bullish",
    "volume": "expanding",
    "fvg": "bullish",
    "notes": "Strong support level with volume confirmation"
  }'
```

### Signal Format

The webhook accepts the following fields:

**Required Fields:**
- `current_price` - Current SOL price in USDT
- `direction` - "LONG" or "SHORT"
- `stop_loss` - Stop loss price
- `take_profit` - Take profit price

**Technical Indicators:**
- `ema_200` - 200 EMA value or status (e.g., "above (bullish)", "below (bearish)")
- `impulse_macd` - MACD status (e.g., "bullish", "bearish", "weak")
- `volume` - Volume analysis (e.g., "expanding", "average", "weak")
- `fvg` - Fair Value Gap status (e.g., "bullish", "bearish", "none")

**Optional:**
- `notes` - Additional context or notes

### Signal Processing Pipeline

1. **Parse Signal**: Validates and normalizes incoming signal data
2. **Apply Trading Rules**: 
   - Check stop loss width (max 2% for 50x)
   - Verify 200 EMA alignment
   - Validate risk/reward ratio (1.5-3.0)
   - Check volume quality
   - Verify FVG alignment
3. **LLM Evaluation**: Uses AI to assess setup quality and assign grade (A+, A, B, C, NO TRADE)
4. **Validate LLM Results**: Ensures minimum grade and confidence thresholds
5. **Send Alert**: If approved, sends rich Discord alert with all analysis

## Configuration

### Risk Management Parameters

- `MAX_STOP_LOSS_PCT`: Maximum stop loss percentage (default: 2.0% for 50x leverage)
- `MIN_SETUP_GRADE`: Minimum setup grade (default: B)
- `MIN_CONFIDENCE`: Minimum LLM confidence score (0-100, default: 70)

### Trading Rules

- **Stop Loss**: Must be ≤ 2% from entry (critical for 50x leverage)
- **Risk/Reward**: Must be between 1.5 and 3.0 for 5m timeframe
- **200 EMA**: Longs above, shorts below
- **Volume**: Weak or low volume = no trade

## LLM Evaluation Output

The LLM evaluator provides:

```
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
```

## API Endpoints

### POST /webhook
Main endpoint for receiving SOL/USDT trading signals.

### GET /health
Health check endpoint to verify server status.

## Log Files

- **logs/trades.csv**: Records all processed signals with evaluation results
- **logs/app.log**: Application logs with detailed processing information

## Security Considerations

1. **API Keys**: Never commit `.env` file to version control
2. **Webhook Security**: Implement authentication for production use
3. **Rate Limiting**: Add rate limiting to prevent abuse
4. **50x Leverage**: Extreme caution required - this is high-risk trading

## Important Notes

⚠️ **High Risk Warning**: This system uses 50x leverage. Only use with proper risk management and never risk more than you can afford to lose.

- **Prefer NO TRADE over weak setups**
- **Do not hallucinate** - the LLM is strictly evaluating, not predicting
- **Do not adjust strategy rules** - the rules are fixed for risk management
- **Stop losses must be tight** - 50x leverage requires strict discipline

## Development

### Testing with Sample Signals

Create a test script `test_signal.py`:

```python
import requests

signal = {
    "current_price": 145.50,
    "direction": "LONG",
    "stop_loss": 144.80,
    "take_profit": 146.50,
    "ema_200": "above (bullish)",
    "impulse_macd": "bullish",
    "volume": "expanding",
    "fvg": "bullish",
    "notes": "Test signal"
}

response = requests.post('http://localhost:5000/webhook', json=signal)
print(response.json())
```

## Troubleshooting

### Virtual Environment Issues

If activation fails on Windows PowerShell:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Module Import Errors

Ensure you've activated the virtual environment before running:
```bash
pip install -r requirements.txt
```

### Discord Webhook Not Working

- Verify webhook URL format
- Check Discord channel permissions
- Ensure webhook hasn't been deleted or expired

### LLM Evaluation Fails

- Check OpenAI API key is valid
- Verify API credits are available
- Check model name (default: gpt-4)

## License

This project is provided as-is for educational and development purposes. Trading cryptocurrency with 50x leverage carries extreme risk.

## Disclaimer

This software is for educational purposes only. Cryptocurrency trading involves substantial risk of loss and is not suitable for all investors. Past performance is not indicative of future results. Use at your own risk.
