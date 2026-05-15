# AURORA – Market Intelligence AI Platform

> **Institutional-grade AI-driven stock market analysis & trading intelligence platform**

## 🚀 Overview

AURORA is a comprehensive trading platform that combines real-time market data ingestion, advanced pattern recognition, AI-powered forecasting, and professional-grade UI/UX to deliver institutional-level market intelligence.

## ✨ Key Features

### 📊 Data Ingestion
- Multi-source market data (NSE, BSE, Yahoo Finance, Alpha Vantage)
- Real-time WebSocket feeds
- Historical data storage (TimescaleDB)
- FII/DII flow tracking
- Economic calendar integration

### 🔍 Pattern Recognition
- 15+ chart patterns (Head & Shoulders, Triangles, Flags, etc.)
- 12+ technical indicators (RSI, MACD, Bollinger Bands, etc.)
- Smart Money Concepts (Order Blocks, FVG, BOS/CHoCH)
- Divergence detection

### 🧠 AI/ML Engine
- LSTM & Transformer-based forecasting
- Sentiment analysis (news & social media)
- Pattern probability scoring
- Multi-factor signal generation
- Confidence-based predictions

### 📈 Market Intelligence
- Market regime classification (Bull/Bear/Sideways)
- Sector rotation tracking
- Correlation heatmaps
- Capital flow analysis
- Market breadth indicators

### 💼 Trading Engine
- Strategy builder (rule-based + AI-assisted)
- Paper trading (default mode)
- Risk management (position sizing, drawdown limits)
- Broker integration (Zerodha, Upstox, etc.)
- Fail-safe execution

### 🎨 Professional Dashboard
- Bloomberg-style dark theme
- Interactive TradingView charts
- Customizable widget system
- Multi-chart layouts
- F&O dashboard (OI, PCR, Greeks)
- Real-time AI signals panel

### 🤖 AI Commentator
- ChatGPT-style market assistant
- Natural language explanations
- Real-time market Q&A
- Chart-embedded responses

### 🔔 Alerts & Automation
- Price, pattern, indicator alerts
- News impact notifications
- Risk threshold monitoring
- Multi-channel delivery (Telegram, Email, App)

## 🏗️ Architecture

```
AURORA/
├── backend/                 # FastAPI backend services
│   ├── services/           # Data collection, normalization, alerts
│   ├── analysis/           # Pattern detection, indicators, SMC
│   ├── ai/                 # ML models, forecasting, sentiment
│   ├── trading/            # Strategy, risk, execution
│   ├── auth/               # Authentication & authorization
│   ├── security/           # Secrets, audit, fail-safe
│   ├── models/             # Database models
│   └── api/                # REST & WebSocket endpoints
├── frontend/               # React + TypeScript UI
│   ├── src/
│   │   ├── pages/         # Dashboard, StockDeepDive, etc.
│   │   ├── components/    # Reusable UI components
│   │   ├── hooks/         # Custom React hooks
│   │   ├── services/      # API clients
│   │   └── styles/        # Tailwind config, themes
├── database/              # Database schemas & migrations
├── docker/                # Docker configurations
└── tests/                 # Unit, integration, E2E tests
```

## 🛠️ Technology Stack

**Backend**: FastAPI, Python 3.11+, PyTorch, TensorFlow, TA-Lib  
**Frontend**: React 18, TypeScript, TradingView Charts, Tailwind CSS  
**Database**: TimescaleDB, Redis, MongoDB  
**Infrastructure**: Docker, Kubernetes, AWS/GCP  
**AI/ML**: LSTM, Transformers, FinBERT, scikit-learn  

## 🚦 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- PostgreSQL 14+ (with TimescaleDB extension)
- Redis 7+
- MongoDB 6+

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd trading_bot
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **Frontend Setup**
```bash
cd frontend
npm install
```

4. **Database Setup**
```bash
docker-compose up -d postgres redis mongodb
python backend/scripts/init_db.py
```

5. **Environment Configuration**
```bash
cp .env.example .env
# Edit .env with your API keys and configurations
```

### Running the Application

**Development Mode:**
```bash
# Terminal 1 - Backend
cd backend
uvicorn app.main:app --reload --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev

# Terminal 3 - Data Collector (optional)
cd backend
python -m services.data_collector
```

**Docker Compose (Recommended):**
```bash
docker-compose up
```

Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 📚 Documentation

- [Architecture Overview](docs/architecture.md)
- [API Reference](docs/api.md)
- [Pattern Detection Guide](docs/patterns.md)
- [AI Models](docs/ai_models.md)
- [Trading Strategies](docs/strategies.md)
- [Deployment Guide](docs/deployment.md)

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# E2E tests
npm run test:e2e
```

## 🔒 Security

- JWT-based authentication
- Role-based access control
- Secure API key vault
- Encrypted sensitive data
- Comprehensive audit logging
- Fail-safe trading execution

## ⚠️ Disclaimer

**IMPORTANT**: This platform is for educational and informational purposes only. 

- All AI predictions are probabilistic and include confidence scores
- Past performance does not guarantee future results
- Trading involves substantial risk of loss
- Paper trading is enabled by default
- Live trading requires explicit user activation and manual approval
- Always consult with a licensed financial advisor before making investment decisions

## 📄 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions are welcome! Please read CONTRIBUTING.md for guidelines.

## 📧 Support

For issues and questions, please open a GitHub issue or contact support@aurora-trading.ai

---

**Built with ❤️ by the AURORA Team**
