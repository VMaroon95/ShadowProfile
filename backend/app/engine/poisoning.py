import re
import random
import logging
from typing import List, Dict, Tuple
import unicodedata

from ..models.schemas import PoisonChange

logger = logging.getLogger(__name__)

class TextPoisoner:
    def __init__(self):
        # Synonym mappings for ML confusion
        self.synonyms = {
            # Job titles
            'ceo': ['chief executive', 'executive leader', 'company head', 'top executive'],
            'cto': ['tech chief', 'technology lead', 'tech director', 'engineering head'],
            'manager': ['supervisor', 'team lead', 'coordinator', 'director'],
            'developer': ['programmer', 'coder', 'software engineer', 'dev'],
            'engineer': ['technician', 'specialist', 'expert', 'professional'],
            
            # Technical terms
            'python': ['programming language', 'coding tool', 'development platform'],
            'javascript': ['web language', 'browser scripting', 'frontend tech'],
            'aws': ['cloud platform', 'web services', 'hosting provider'],
            'kubernetes': ['container orchestration', 'deployment platform', 'cloud management'],
            'docker': ['containerization', 'virtualization tool', 'deployment tech'],
            
            # Personal terms
            'salary': ['compensation', 'remuneration', 'income', 'earnings'],
            'investment': ['asset allocation', 'portfolio', 'financial planning'],
            'company': ['organization', 'firm', 'enterprise', 'corporation'],
            'project': ['initiative', 'undertaking', 'work', 'assignment'],
            'team': ['group', 'collective', 'unit', 'squad'],
            
            # Emotional terms
            'excited': ['enthusiastic', 'thrilled', 'eager', 'motivated'],
            'worried': ['concerned', 'anxious', 'apprehensive', 'uneasy'],
            'happy': ['pleased', 'content', 'satisfied', 'delighted'],
            'stressed': ['overwhelmed', 'pressured', 'burdened', 'strained']
        }
        
        # Zero-width characters for stealth injection
        self.stealth_chars = [
            '\u200B',  # Zero Width Space
            '\u200C',  # Zero Width Non-Joiner
            '\u200D',  # Zero Width Joiner
            '\u2060',  # Word Joiner
            '\uFEFF',  # Zero Width No-Break Space
        ]
        
        # Emotional indicators for sentiment neutralization
        self.emotional_patterns = [
            r'\b(very|really|extremely|incredibly|absolutely)\s+(\w+)',
            r'\b(love|hate|adore|despise|amazing|terrible|awesome|awful)\b',
            r'\b(excited|thrilled|devastated|heartbroken|furious|ecstatic)\b',
            r'\!+',  # Multiple exclamation marks
            r'\b[A-Z]{2,}\b'  # ALL CAPS words
        ]
        
        # Common personal information patterns
        self.personal_patterns = {
            'location': r'\b(live|living|located|based)\s+in\s+(\w+)',
            'age': r'\b(\d{2})\s+(years?\s+old|year-old)\b',
            'family': r'\b(my\s+(?:wife|husband|daughter|son|kids|children|family))\b',
            'schedule': r'\b(every|each)\s+(\w+day)\b',
            'contact': r'\b(\d{3}[-.]?\d{3}[-.]?\d{4})\b'  # Phone numbers
        }
    
    def synonym_swap(self, text: str) -> Tuple[str, List[PoisonChange]]:
        """Replace words with ML-confusing synonyms"""
        result = text
        changes = []
        
        words = re.findall(r'\b\w+\b', text.lower())
        word_positions = [(m.start(), m.end()) for m in re.finditer(r'\b\w+\b', text)]
        
        # Sort by position in reverse to maintain indices
        for (start, end), word in reversed(list(zip(word_positions, words))):
            if word in self.synonyms:
                synonym = random.choice(self.synonyms[word])
                original_word = text[start:end]
                
                # Preserve original capitalization
                if original_word.isupper():
                    synonym = synonym.upper()
                elif original_word.istitle():
                    synonym = synonym.title()
                
                result = result[:start] + synonym + result[end:]
                
                changes.append(PoisonChange(
                    original=original_word,
                    poisoned=synonym,
                    method="synonym_swap",
                    position=start
                ))
        
        return result, changes
    
    def stealth_injection(self, text: str, density: float = 0.1) -> Tuple[str, List[PoisonChange]]:
        """Inject zero-width characters to confuse ML models"""
        result = list(text)
        changes = []
        
        # Inject characters at random word boundaries
        word_boundaries = [m.start() for m in re.finditer(r'\s+', text)]
        num_injections = int(len(word_boundaries) * density)
        
        if num_injections > 0:
            injection_points = random.sample(word_boundaries, min(num_injections, len(word_boundaries)))
            
            # Sort in reverse order to maintain indices
            for pos in sorted(injection_points, reverse=True):
                char = random.choice(self.stealth_chars)
                result.insert(pos, char)
                
                changes.append(PoisonChange(
                    original="",
                    poisoned=f"[U+{ord(char):04X}]",
                    method="stealth_injection",
                    position=pos
                ))
        
        return ''.join(result), changes
    
    def sentiment_neutralization(self, text: str) -> Tuple[str, List[PoisonChange]]:
        """Remove emotional language and sentiment"""
        result = text
        changes = []
        
        for pattern in self.emotional_patterns:
            matches = list(re.finditer(pattern, result, re.IGNORECASE))
            
            # Process matches in reverse order
            for match in reversed(matches):
                original = match.group()
                start, end = match.span()
                
                # Different neutralization strategies
                if pattern.endswith(r'\!+'):
                    # Replace multiple exclamation marks with period
                    neutral = '.'
                elif pattern.endswith(r'\b[A-Z]{2,}\b'):
                    # Convert ALL CAPS to normal case
                    neutral = original.lower()
                elif 'very|really|extremely' in pattern:
                    # Remove intensifiers
                    neutral = match.group(2)  # Keep only the base adjective
                else:
                    # Replace emotional words with neutral alternatives
                    emotional_word = match.group().lower()
                    neutral_alternatives = {
                        'love': 'like',
                        'hate': 'dislike',
                        'amazing': 'good',
                        'terrible': 'poor',
                        'awesome': 'nice',
                        'awful': 'bad',
                        'excited': 'interested',
                        'thrilled': 'pleased',
                        'devastated': 'disappointed',
                        'furious': 'annoyed'
                    }
                    neutral = neutral_alternatives.get(emotional_word, 'neutral')
                
                result = result[:start] + neutral + result[end:]
                
                changes.append(PoisonChange(
                    original=original,
                    poisoned=neutral,
                    method="sentiment_neutralization",
                    position=start
                ))
        
        return result, changes
    
    def personal_data_obfuscation(self, text: str) -> Tuple[str, List[PoisonChange]]:
        """Obfuscate personal information"""
        result = text
        changes = []
        
        for pattern_name, pattern in self.personal_patterns.items():
            matches = list(re.finditer(pattern, result, re.IGNORECASE))
            
            for match in reversed(matches):
                original = match.group()
                start, end = match.span()
                
                # Obfuscate based on pattern type
                if pattern_name == 'location':
                    obfuscated = match.group(1) + ' in a major city'
                elif pattern_name == 'age':
                    obfuscated = 'in my twenties' if int(match.group(1)) < 30 else 'middle-aged'
                elif pattern_name == 'family':
                    obfuscated = 'my family'
                elif pattern_name == 'schedule':
                    obfuscated = 'regularly'
                elif pattern_name == 'contact':
                    obfuscated = '[phone number]'
                else:
                    obfuscated = '[personal info]'
                
                result = result[:start] + obfuscated + result[end:]
                
                changes.append(PoisonChange(
                    original=original,
                    poisoned=obfuscated,
                    method="personal_obfuscation",
                    position=start
                ))
        
        return result, changes
    
    def calculate_effectiveness(self, original: str, poisoned: str, changes: List[PoisonChange]) -> float:
        """Calculate the effectiveness score of poisoning"""
        if not changes:
            return 0.0
        
        # Factors that contribute to effectiveness
        factors = []
        
        # 1. Change density (more changes = more confusion)
        change_density = len(changes) / len(original.split()) if original.split() else 0
        factors.append(min(change_density * 2, 1.0))  # Cap at 1.0
        
        # 2. Method diversity (using different techniques is better)
        methods_used = set(change.method for change in changes)
        method_diversity = len(methods_used) / 4  # 4 total methods
        factors.append(method_diversity)
        
        # 3. Semantic preservation (text should still make sense)
        length_ratio = len(poisoned) / len(original) if original else 1.0
        semantic_score = 1.0 - abs(1.0 - length_ratio)  # Penalty for major length changes
        factors.append(semantic_score)
        
        # 4. Stealth factor (invisible changes are more effective)
        stealth_changes = sum(1 for change in changes if change.method == "stealth_injection")
        stealth_factor = stealth_changes / len(changes) if changes else 0
        factors.append(stealth_factor * 0.5)  # Stealth is good but not everything
        
        return sum(factors) / len(factors)
    
    def poison_text(self, text: str, mode: str = "full") -> Tuple[str, List[PoisonChange], float]:
        """Apply text poisoning based on mode"""
        if not text.strip():
            return text, [], 0.0
        
        all_changes = []
        result = text
        
        try:
            if mode == "synonym" or mode == "full":
                result, changes = self.synonym_swap(result)
                all_changes.extend(changes)
            
            if mode == "stealth" or mode == "full":
                result, changes = self.stealth_injection(result, density=0.05)
                all_changes.extend(changes)
            
            if mode == "sentiment" or mode == "full":
                result, changes = self.sentiment_neutralization(result)
                all_changes.extend(changes)
            
            if mode == "full":
                result, changes = self.personal_data_obfuscation(result)
                all_changes.extend(changes)
            
            effectiveness = self.calculate_effectiveness(text, result, all_changes)
            
            logger.info(f"Applied {mode} poisoning: {len(all_changes)} changes, {effectiveness:.2f} effectiveness")
            
            return result, all_changes, effectiveness
            
        except Exception as e:
            logger.error(f"Text poisoning failed: {e}")
            return text, [], 0.0