import logging
from fastapi import APIRouter, HTTPException
from ..models.schemas import PoisonRequest, PoisonResponse
from ..engine.poisoning import TextPoisoner

router = APIRouter(prefix="/api", tags=["poison"])
logger = logging.getLogger(__name__)

# Initialize text poisoner
poisoner = TextPoisoner()

@router.post("/poison", response_model=PoisonResponse)
async def poison_text(request: PoisonRequest):
    """Generate privacy-protecting text countermeasures"""
    try:
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(request.text) > 10000:
            raise HTTPException(status_code=400, detail="Text too long (max 10,000 characters)")
        
        if request.mode not in ["synonym", "stealth", "sentiment", "full"]:
            raise HTTPException(status_code=400, detail="Invalid mode. Use: synonym, stealth, sentiment, or full")
        
        logger.info(f"Processing text poisoning request: mode={request.mode}, length={len(request.text)}")
        
        # Apply poisoning
        poisoned_text, changes, effectiveness = poisoner.poison_text(request.text, request.mode)
        
        return PoisonResponse(
            original=request.text,
            poisoned=poisoned_text,
            changes=changes,
            effectiveness_score=effectiveness
        )
        
    except Exception as e:
        logger.error(f"Text poisoning failed: {e}")
        raise HTTPException(status_code=500, detail=f"Poisoning failed: {str(e)}")

@router.post("/poison/preview")
async def preview_poison_effects(request: PoisonRequest):
    """Preview the effects of different poisoning modes without applying them"""
    try:
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(request.text) > 5000:
            raise HTTPException(status_code=400, detail="Preview text too long (max 5,000 characters)")
        
        # Generate previews for all modes
        previews = {}
        
        for mode in ["synonym", "stealth", "sentiment", "full"]:
            try:
                poisoned, changes, effectiveness = poisoner.poison_text(request.text, mode)
                previews[mode] = {
                    "changes_count": len(changes),
                    "effectiveness": effectiveness,
                    "sample_changes": [
                        {
                            "original": change.original,
                            "poisoned": change.poisoned,
                            "method": change.method
                        }
                        for change in changes[:3]  # Show first 3 changes
                    ]
                }
            except Exception as e:
                logger.warning(f"Preview failed for mode {mode}: {e}")
                previews[mode] = {
                    "error": str(e)
                }
        
        return {
            "original_length": len(request.text),
            "original_words": len(request.text.split()),
            "previews": previews
        }
        
    except Exception as e:
        logger.error(f"Preview generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")

@router.get("/poison/methods")
async def get_poison_methods():
    """Get information about available poisoning methods"""
    return {
        "methods": {
            "synonym": {
                "name": "Synonym Swap",
                "description": "Replace key terms with semantically similar but ML-confusing alternatives",
                "effectiveness": "Medium",
                "readability": "High",
                "examples": [
                    "CEO → chief executive",
                    "python → programming language",
                    "salary → compensation"
                ]
            },
            "stealth": {
                "name": "Stealth Characters",
                "description": "Inject invisible zero-width characters to confuse parsing",
                "effectiveness": "High",
                "readability": "High (invisible to humans)",
                "examples": [
                    "Invisible characters between words",
                    "Zero-width spaces in text",
                    "Unicode joiners and separators"
                ]
            },
            "sentiment": {
                "name": "Sentiment Neutralization",
                "description": "Remove emotional language and sentiment indicators",
                "effectiveness": "Medium",
                "readability": "Medium",
                "examples": [
                    "excited → interested",
                    "amazing → good",
                    "Remove !!! → ."
                ]
            },
            "full": {
                "name": "Full Protection",
                "description": "Combine all methods plus personal data obfuscation",
                "effectiveness": "Very High",
                "readability": "Medium",
                "examples": [
                    "All above methods",
                    "Location obfuscation",
                    "Personal info replacement"
                ]
            }
        },
        "recommendations": {
            "social_media": "Use 'sentiment' mode to maintain engagement while reducing emotional profiling",
            "professional": "Use 'synonym' mode to protect industry-specific information",
            "personal_sharing": "Use 'full' mode for maximum privacy protection",
            "public_bio": "Use 'stealth' + 'synonym' modes for invisible protection"
        }
    }

@router.post("/poison/analyze")
async def analyze_text_privacy(request: dict):
    """Analyze text for privacy risks without applying countermeasures"""
    try:
        text = request.get('text', '')
        if not text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(text) > 5000:
            raise HTTPException(status_code=400, detail="Analysis text too long (max 5,000 characters)")
        
        # Analyze privacy risks
        risks = {
            "personal_info": [],
            "professional_info": [],
            "emotional_language": [],
            "technical_terms": [],
            "financial_indicators": []
        }
        
        text_lower = text.lower()
        
        # Check for personal information patterns
        import re
        
        personal_patterns = {
            "location": r'\b(live|living|located|based)\s+in\s+(\w+)',
            "age": r'\b(\d{2})\s+(years?\s+old|year-old)\b',
            "family": r'\b(my\s+(?:wife|husband|daughter|son|kids|children))\b',
            "contact": r'\b(\d{3}[-.]?\d{3}[-.]?\d{4})\b'
        }
        
        for pattern_name, pattern in personal_patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                risks["personal_info"].extend([match if isinstance(match, str) else " ".join(match) for match in matches])
        
        # Professional information
        professional_terms = ['ceo', 'cto', 'manager', 'director', 'company', 'salary', 'project']
        for term in professional_terms:
            if term in text_lower:
                risks["professional_info"].append(term)
        
        # Emotional language
        emotional_terms = ['excited', 'love', 'hate', 'amazing', 'terrible', 'stressed', 'worried']
        for term in emotional_terms:
            if term in text_lower:
                risks["emotional_language"].append(term)
        
        # Technical terms
        tech_terms = ['python', 'javascript', 'aws', 'docker', 'kubernetes', 'github']
        for term in tech_terms:
            if term in text_lower:
                risks["technical_terms"].append(term)
        
        # Financial indicators
        financial_terms = ['investment', 'salary', 'income', 'expensive', 'crypto', 'trading']
        for term in financial_terms:
            if term in text_lower:
                risks["financial_indicators"].append(term)
        
        # Calculate overall risk score
        total_risks = sum(len(category) for category in risks.values())
        risk_score = min(total_risks * 10, 100)  # Scale to 0-100
        
        risk_level = "LOW"
        if risk_score >= 70:
            risk_level = "HIGH"
        elif risk_score >= 40:
            risk_level = "MEDIUM"
        
        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "risks_found": risks,
            "total_risk_count": total_risks,
            "recommendations": [
                "Consider using text poisoning to reduce privacy exposure",
                f"Found {total_risks} privacy risk indicators",
                f"Risk level: {risk_level}"
            ]
        }
        
    except Exception as e:
        logger.error(f"Text analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.post("/poison/batch")
async def batch_poison_text(request: dict):
    """Process multiple text samples in batch"""
    try:
        texts = request.get('texts', [])
        mode = request.get('mode', 'full')
        
        if not texts:
            raise HTTPException(status_code=400, detail="No texts provided")
        
        if len(texts) > 10:
            raise HTTPException(status_code=400, detail="Too many texts (max 10 per batch)")
        
        results = []
        
        for i, text in enumerate(texts):
            try:
                if len(text) > 2000:
                    results.append({
                        "index": i,
                        "error": "Text too long (max 2,000 chars for batch)"
                    })
                    continue
                
                poisoned, changes, effectiveness = poisoner.poison_text(text, mode)
                
                results.append({
                    "index": i,
                    "original": text,
                    "poisoned": poisoned,
                    "changes_count": len(changes),
                    "effectiveness": effectiveness
                })
                
            except Exception as e:
                results.append({
                    "index": i,
                    "error": str(e)
                })
        
        return {
            "batch_size": len(texts),
            "processed": len([r for r in results if "error" not in r]),
            "errors": len([r for r in results if "error" in r]),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Batch processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Batch processing failed: {str(e)}")