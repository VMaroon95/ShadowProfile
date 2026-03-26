import os
import logging
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import aiosqlite

from .routers import scan, results, poison
from .engine.vector_store import VectorStore

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create data directory
os.makedirs("./backend/data", exist_ok=True)

async def initialize_database():
    """Initialize SQLite database"""
    try:
        async with aiosqlite.connect("./backend/data/scans.db") as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS scans (
                    id TEXT PRIMARY KEY,
                    url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    harvest_data TEXT,
                    profile_data TEXT,
                    adversary_data TEXT,
                    exposure_scores TEXT,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    error TEXT
                )
            """)
            
            # Create index for better performance
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_scans_created_at ON scans(created_at)
            """)
            
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_scans_status ON scans(status)
            """)
            
            await db.commit()
            logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

async def initialize_vector_store():
    """Initialize vector store"""
    try:
        # Initialize VectorStore to create directory structure
        vector_store = VectorStore()
        stats = vector_store.get_stats()
        logger.info(f"Vector store initialized: {stats}")
    except Exception as e:
        logger.warning(f"Vector store initialization warning: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("ShadowProfile Elite API starting up...")
    
    try:
        await initialize_database()
        await initialize_vector_store()
        logger.info("All systems initialized successfully")
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("ShadowProfile Elite API shutting down...")

# Create FastAPI app
app = FastAPI(
    title="ShadowProfile Elite API",
    description="Privacy-First Adversarial Audit Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://*.vercel.app",
        "https://shadowprofile.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Include routers
app.include_router(scan.router)
app.include_router(results.router)
app.include_router(poison.router)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "ShadowProfile Elite API",
        "version": "1.0.0",
        "description": "Privacy-First Adversarial Audit Platform",
        "status": "operational",
        "endpoints": {
            "scan": "/api/scan",
            "results": "/api/results/{scan_id}",
            "poison": "/api/poison",
            "docs": "/docs",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        async with aiosqlite.connect("./backend/data/scans.db") as db:
            await db.execute("SELECT 1")
        
        # Check vector store
        vector_store = VectorStore()
        vector_stats = vector_store.get_stats()
        
        # Check if Playwright is available
        try:
            from playwright.async_api import async_playwright
            playwright_available = True
        except ImportError:
            playwright_available = False
        
        # Check if ChromaDB is available
        try:
            import chromadb
            chromadb_available = True
        except ImportError:
            chromadb_available = False
        
        # Check if Ollama is reachable
        ollama_available = False
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get("http://localhost:11434/api/tags")
                ollama_available = response.status_code == 200
        except Exception:
            pass
        
        return {
            "status": "healthy",
            "timestamp": asyncio.get_event_loop().time(),
            "components": {
                "database": "operational",
                "vector_store": vector_stats['storage_type'],
                "playwright": "available" if playwright_available else "unavailable",
                "chromadb": "available" if chromadb_available else "unavailable (fallback active)",
                "ollama": "available" if ollama_available else "unavailable (heuristic fallback active)"
            },
            "statistics": {
                "total_scans": vector_stats.get('unique_urls', 0),
                "stored_documents": vector_stats.get('total_documents', 0),
                "storage_chunks": vector_stats.get('total_chunks', 0)
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": asyncio.get_event_loop().time()
            }
        )

@app.get("/api/status")
async def api_status():
    """Detailed API status"""
    try:
        # Get database statistics
        async with aiosqlite.connect("./backend/data/scans.db") as db:
            async with db.execute("SELECT COUNT(*) FROM scans") as cursor:
                total_scans = (await cursor.fetchone())[0]
            
            async with db.execute("SELECT COUNT(*) FROM scans WHERE status = 'complete'") as cursor:
                completed_scans = (await cursor.fetchone())[0]
            
            async with db.execute("SELECT COUNT(*) FROM scans WHERE status = 'processing'") as cursor:
                processing_scans = (await cursor.fetchone())[0]
        
        return {
            "api_version": "1.0.0",
            "uptime": "unknown",  # Would need startup timestamp tracking
            "statistics": {
                "total_scans": total_scans,
                "completed_scans": completed_scans,
                "processing_scans": processing_scans,
                "success_rate": (completed_scans / total_scans * 100) if total_scans > 0 else 0
            },
            "features": {
                "data_harvesting": True,
                "profile_analysis": True,
                "adversary_simulation": True,
                "text_poisoning": True,
                "vector_storage": True,
                "exposure_scoring": True
            }
        }
        
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail="Status check failed")

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred",
            "type": type(exc).__name__
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )