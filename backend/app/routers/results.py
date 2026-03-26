import json
import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
import aiosqlite

from ..models.schemas import CompleteScanResult, HarvestResult, ProfileResult, AdversaryResult

router = APIRouter(prefix="/api", tags=["results"])
logger = logging.getLogger(__name__)

async def get_db():
    """Get database connection"""
    async with aiosqlite.connect("./backend/data/scans.db") as db:
        yield db

@router.get("/results/{scan_id}")
async def get_scan_results(scan_id: str, db = Depends(get_db)):
    """Get complete results for a scan"""
    try:
        async with db.execute("""
            SELECT id, url, status, harvest_data, profile_data, 
                   adversary_data, exposure_scores, created_at, completed_at, error
            FROM scans 
            WHERE id = ?
        """, (scan_id,)) as cursor:
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Scan not found")
            
            scan_data = {
                'scan_id': row[0],
                'url': row[1],
                'status': row[2],
                'harvest_data': row[3],
                'profile_data': row[4],
                'adversary_data': row[5],
                'exposure_scores': row[6],
                'created_at': row[7],
                'completed_at': row[8],
                'error': row[9]
            }
            
            if scan_data['status'] == 'error':
                return {
                    'scan_id': scan_data['scan_id'],
                    'url': scan_data['url'],
                    'status': 'error',
                    'error': scan_data['error'],
                    'created_at': scan_data['created_at']
                }
            
            if scan_data['status'] != 'complete':
                return {
                    'scan_id': scan_data['scan_id'],
                    'url': scan_data['url'],
                    'status': scan_data['status'],
                    'created_at': scan_data['created_at'],
                    'message': 'Scan is still in progress'
                }
            
            # Parse JSON data
            try:
                harvest_result = None
                profile_result = None
                adversary_result = None
                exposure_scores = None
                
                if scan_data['harvest_data']:
                    harvest_dict = json.loads(scan_data['harvest_data'])
                    harvest_result = HarvestResult(**harvest_dict)
                
                if scan_data['profile_data']:
                    profile_dict = json.loads(scan_data['profile_data'])
                    profile_result = ProfileResult(**profile_dict)
                
                if scan_data['adversary_data']:
                    adversary_dict = json.loads(scan_data['adversary_data'])
                    adversary_result = AdversaryResult(**adversary_dict)
                
                if scan_data['exposure_scores']:
                    exposure_scores = json.loads(scan_data['exposure_scores'])
                
                return {
                    'scan_id': scan_data['scan_id'],
                    'url': scan_data['url'],
                    'status': scan_data['status'],
                    'created_at': scan_data['created_at'],
                    'completed_at': scan_data['completed_at'],
                    'harvest_result': harvest_result.dict() if harvest_result else None,
                    'profile_result': profile_result.dict() if profile_result else None,
                    'adversary_result': adversary_result.dict() if adversary_result else None,
                    'exposure_analysis': exposure_scores
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse scan data for {scan_id}: {e}")
                raise HTTPException(status_code=500, detail="Corrupted scan data")
            
    except Exception as e:
        logger.error(f"Failed to retrieve results for {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve results: {str(e)}")

@router.get("/results/{scan_id}/summary")
async def get_scan_summary(scan_id: str, db = Depends(get_db)):
    """Get a summary of scan results"""
    try:
        async with db.execute("""
            SELECT url, status, profile_data, exposure_scores, completed_at
            FROM scans 
            WHERE id = ?
        """, (scan_id,)) as cursor:
            row = await cursor.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="Scan not found")
            
            if row[1] != 'complete':
                return {
                    'scan_id': scan_id,
                    'status': row[1],
                    'message': 'Scan not completed'
                }
            
            # Parse key data
            profile_data = json.loads(row[2]) if row[2] else {}
            exposure_scores = json.loads(row[3]) if row[3] else {}
            
            # Extract summary information
            summary = {
                'scan_id': scan_id,
                'url': row[0],
                'status': row[1],
                'completed_at': row[4],
                'overall_score': exposure_scores.get('overall_score', 0),
                'risk_level': exposure_scores.get('risk_level', 'UNKNOWN'),
                'top_archetypes': [],
                'exposure_breakdown': exposure_scores.get('scores', {}),
                'risk_factors_count': len(exposure_scores.get('risk_factors', []))
            }
            
            # Extract top archetypes
            if profile_data and 'archetypes' in profile_data:
                for arch in profile_data['archetypes'][:3]:
                    summary['top_archetypes'].append({
                        'name': arch.get('name', 'Unknown'),
                        'confidence': arch.get('confidence', 0)
                    })
            
            return summary
            
    except Exception as e:
        logger.error(f"Failed to get summary for {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")

@router.get("/results/{scan_id}/export")
async def export_scan_results(scan_id: str, format: str = "json", db = Depends(get_db)):
    """Export scan results in different formats"""
    if format not in ["json", "csv", "txt"]:
        raise HTTPException(status_code=400, detail="Supported formats: json, csv, txt")
    
    try:
        # Get complete results
        results = await get_scan_results(scan_id, db)
        
        if format == "json":
            return results
        
        elif format == "csv":
            # Convert to CSV format
            import io
            import csv
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write headers
            writer.writerow(['Metric', 'Value', 'Details'])
            
            # Write basic info
            writer.writerow(['Scan ID', results['scan_id'], ''])
            writer.writerow(['URL', results['url'], ''])
            writer.writerow(['Status', results['status'], ''])
            writer.writerow(['Completed At', results.get('completed_at', ''), ''])
            
            # Write exposure scores
            if results.get('exposure_analysis'):
                exposure = results['exposure_analysis']
                writer.writerow(['Overall Score', exposure.get('overall_score', 0), ''])
                writer.writerow(['Risk Level', exposure.get('risk_level', ''), ''])
                
                scores = exposure.get('scores', {})
                for dimension, score in scores.items():
                    writer.writerow([f'{dimension.title()} Exposure', score, ''])
            
            # Write archetypes
            if results.get('profile_result'):
                profile = results['profile_result']
                for i, arch in enumerate(profile.get('archetypes', [])[:3]):
                    writer.writerow([
                        f'Archetype {i+1}', 
                        arch.get('name', ''),
                        f"Confidence: {arch.get('confidence', 0):.2f}"
                    ])
            
            return {"content": output.getvalue(), "filename": f"shadowprofile_{scan_id}.csv"}
        
        elif format == "txt":
            # Convert to readable text report
            report_lines = []
            report_lines.append("ShadowProfile Elite - Privacy Audit Report")
            report_lines.append("=" * 50)
            report_lines.append("")
            
            report_lines.append(f"Scan ID: {results['scan_id']}")
            report_lines.append(f"URL: {results['url']}")
            report_lines.append(f"Completed: {results.get('completed_at', 'N/A')}")
            report_lines.append("")
            
            if results.get('exposure_analysis'):
                exposure = results['exposure_analysis']
                report_lines.append("EXPOSURE ANALYSIS")
                report_lines.append("-" * 20)
                report_lines.append(f"Overall Score: {exposure.get('overall_score', 0)}/100")
                report_lines.append(f"Risk Level: {exposure.get('risk_level', 'UNKNOWN')}")
                report_lines.append("")
                
                scores = exposure.get('scores', {})
                for dimension, score in scores.items():
                    report_lines.append(f"{dimension.title()}: {score}/100")
                
                report_lines.append("")
            
            if results.get('profile_result'):
                profile = results['profile_result']
                report_lines.append("COMMERCIAL ARCHETYPES")
                report_lines.append("-" * 20)
                
                for arch in profile.get('archetypes', [])[:3]:
                    report_lines.append(f"• {arch.get('name', 'Unknown')} ({arch.get('confidence', 0):.2f} confidence)")
                
                report_lines.append("")
            
            if results.get('adversary_result'):
                adversary = results['adversary_result']
                report_lines.append("ATTACK SIMULATION")
                report_lines.append("-" * 20)
                report_lines.append(f"Overall Risk: {adversary.get('overall_risk', 0)}/100")
                
                for i, vector in enumerate(adversary.get('attack_vectors', [])[:3]):
                    report_lines.append(f"{i+1}. {vector.get('name', 'Unknown')} (Severity: {vector.get('severity', 0)}/10)")
                
                report_lines.append("")
            
            return {"content": "\n".join(report_lines), "filename": f"shadowprofile_{scan_id}.txt"}
            
    except Exception as e:
        logger.error(f"Failed to export results for {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export results: {str(e)}")

@router.delete("/results/{scan_id}")
async def delete_scan_results(scan_id: str, db = Depends(get_db)):
    """Delete scan results and associated data"""
    try:
        # Check if scan exists
        async with db.execute("SELECT url FROM scans WHERE id = ?", (scan_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Scan not found")
        
        # Delete from database
        await db.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
        await db.commit()
        
        # TODO: Clean up vector store data if needed
        
        logger.info(f"Deleted scan results for {scan_id}")
        return {"message": f"Scan {scan_id} deleted successfully"}
        
    except Exception as e:
        logger.error(f"Failed to delete scan {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete scan: {str(e)}")