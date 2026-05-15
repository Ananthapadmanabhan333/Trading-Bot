"""
AURORA Market Intelligence AI Platform
Main FastAPI Application Entry Point
"""

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from contextlib import asynccontextmanager

from app.config import settings
from app.database import init_db, close_db
from api import market_data, analysis, ai_ml, trading, auth, alerts

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("🚀 Starting AURORA Market Intelligence AI Platform...")
    await init_db()
    logger.info("✅ Database initialized")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down AURORA...")
    await close_db()
    logger.info("✅ Cleanup complete")


# Initialize FastAPI app
app = FastAPI(
    title="AURORA Market Intelligence AI",
    description="Institutional-grade AI-driven stock market analysis & trading platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AURORA Market Intelligence AI",
        "version": "1.0.0",
        "environment": settings.ENV
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Welcome to AURORA Market Intelligence AI Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# Include API routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(market_data.router, prefix="/api/v1/market", tags=["Market Data"])
app.include_router(analysis.router, prefix="/api/v1/analysis", tags=["Analysis"])
app.include_router(ai_ml.router, prefix="/api/v1/ai", tags=["AI/ML"])
app.include_router(trading.router, prefix="/api/v1/trading", tags=["Trading"])
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])


# WebSocket endpoint for real-time data
@app.websocket("/ws/market/live")
async def websocket_market_data(websocket: WebSocket):
    """WebSocket endpoint for real-time market data streaming"""
    await websocket.accept()
    logger.info(f"WebSocket client connected: {websocket.client}")
    
    try:
        while True:
            # Receive subscription requests
            data = await websocket.receive_json()
            
            # Handle subscription logic
            # TODO: Implement real-time data streaming
            
            await websocket.send_json({
                "type": "subscription_confirmed",
                "symbols": data.get("symbols", [])
            })
            
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        logger.info(f"WebSocket client disconnected: {websocket.client}")


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings.ENV == "development" else "An error occurred"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD
    )
