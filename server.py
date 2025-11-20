import os
from dotenv import load_dotenv
from fastapi import FastAPI, BackgroundTasks
from google.adk.cli.fast_api import get_fast_api_app
from apscheduler.schedulers.background import BackgroundScheduler
import logging

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
app_args = {"agents_dir": AGENT_DIR, "web": True}

# Create FastAPI app with ADK integration
app: FastAPI = get_fast_api_app(**app_args)

# Update app metadata
app.title = "Autonomous Pricing Agent System"
app.description = "Multi-agent system for competitive pricing decisions using Google ADK"
app.version = "1.0.0"

# Scheduler for autonomous operation
scheduler = BackgroundScheduler()


@app.on_event("startup")
async def startup_event():
    """Start the scheduler when the app starts"""
    from pricing_orchestrator import run_pricing_analysis
    
    logger.info("🚀 Starting Autonomous Pricing System")
    logger.info(f"📊 GCP Project: {os.getenv('GCP_PROJECT_ID')}")
    logger.info(f"📊 BigQuery Dataset: {os.getenv('BQ_DATASET')}")
    
    # Run every 15 minutes
    scheduler.add_job(
        run_pricing_analysis, 
        'interval', 
        minutes=15,
        id='pricing_analysis',
        name='Autonomous Pricing Analysis'
    )
    scheduler.start()
    logger.info("⏰ Scheduler started - running every 15 minutes")
    
    # Run once immediately on startup
    logger.info("🔄 Running initial pricing analysis...")
    try:
        run_pricing_analysis()
    except Exception as e:
        logger.error(f"Error in initial run: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    scheduler.shutdown()
    logger.info("👋 Scheduler stopped")


@app.get("/health")
def health_check():
    """Health check endpoint"""
    jobs = scheduler.get_jobs()
    return {
        "status": "healthy",
        "service": "autonomous-pricing-system",
        "scheduler_running": scheduler.running,
        "scheduled_jobs": len(jobs),
        "next_run": str(jobs[0].next_run_time) if jobs else None
    }


@app.post("/trigger-analysis")
async def manual_trigger(background_tasks: BackgroundTasks):
    """Manually trigger pricing analysis"""
    from pricing_orchestrator import run_pricing_analysis
    
    logger.info("🔧 Manual trigger requested")
    background_tasks.add_task(run_pricing_analysis)
    
    return {
        "status": "triggered",
        "message": "Pricing analysis started in background"
    }


@app.get("/recent-decisions")
async def get_recent_decisions(limit: int = 10):
    """Get recent council decisions"""
    from tools.bigquery_tools import get_recent_debates
    import json
    
    result = get_recent_debates(limit)
    return json.loads(result)


@app.get("/market-signals")
async def get_market_signals(status: str = "detected"):
    """Get current market signals"""
    from tools.bigquery_tools import fetch_market_signals
    import json
    
    result = fetch_market_signals(status=status)
    return json.loads(result)


@app.get("/")
def root():
    """Root endpoint with system info"""
    return {
        "service": "Autonomous Pricing Agent System",
        "description": "Multi-agent competitive pricing with CMO, CFO, and CEO agents",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "chat_ui": "/web (ADK built-in interface)",
            "api_docs": "/docs",
            "manual_trigger": "/trigger-analysis",
            "recent_decisions": "/recent-decisions",
            "market_signals": "/market-signals"
        },
        "architecture": {
            "agents": ["CMO (Marketing)", "CFO (Finance)", "CEO (Decision Maker)"],
            "scheduler": "Every 15 minutes",
            "storage": "BigQuery (products, market_signals, council_debates)"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")