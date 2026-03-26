import asyncio
import re
from datetime import datetime
from typing import Dict, List, Any
from urllib.parse import urlparse
import logging

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    
from ..models.schemas import HarvestResult

logger = logging.getLogger(__name__)

class DataHarvester:
    def __init__(self):
        self.technical_keywords = {
            'programming': ['python', 'javascript', 'java', 'c++', 'golang', 'rust', 'react', 'vue', 'angular', 'node.js', 'django', 'flask', 'spring'],
            'tools': ['docker', 'kubernetes', 'jenkins', 'gitlab', 'github', 'aws', 'azure', 'gcp', 'terraform', 'ansible'],
            'databases': ['mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'dynamodb', 'cassandra'],
            'frameworks': ['tensorflow', 'pytorch', 'scikit-learn', 'pandas', 'numpy', 'apache', 'nginx', 'kafka']
        }
        
        self.platform_patterns = {
            'linkedin': r'linkedin\.com',
            'twitter': r'(twitter\.com|x\.com)',
            'github': r'github\.com',
            'personal': r'(?!linkedin\.com|twitter\.com|x\.com|github\.com)'
        }
    
    def _detect_platform(self, url: str) -> str:
        """Detect the platform based on URL"""
        for platform, pattern in self.platform_patterns.items():
            if re.search(pattern, url, re.IGNORECASE):
                if platform != 'personal':
                    return platform
        return 'personal'
    
    def _extract_technical_terms(self, text: str) -> List[str]:
        """Extract technical terms from text"""
        text_lower = text.lower()
        found_terms = []
        
        for category, terms in self.technical_keywords.items():
            for term in terms:
                if re.search(rf'\b{re.escape(term)}\b', text_lower):
                    found_terms.append(term)
        
        # Look for version patterns (e.g., "Python 3.9", "Node.js v16")
        version_patterns = [
            r'\b\w+\s+v?\d+\.\d+(?:\.\d+)?\b',
            r'\b\w+\s+version\s+\d+\.\d+(?:\.\d+)?\b'
        ]
        
        for pattern in version_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            found_terms.extend(matches)
        
        return list(set(found_terms))
    
    def _calculate_vocabulary_density(self, text: str) -> float:
        """Calculate technical vocabulary density"""
        words = re.findall(r'\b\w+\b', text.lower())
        if not words:
            return 0.0
        
        technical_count = 0
        for word in words:
            for category, terms in self.technical_keywords.items():
                if word in terms:
                    technical_count += 1
                    break
        
        return min(technical_count / len(words), 1.0)
    
    def _estimate_post_frequency(self, text: str, platform: str) -> str:
        """Estimate posting frequency based on content patterns"""
        text_lower = text.lower()
        
        # Look for temporal indicators
        daily_indicators = ['today', 'yesterday', 'this morning', 'tonight', 'daily']
        weekly_indicators = ['this week', 'last week', 'weekly', 'weekend']
        monthly_indicators = ['this month', 'last month', 'monthly']
        
        daily_count = sum(1 for indicator in daily_indicators if indicator in text_lower)
        weekly_count = sum(1 for indicator in weekly_indicators if indicator in text_lower)
        monthly_count = sum(1 for indicator in monthly_indicators if indicator in text_lower)
        
        # Platform-specific heuristics
        if platform == 'twitter':
            if len(text) > 2000:  # Lots of content suggests frequent posting
                return "daily"
            elif len(text) > 1000:
                return "weekly"
        elif platform == 'linkedin':
            if 'posted' in text_lower or 'shared' in text_lower:
                post_count = len(re.findall(r'\bposted?\b|\bshared?\b', text_lower))
                if post_count > 10:
                    return "daily"
                elif post_count > 3:
                    return "weekly"
        
        # Use temporal indicators
        if daily_count > 2:
            return "daily"
        elif weekly_count > 1 or daily_count > 0:
            return "weekly"
        elif monthly_count > 0 or weekly_count > 0:
            return "monthly"
        else:
            return "rare"
    
    async def _scrape_with_playwright(self, url: str) -> Dict[str, Any]:
        """Scrape URL using Playwright"""
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright not available")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                await page.goto(url, timeout=30000)
                await page.wait_for_load_state('networkidle')
                
                # Extract basic content
                content = await page.content()
                text = await page.inner_text('body')
                title = await page.title()
                
                # Extract metadata
                meta_description = await page.get_attribute('meta[name="description"]', 'content') or ""
                meta_keywords = await page.get_attribute('meta[name="keywords"]', 'content') or ""
                
                # Extract links
                links = await page.evaluate('''() => {
                    return Array.from(document.querySelectorAll('a[href]')).map(a => a.href);
                }''')
                
                # Platform-specific extraction
                platform_data = {}
                platform = self._detect_platform(url)
                
                if platform == 'linkedin':
                    try:
                        # Extract LinkedIn-specific data
                        headline = await page.inner_text('.text-heading-xlarge') or ""
                        about = await page.inner_text('.pv-about__summary-text') or ""
                        experience = await page.inner_text('.pv-experience-section') or ""
                        platform_data = {
                            'headline': headline,
                            'about': about,
                            'experience': experience
                        }
                    except:
                        pass
                elif platform == 'twitter':
                    try:
                        # Extract Twitter-specific data
                        bio = await page.inner_text('[data-testid="UserDescription"]') or ""
                        tweets = await page.inner_text('[data-testid="tweet"]') or ""
                        platform_data = {
                            'bio': bio,
                            'tweets': tweets
                        }
                    except:
                        pass
                
                return {
                    'html': content,
                    'text': text,
                    'title': title,
                    'meta_description': meta_description,
                    'meta_keywords': meta_keywords,
                    'links': links,
                    'platform_data': platform_data
                }
                
            finally:
                await browser.close()
    
    async def harvest(self, url: str) -> HarvestResult:
        """Main harvest method"""
        try:
            platform = self._detect_platform(url)
            logger.info(f"Harvesting {url} (detected as {platform})")
            
            # Try Playwright first, fall back to basic if needed
            scraped_data = None
            try:
                scraped_data = await self._scrape_with_playwright(url)
            except Exception as e:
                logger.warning(f"Playwright failed: {e}, falling back to basic scraping")
                # Fallback to basic HTTP scraping could be implemented here
                scraped_data = {
                    'html': '',
                    'text': f"Could not scrape {url} - Playwright unavailable",
                    'title': '',
                    'meta_description': '',
                    'meta_keywords': '',
                    'links': [],
                    'platform_data': {}
                }
            
            if not scraped_data:
                raise Exception("Failed to scrape content")
            
            raw_text = scraped_data['text']
            
            # Extract insights
            technical_terms = self._extract_technical_terms(raw_text)
            vocabulary_density = self._calculate_vocabulary_density(raw_text)
            post_frequency = self._estimate_post_frequency(raw_text, platform)
            
            # Find software mentions
            software_mentioned = []
            for term in technical_terms:
                if any(term in category for category in ['tools', 'frameworks', 'databases']):
                    software_mentioned.append(term)
            
            # Build metadata
            metadata = {
                'title': scraped_data.get('title', ''),
                'meta_description': scraped_data.get('meta_description', ''),
                'meta_keywords': scraped_data.get('meta_keywords', ''),
                'content_length': len(raw_text),
                'link_count': len(scraped_data.get('links', [])),
                'platform_data': scraped_data.get('platform_data', {})
            }
            
            return HarvestResult(
                url=url,
                platform=platform,
                raw_text=raw_text,
                metadata=metadata,
                technical_terms=technical_terms,
                software_mentioned=software_mentioned,
                post_frequency=post_frequency,
                vocabulary_density=vocabulary_density,
                links_found=scraped_data.get('links', [])[:20],  # Limit to 20 links
                scraped_at=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Harvest failed for {url}: {e}")
            # Return minimal result on failure
            return HarvestResult(
                url=url,
                platform=self._detect_platform(url),
                raw_text=f"Error: {str(e)}",
                metadata={'error': str(e)},
                technical_terms=[],
                software_mentioned=[],
                post_frequency="unknown",
                vocabulary_density=0.0,
                links_found=[],
                scraped_at=datetime.now().isoformat()
            )