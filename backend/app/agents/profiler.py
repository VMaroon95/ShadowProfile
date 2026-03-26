import json
import re
import logging
from typing import List, Dict
import httpx

from ..models.schemas import HarvestResult, ProfileResult, Archetype, ExposureDimensions

logger = logging.getLogger(__name__)

ARCHETYPE_PROMPT = """Based on this public profile data, identify which 3 Commercial Archetypes this person fits:
- High-Value Target (executive, decision-maker, high income signals)
- Low-Loyalty Consumer (frequent brand switching, deal-seeking behavior)
- Technical Influencer (high tech vocabulary, open-source contributor)
- Vulnerable Senior (age signals, limited tech literacy)
- Political Activist (cause-driven language, organization affiliations)
- Data Oversharer (excessive personal detail, location sharing)
- Corporate Insider (mentions internal tools, project names, org structure)
- Crypto/Finance Enthusiast (trading terms, investment signals)

Profile data:
{data}

Respond in JSON: {{"archetypes": [{{"name": "...", "confidence": 0.85, "evidence": ["..."]}}], "exposure": {{"professional": 0-100, "financial": 0-100, "political": 0-100, "psychological": 0-100}}}}"""

class ProfileAnalyzer:
    def __init__(self):
        self.ollama_url = "http://localhost:11434"
        self.model = "llama3.2"
        
        # Heuristic patterns for fallback analysis
        self.archetype_patterns = {
            'High-Value Target': {
                'keywords': ['ceo', 'cto', 'vp', 'director', 'executive', 'founder', 'president', 'senior', 'lead', 'manager'],
                'income_signals': ['luxury', 'investment', 'portfolio', 'equity', 'stock', 'expensive', 'premium']
            },
            'Technical Influencer': {
                'keywords': ['open source', 'github', 'contributor', 'developer', 'engineer', 'programming', 'code'],
                'tech_density_threshold': 0.1
            },
            'Data Oversharer': {
                'keywords': ['location', 'check-in', 'personal', 'family', 'vacation', 'home', 'schedule'],
                'link_threshold': 10
            },
            'Corporate Insider': {
                'keywords': ['internal', 'confidential', 'team', 'project', 'company', 'organization', 'colleague'],
                'org_patterns': [r'\b[A-Z]{2,5}\b', r'@\w+\.com']  # Abbreviations and email domains
            },
            'Political Activist': {
                'keywords': ['activist', 'campaign', 'vote', 'political', 'rally', 'protest', 'cause', 'movement'],
                'political_terms': ['democracy', 'rights', 'justice', 'policy', 'government']
            },
            'Crypto/Finance Enthusiast': {
                'keywords': ['bitcoin', 'crypto', 'blockchain', 'trading', 'investment', 'portfolio', 'finance', 'market'],
                'financial_terms': ['bull', 'bear', 'hodl', 'defi', 'nft', 'yield']
            },
            'Low-Loyalty Consumer': {
                'keywords': ['deal', 'discount', 'coupon', 'sale', 'bargain', 'cheap', 'comparison', 'review'],
                'brand_switching': ['tried', 'switched', 'better than', 'alternative']
            },
            'Vulnerable Senior': {
                'keywords': ['retired', 'senior', 'elderly', 'pension', 'grandchildren', 'medicare'],
                'tech_confusion': ['confused', 'help', 'difficult', 'complicated', 'tech support']
            }
        }
    
    async def _call_ollama(self, prompt: str) -> Dict:
        """Call Ollama API for analysis"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    response_text = result.get('response', '')
                    
                    # Try to extract JSON from response
                    try:
                        # Look for JSON pattern in response
                        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                        if json_match:
                            return json.loads(json_match.group())
                    except json.JSONDecodeError:
                        pass
                    
                    logger.warning("Ollama response was not valid JSON")
                    return None
                else:
                    logger.warning(f"Ollama API returned {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.warning(f"Ollama API call failed: {e}")
            return None
    
    def _heuristic_analysis(self, harvest_result: HarvestResult) -> Dict:
        """Fallback heuristic analysis when Ollama is unavailable"""
        text = harvest_result.raw_text.lower()
        metadata = harvest_result.metadata
        
        archetypes = []
        exposure_scores = {
            'professional': 0,
            'financial': 0,
            'political': 0,
            'psychological': 0
        }
        
        # Analyze each archetype
        for archetype_name, patterns in self.archetype_patterns.items():
            confidence = 0.0
            evidence = []
            
            # Check keywords
            keyword_count = 0
            for keyword in patterns.get('keywords', []):
                if keyword in text:
                    keyword_count += 1
                    evidence.append(f"Mentions '{keyword}'")
            
            if keyword_count > 0:
                confidence += min(keyword_count * 0.2, 0.6)
            
            # Special checks per archetype
            if archetype_name == 'Technical Influencer':
                if harvest_result.vocabulary_density >= patterns.get('tech_density_threshold', 0.1):
                    confidence += 0.3
                    evidence.append(f"High technical vocabulary density: {harvest_result.vocabulary_density:.2f}")
            
            elif archetype_name == 'Data Oversharer':
                if len(harvest_result.links_found) >= patterns.get('link_threshold', 10):
                    confidence += 0.2
                    evidence.append(f"Shares many links: {len(harvest_result.links_found)}")
            
            elif archetype_name == 'Corporate Insider':
                for pattern in patterns.get('org_patterns', []):
                    matches = len(re.findall(pattern, harvest_result.raw_text))
                    if matches > 0:
                        confidence += min(matches * 0.1, 0.3)
                        evidence.append(f"Corporate patterns found: {matches}")
            
            # Only include archetypes with reasonable confidence
            if confidence >= 0.3:
                archetypes.append({
                    'name': archetype_name,
                    'confidence': min(confidence, 1.0),
                    'evidence': evidence[:3]  # Limit evidence
                })
        
        # Sort by confidence and take top 3
        archetypes.sort(key=lambda x: x['confidence'], reverse=True)
        top_archetypes = archetypes[:3]
        
        # Calculate exposure dimensions
        # Professional exposure
        prof_keywords = ['job', 'work', 'company', 'office', 'colleague', 'boss', 'project']
        prof_count = sum(1 for keyword in prof_keywords if keyword in text)
        exposure_scores['professional'] = min(prof_count * 15, 100)
        
        # Financial exposure  
        fin_keywords = ['salary', 'income', 'money', 'investment', 'bank', 'expensive', 'cost']
        fin_count = sum(1 for keyword in fin_keywords if keyword in text)
        exposure_scores['financial'] = min(fin_count * 20, 100)
        
        # Political exposure
        pol_keywords = ['vote', 'political', 'party', 'election', 'government', 'policy']
        pol_count = sum(1 for keyword in pol_keywords if keyword in text)
        exposure_scores['political'] = min(pol_count * 25, 100)
        
        # Psychological exposure
        psych_keywords = ['feel', 'emotion', 'stress', 'anxiety', 'happy', 'sad', 'angry', 'worried']
        psych_count = sum(1 for keyword in psych_keywords if keyword in text)
        exposure_scores['psychological'] = min(psych_count * 20, 100)
        
        return {
            'archetypes': top_archetypes,
            'exposure': exposure_scores
        }
    
    async def analyze_profile(self, harvest_result: HarvestResult) -> ProfileResult:
        """Analyze harvested data to create profile"""
        logger.info(f"Analyzing profile for {harvest_result.url}")
        
        # Prepare data for analysis
        analysis_data = {
            'url': harvest_result.url,
            'platform': harvest_result.platform,
            'text_sample': harvest_result.raw_text[:2000],  # First 2000 chars
            'technical_terms': harvest_result.technical_terms,
            'software_mentioned': harvest_result.software_mentioned,
            'post_frequency': harvest_result.post_frequency,
            'vocabulary_density': harvest_result.vocabulary_density,
            'metadata': harvest_result.metadata
        }
        
        # Try Ollama first
        ollama_result = None
        try:
            prompt = ARCHETYPE_PROMPT.format(data=json.dumps(analysis_data, indent=2))
            ollama_result = await self._call_ollama(prompt)
        except Exception as e:
            logger.warning(f"Ollama analysis failed: {e}")
        
        # Use Ollama result if successful, otherwise fall back to heuristics
        if ollama_result and 'archetypes' in ollama_result and 'exposure' in ollama_result:
            logger.info("Using Ollama analysis results")
            analysis_method = "ollama"
            
            archetypes = [
                Archetype(
                    name=arch.get('name', 'Unknown'),
                    confidence=arch.get('confidence', 0.0),
                    evidence=arch.get('evidence', [])
                )
                for arch in ollama_result['archetypes']
            ]
            
            exposure = ExposureDimensions(
                professional=ollama_result['exposure'].get('professional', 0),
                financial=ollama_result['exposure'].get('financial', 0),
                political=ollama_result['exposure'].get('political', 0),
                psychological=ollama_result['exposure'].get('psychological', 0)
            )
            
        else:
            logger.info("Using heuristic analysis fallback")
            analysis_method = "heuristic"
            heuristic_result = self._heuristic_analysis(harvest_result)
            
            archetypes = [
                Archetype(
                    name=arch['name'],
                    confidence=arch['confidence'],
                    evidence=arch['evidence']
                )
                for arch in heuristic_result['archetypes']
            ]
            
            exposure = ExposureDimensions(
                professional=heuristic_result['exposure']['professional'],
                financial=heuristic_result['exposure']['financial'],
                political=heuristic_result['exposure']['political'],
                psychological=heuristic_result['exposure']['psychological']
            )
        
        # Calculate overall score
        overall_score = (
            exposure.professional + 
            exposure.financial + 
            exposure.political + 
            exposure.psychological
        ) / 4.0
        
        return ProfileResult(
            archetypes=archetypes,
            exposure=exposure,
            overall_score=overall_score,
            analysis_method=analysis_method
        )