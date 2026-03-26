import uuid
import asyncio
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
import aiosqlite

from ..models.schemas import ScanRequest, ScanResponse, ScanStatus, CompleteScanResult
from ..agents.harvester import DataHarvester
from ..agents.profiler import ProfileAnalyzer
from ..agents.adversary import AdversarySimulator
from ..engine.vector_store import VectorStore
from ..engine.scoring import ExposureScorer

router = APIRouter(prefix="/api", tags=["scan"])
logger = logging.getLogger(__name__)

# Global instances
harvester = DataHarvester()
profiler = ProfileAnalyzer()
adversary = AdversarySimulator()
vector_store = VectorStore()
scorer = ExposureScorer()

# In-memory scan status tracking
scan_status = {}

async def get_db():
    """Get database connection"""
    async with aiosqlite.connect("./backend/data/scans.db") as db:
        yield db

async def init_database():
    """Initialize the database tables"""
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
        await db.commit()

async def run_scan_pipeline(scan_id: str, url: str, depth: str):
    """Run the complete scanning pipeline"""
    import json
    
    try:
        # Update status: Starting
        scan_status[scan_id] = {
            'status': 'harvesting',
            'progress': 10,
            'current_step': 'Extracting profile data...'
        }
        
        logger.info(f"Starting scan {scan_id} for {url}")
        
        # Step 1: Harvest data
        harvest_result = await harvester.harvest(url)
        
        # Store in vector store
        vector_store.store_harvest_data(harvest_result)
        
        # Update status: Harvesting complete
        scan_status[scan_id] = {
            'status': 'profiling',
            'progress': 40,
            'current_step': 'Analyzing digital profile...'
        }
        
        # Step 2: Profile analysis
        profile_result = await profiler.analyze_profile(harvest_result)
        
        # Update status: Profiling complete
        scan_status[scan_id] = {
            'status': 'simulating',
            'progress': 70,
            'current_step': 'Simulating adversarial attacks...'
        }
        
        # Step 3: Adversary simulation
        adversary_result = await adversary.simulate_attack(harvest_result, profile_result)
        
        # Update status: Almost complete
        scan_status[scan_id] = {
            'status': 'scoring',
            'progress': 90,
            'current_step': 'Calculating exposure scores...'
        }
        
        # Step 4: Calculate exposure scores
        exposure_analysis = scorer.calculate_exposure_scores(harvest_result, profile_result)
        
        # Store results in database
        async with aiosqlite.connect("./backend/data/scans.db") as db:
            await db.execute("""
                UPDATE scans SET 
                    status = ?,
                    harvest_data = ?,
                    profile_data = ?,
                    adversary_data = ?,
                    exposure_scores = ?,
                    completed_at = ?
                WHERE id = ?
            """, (
                'complete',
                json.dumps(harvest_result.dict()),
                json.dumps(profile_result.dict()),
                json.dumps(adversary_result.dict()),
                json.dumps(exposure_analysis),
                datetime.now().isoformat(),
                scan_id
            ))
            await db.commit()
        
        # Update final status
        scan_status[scan_id] = {
            'status': 'complete',
            'progress': 100,
            'current_step': 'Analysis complete'
        }
        
        logger.info(f"Scan {scan_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Scan {scan_id} failed: {str(e)}")
        
        # Update error status
        scan_status[scan_id] = {
            'status': 'error',
            'progress': 0,
            'current_step': f'Error: {str(e)[:100]}'
        }
        
        # Store error in database
        async with aiosqlite.connect("./backend/data/scans.db") as db:
            await db.execute("""
                UPDATE scans SET 
                    status = ?,
                    error = ?
                WHERE id = ?
            """, ('error', str(e), scan_id))
            await db.commit()

@router.post("/scan", response_model=ScanResponse)
async def start_scan(
    request: ScanRequest, 
    background_tasks: BackgroundTasks,
    db = Depends(get_db)
):
    """Start a new privacy audit scan"""
    scan_id = str(uuid.uuid4())
    url = str(request.url)
    
    try:
        # Store initial scan record
        await db.execute("""
            INSERT INTO scans (id, url, status, created_at)
            VALUES (?, ?, ?, ?)
        """, (scan_id, url, 'processing', datetime.now().isoformat()))
        await db.commit()
        
        # Initialize status tracking
        scan_status[scan_id] = {
            'status': 'processing',
            'progress': 0,
            'current_step': 'Initializing scan...'
        }
        
        # Start background processing
        background_tasks.add_task(run_scan_pipeline, scan_id, url, request.depth)
        
        logger.info(f"Started scan {scan_id} for {url}")
        
        return ScanResponse(
            scan_id=scan_id,
            status="processing",
            message=f"Scan initiated for {url}"
        )
        
    except Exception as e:
        logger.error(f"Failed to start scan: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start scan: {str(e)}")

@router.get("/scan/{scan_id}/status", response_model=ScanStatus)
async def get_scan_status(scan_id: str):
    """Get the current status of a scan"""
    if scan_id not in scan_status:
        # Check database for scan
        async with aiosqlite.connect("./backend/data/scans.db") as db:
            async with db.execute("SELECT status FROM scans WHERE id = ?", (scan_id,)) as cursor:
                row = await cursor.fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail="Scan not found")
                
                db_status = row[0]
                if db_status == 'complete':
                    return ScanStatus(
                        scan_id=scan_id,
                        status='complete',
                        progress=100,
                        current_step='Analysis complete'
                    )
                elif db_status == 'error':
                    return ScanStatus(
                        scan_id=scan_id,
                        status='error',
                        progress=0,
                        current_step='Scan failed',
                        error="An error occurred during scanning"
                    )
    
    status_info = scan_status.get(scan_id, {
        'status': 'unknown',
        'progress': 0,
        'current_step': 'Status unknown'
    })
    
    return ScanStatus(
        scan_id=scan_id,
        status=status_info['status'],
        progress=status_info['progress'],
        current_step=status_info.get('current_step'),
        error=status_info.get('error')
    )

@router.get("/scan/{scan_id}/cancel")
async def cancel_scan(scan_id: str, db = Depends(get_db)):
    """Cancel a running scan"""
    if scan_id in scan_status:
        if scan_status[scan_id]['status'] in ['harvesting', 'profiling', 'simulating', 'processing']:
            scan_status[scan_id] = {
                'status': 'cancelled',
                'progress': 0,
                'current_step': 'Scan cancelled by user'
            }
            
            # Update database
            await db.execute("""
                UPDATE scans SET status = ? WHERE id = ?
            """, ('cancelled', scan_id))
            await db.commit()
            
            return {"message": "Scan cancelled"}
        else:
            raise HTTPException(status_code=400, detail="Cannot cancel completed or failed scan")
    else:
        raise HTTPException(status_code=404, detail="Scan not found")

@router.get("/scans")
async def list_scans(limit: int = 20, offset: int = 0):
    """List recent scans"""
    async with aiosqlite.connect("./backend/data/scans.db") as db:
        async with db.execute("""
            SELECT id, url, status, created_at, completed_at 
            FROM scans 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """, (limit, offset)) as cursor:
            rows = await cursor.fetchall()
            
            scans = []
            for row in rows:
                scans.append({
                    'scan_id': row[0],
                    'url': row[1],
                    'status': row[2],
                    'created_at': row[3],
                    'completed_at': row[4]
                })
            
            return {'scans': scans}

# Initialize database on startup
import asyncio
try:
    asyncio.create_task(init_database())
except RuntimeError:
    # If no event loop is running, create one temporarily
    asyncio.run(init_database())