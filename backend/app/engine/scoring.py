import re
import logging
from typing import Dict, List, Tuple
from ..models.schemas import HarvestResult, ProfileResult, AdversaryResult

logger = logging.getLogger(__name__)

class ExposureScorer:
    def __init__(self):
        # Professional exposure indicators
        self.professional_indicators = {
            'job_titles': {
                'patterns': [r'\b(ceo|cto|vp|director|manager|lead|senior|principal)\b'],
                'weight': 15,
                'max_score': 30
            },
            'company_info': {
                'patterns': [r'\b(company|corporation|inc|ltd|llc)\b', r'@\w+\.(com|org|net)'],
                'weight': 10,
                'max_score': 25
            },
            'internal_terms': {
                'patterns': [r'\b(internal|confidential|team|project|colleague|meeting)\b'],
                'weight': 8,
                'max_score': 20
            },
            'work_details': {
                'patterns': [r'\b(salary|budget|revenue|client|customer|contract)\b'],
                'weight': 12,
                'max_score': 25
            }
        }
        
        # Financial exposure indicators
        self.financial_indicators = {
            'income_signals': {
                'patterns': [r'\b(salary|income|earn|compensation|bonus|raise)\b'],
                'weight': 20,
                'max_score': 35
            },
            'spending_patterns': {
                'patterns': [r'\b(bought|purchased|expensive|luxury|premium|cost)\b'],
                'weight': 10,
                'max_score': 25
            },
            'investment_mentions': {
                'patterns': [r'\b(invest|portfolio|stock|crypto|bitcoin|trading|401k)\b'],
                'weight': 15,
                'max_score': 30
            },
            'financial_stress': {
                'patterns': [r'\b(debt|loan|mortgage|payment|budget|tight|broke)\b'],
                'weight': 8,
                'max_score': 10
            }
        }
        
        # Political exposure indicators
        self.political_indicators = {
            'party_affiliation': {
                'patterns': [r'\b(democrat|republican|liberal|conservative|progressive)\b'],
                'weight': 20,
                'max_score': 40
            },
            'political_activity': {
                'patterns': [r'\b(vote|election|campaign|rally|protest|activist)\b'],
                'weight': 15,
                'max_score': 30
            },
            'cause_language': {
                'patterns': [r'\b(rights|justice|equality|freedom|reform|change)\b'],
                'weight': 10,
                'max_score': 20
            },
            'donation_signals': {
                'patterns': [r'\b(donate|contribution|support|fund|charity)\b'],
                'weight': 8,
                'max_score': 10
            }
        }
        
        # Psychological exposure indicators
        self.psychological_indicators = {
            'emotional_language': {
                'patterns': [r'\b(feel|emotion|stress|anxiety|depression|happy|sad|angry)\b'],
                'weight': 15,
                'max_score': 30
            },
            'vulnerability_signals': {
                'patterns': [r'\b(help|support|struggle|difficult|problem|issue)\b'],
                'weight': 12,
                'max_score': 25
            },
            'routine_patterns': {
                'patterns': [r'\b(every|daily|weekly|always|usually|schedule|routine)\b'],
                'weight': 10,
                'max_score': 20
            },
            'personal_sharing': {
                'patterns': [r'\b(personal|private|family|home|relationship|dating)\b'],
                'weight': 13,
                'max_score': 25
            }
        }
        
        # Risk amplifiers
        self.risk_amplifiers = {
            'high_frequency_posting': {
                'condition': lambda harvest: harvest.post_frequency in ['daily'],
                'multiplier': 1.2
            },
            'technical_influence': {
                'condition': lambda harvest: harvest.vocabulary_density > 0.15,
                'multiplier': 1.15
            },
            'extensive_linking': {
                'condition': lambda harvest: len(harvest.links_found) > 15,
                'multiplier': 1.1
            },
            'platform_risk': {
                'condition': lambda harvest: harvest.platform in ['linkedin', 'twitter'],
                'multiplier': 1.1
            }
        }
    
    def _calculate_dimension_score(self, text: str, indicators: Dict, base_multiplier: float = 1.0) -> Tuple[int, List[str]]:
        """Calculate score for a specific exposure dimension"""
        text_lower = text.lower()
        total_score = 0
        evidence = []
        
        for indicator_name, config in indicators.items():
            patterns = config['patterns']
            weight = config['weight']
            max_score = config['max_score']
            
            pattern_matches = 0
            matched_terms = []
            
            for pattern in patterns:
                matches = re.findall(pattern, text_lower)
                pattern_matches += len(matches)
                matched_terms.extend(matches[:3])  # Limit evidence
            
            if pattern_matches > 0:
                # Calculate score with diminishing returns
                indicator_score = min(pattern_matches * weight, max_score) * base_multiplier
                total_score += indicator_score
                
                if matched_terms:
                    evidence.append(f"{indicator_name}: {', '.join(set(matched_terms))}")
        
        return min(int(total_score), 100), evidence[:5]  # Cap at 100, limit evidence
    
    def _apply_risk_amplifiers(self, base_scores: Dict[str, int], harvest_result: HarvestResult) -> Dict[str, int]:
        """Apply risk amplifiers based on profile characteristics"""
        amplified_scores = base_scores.copy()
        
        total_multiplier = 1.0
        applied_amplifiers = []
        
        for amplifier_name, config in self.risk_amplifiers.items():
            if config['condition'](harvest_result):
                total_multiplier *= config['multiplier']
                applied_amplifiers.append(amplifier_name)
        
        # Apply amplifier to all dimensions
        for dimension in amplified_scores:
            amplified_scores[dimension] = min(int(amplified_scores[dimension] * total_multiplier), 100)
        
        if applied_amplifiers:
            logger.info(f"Applied risk amplifiers: {', '.join(applied_amplifiers)} (multiplier: {total_multiplier:.2f})")
        
        return amplified_scores
    
    def calculate_exposure_scores(self, harvest_result: HarvestResult, profile_result: ProfileResult = None) -> Dict[str, any]:
        """Calculate comprehensive exposure scores"""
        text = harvest_result.raw_text
        
        # Calculate base dimension scores
        prof_score, prof_evidence = self._calculate_dimension_score(text, self.professional_indicators)
        fin_score, fin_evidence = self._calculate_dimension_score(text, self.financial_indicators)
        pol_score, pol_evidence = self._calculate_dimension_score(text, self.political_indicators)
        psych_score, psych_evidence = self._calculate_dimension_score(text, self.psychological_indicators)
        
        base_scores = {
            'professional': prof_score,
            'financial': fin_score,
            'political': pol_score,
            'psychological': psych_score
        }
        
        # Apply risk amplifiers
        final_scores = self._apply_risk_amplifiers(base_scores, harvest_result)
        
        # Calculate overall exposure score
        overall_score = sum(final_scores.values()) / 4
        
        # Add profile-based adjustments if available
        if profile_result:
            # Boost scores based on archetype confidence
            for archetype in profile_result.archetypes:
                confidence_boost = archetype.confidence * 10  # Max 10 point boost
                
                if 'High-Value Target' in archetype.name:
                    final_scores['professional'] = min(final_scores['professional'] + int(confidence_boost), 100)
                    final_scores['financial'] = min(final_scores['financial'] + int(confidence_boost * 0.8), 100)
                
                elif 'Corporate Insider' in archetype.name:
                    final_scores['professional'] = min(final_scores['professional'] + int(confidence_boost * 1.2), 100)
                
                elif 'Political Activist' in archetype.name:
                    final_scores['political'] = min(final_scores['political'] + int(confidence_boost * 1.5), 100)
                
                elif 'Data Oversharer' in archetype.name:
                    final_scores['psychological'] = min(final_scores['psychological'] + int(confidence_boost), 100)
                
                elif 'Crypto/Finance Enthusiast' in archetype.name:
                    final_scores['financial'] = min(final_scores['financial'] + int(confidence_boost * 1.3), 100)
            
            # Recalculate overall score after adjustments
            overall_score = sum(final_scores.values()) / 4
        
        # Generate risk assessment
        risk_level = self._assess_risk_level(overall_score)
        risk_factors = self._identify_risk_factors(harvest_result, final_scores)
        
        return {
            'scores': final_scores,
            'overall_score': round(overall_score, 1),
            'risk_level': risk_level,
            'risk_factors': risk_factors,
            'evidence': {
                'professional': prof_evidence,
                'financial': fin_evidence,
                'political': pol_evidence,
                'psychological': psych_evidence
            },
            'percentile_comparison': self._calculate_percentile(overall_score)
        }
    
    def _assess_risk_level(self, score: float) -> str:
        """Assess overall risk level based on score"""
        if score >= 80:
            return "CRITICAL"
        elif score >= 60:
            return "HIGH"
        elif score >= 40:
            return "MODERATE"
        elif score >= 20:
            return "LOW"
        else:
            return "MINIMAL"
    
    def _identify_risk_factors(self, harvest_result: HarvestResult, scores: Dict[str, int]) -> List[str]:
        """Identify specific risk factors"""
        risk_factors = []
        
        # High dimension scores
        for dimension, score in scores.items():
            if score >= 70:
                risk_factors.append(f"High {dimension} exposure ({score}/100)")
        
        # Platform-specific risks
        if harvest_result.platform == 'linkedin':
            risk_factors.append("LinkedIn profile contains professional information")
        elif harvest_result.platform == 'twitter':
            risk_factors.append("Twitter activity shows personal opinions and habits")
        
        # Technical exposure
        if harvest_result.vocabulary_density > 0.1:
            risk_factors.append(f"High technical vocabulary density ({harvest_result.vocabulary_density:.2f})")
        
        # Software mentions
        if len(harvest_result.software_mentioned) > 5:
            risk_factors.append(f"Multiple software tools mentioned ({len(harvest_result.software_mentioned)})")
        
        # Posting frequency
        if harvest_result.post_frequency == 'daily':
            risk_factors.append("High posting frequency increases visibility")
        
        # Link sharing
        if len(harvest_result.links_found) > 10:
            risk_factors.append(f"Extensive link sharing ({len(harvest_result.links_found)} links)")
        
        return risk_factors[:8]  # Limit to most important factors
    
    def _calculate_percentile(self, score: float) -> str:
        """Calculate percentile comparison (simulated)"""
        # This would typically be based on a dataset of real scores
        # For demo purposes, we'll use a reasonable distribution
        
        if score >= 85:
            return "higher than 95% of professionals"
        elif score >= 75:
            return "higher than 90% of professionals"
        elif score >= 65:
            return "higher than 80% of professionals"
        elif score >= 55:
            return "higher than 70% of professionals"
        elif score >= 45:
            return "higher than 60% of professionals"
        elif score >= 35:
            return "higher than 50% of professionals"
        elif score >= 25:
            return "higher than 40% of professionals"
        elif score >= 15:
            return "higher than 30% of professionals"
        else:
            return "lower than most professionals"
    
    def calculate_improvement_suggestions(self, scores: Dict[str, int], evidence: Dict[str, List[str]]) -> List[str]:
        """Generate suggestions for reducing exposure"""
        suggestions = []
        
        # Professional exposure suggestions
        if scores['professional'] > 60:
            suggestions.append("Limit sharing of specific job titles, company names, and internal project details")
            if any('salary' in ev.lower() for ev in evidence.get('professional', [])):
                suggestions.append("Avoid discussing compensation and financial aspects of work")
        
        # Financial exposure suggestions
        if scores['financial'] > 50:
            suggestions.append("Reduce mentions of investments, purchases, and financial status")
            suggestions.append("Be cautious about sharing spending habits and lifestyle indicators")
        
        # Political exposure suggestions
        if scores['political'] > 40:
            suggestions.append("Consider limiting political opinions and party affiliations in public profiles")
            suggestions.append("Be selective about sharing political activities and causes")
        
        # Psychological exposure suggestions
        if scores['psychological'] > 50:
            suggestions.append("Limit sharing of personal struggles, emotions, and routine patterns")
            suggestions.append("Be cautious about revealing family details and personal relationships")
        
        # General suggestions
        overall_avg = sum(scores.values()) / 4
        if overall_avg > 60:
            suggestions.extend([
                "Use privacy settings to limit public visibility of posts",
                "Consider using the text poisoning tools to obfuscate sensitive information",
                "Regular audit your public profiles and remove overly personal content"
            ])
        
        return suggestions[:6]  # Return most relevant suggestions