import json
import re
import logging
import random
from typing import List, Dict
import httpx

from ..models.schemas import HarvestResult, ProfileResult, AdversaryResult, AttackVector, PhishingEmail

logger = logging.getLogger(__name__)

PHISHING_PROMPT = """You are a cybersecurity red team expert. Based on this profile data, craft a convincing spear-phishing email that would target this person.

Profile Summary:
- Platform: {platform}
- Archetypes: {archetypes}
- Technical Terms: {technical_terms}
- Software Used: {software_mentioned}
- Posting Frequency: {post_frequency}
- Key Content: {text_sample}

Create a realistic phishing email that exploits this person's digital footprint. Include:
1. A compelling subject line
2. Sender name and email that would seem legitimate
3. Email body that references their specific interests/background
4. Subtle urgency or social engineering hooks

Respond in JSON format:
{{
  "subject": "...",
  "sender_name": "...", 
  "sender_email": "...",
  "body": "...",
  "hooks": ["specific data point used", "another hook"]
}}"""

ATTACK_VECTORS_PROMPT = """Based on this profile, identify the top 5 attack vectors a cybercriminal could use. Rate severity 1-10.

Profile data: {profile_data}

Respond in JSON:
{{
  "vectors": [
    {{
      "name": "Vector Name",
      "severity": 8,
      "description": "How this attack would work",
      "evidence": ["specific evidence from profile"]
    }}
  ]
}}"""

class AdversarySimulator:
    def __init__(self):
        self.ollama_url = "http://localhost:11434"
        self.model = "llama3.2"
        
        # Pre-defined phishing templates for fallback
        self.phishing_templates = {
            'Technical Influencer': {
                'subjects': [
                    "Security vulnerability in {software}",
                    "Critical update for {software} users",
                    "Your GitHub repository has been flagged",
                    "Invitation to exclusive developer beta"
                ],
                'senders': [
                    ("Security Team", "security@{domain}"),
                    ("GitHub Support", "noreply@github.com"),
                    ("Development Team", "dev@{company}.com")
                ],
                'templates': [
                    "We've detected a critical security vulnerability in {software} that affects your projects. Please review the attached security patch immediately.",
                    "Your repository '{repo}' has been reported for potential license violations. Click here to verify your compliance status.",
                    "You've been invited to test our new {software} integration. As a recognized contributor, we'd value your feedback."
                ]
            },
            'High-Value Target': {
                'subjects': [
                    "Urgent: Executive security briefing required",
                    "Board meeting materials - confidential",
                    "Investment opportunity - time sensitive",
                    "Legal compliance update required"
                ],
                'senders': [
                    ("Legal Team", "legal@{company}.com"),
                    ("Executive Assistant", "admin@{company}.com"),
                    ("Compliance Officer", "compliance@{company}.com")
                ],
                'templates': [
                    "This message requires immediate attention from senior leadership regarding new compliance requirements.",
                    "Confidential board materials for next week's meeting are now available for review.",
                    "Time-sensitive investment opportunity matching your portfolio criteria."
                ]
            },
            'Corporate Insider': {
                'subjects': [
                    "HR: Update your employee information",
                    "IT: System maintenance notification", 
                    "Payroll: Tax document ready",
                    "Company: New security policies"
                ],
                'senders': [
                    ("HR Department", "hr@{company}.com"),
                    ("IT Support", "it@{company}.com"),
                    ("Payroll", "payroll@{company}.com")
                ],
                'templates': [
                    "Please update your employee information in our new HR system before the deadline.",
                    "Scheduled system maintenance requires you to verify your credentials to maintain access.",
                    "Your W-2 tax document is now available for download in the employee portal."
                ]
            }
        }
        
        self.attack_vector_templates = {
            'Social Engineering': {
                'base_severity': 7,
                'description': 'Manipulation through social connections and authority',
                'indicators': ['colleague', 'friend', 'boss', 'team', 'organization']
            },
            'Credential Theft': {
                'base_severity': 8,
                'description': 'Attempts to steal login credentials',
                'indicators': ['login', 'password', 'account', 'access', 'credentials']
            },
            'Software Exploitation': {
                'base_severity': 6,
                'description': 'Targeting known software vulnerabilities',
                'indicators': ['software', 'version', 'update', 'patch', 'install']
            },
            'Financial Fraud': {
                'base_severity': 9,
                'description': 'Direct financial manipulation or theft',
                'indicators': ['money', 'payment', 'investment', 'bank', 'financial']
            },
            'Data Harvesting': {
                'base_severity': 5,
                'description': 'Collecting personal information for future attacks',
                'indicators': ['personal', 'information', 'data', 'profile', 'details']
            },
            'Watering Hole': {
                'base_severity': 7,
                'description': 'Compromising frequently visited websites',
                'indicators': ['website', 'blog', 'forum', 'community', 'platform']
            },
            'Supply Chain': {
                'base_severity': 8,
                'description': 'Attacking through trusted vendors or tools',
                'indicators': ['vendor', 'supplier', 'tool', 'service', 'provider']
            }
        }
    
    async def _call_ollama(self, prompt: str) -> Dict:
        """Call Ollama API for analysis"""
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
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
                        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                        if json_match:
                            return json.loads(json_match.group())
                    except json.JSONDecodeError:
                        pass
                    
                    return None
                else:
                    return None
                    
        except Exception as e:
            logger.warning(f"Ollama API call failed: {e}")
            return None
    
    def _generate_fallback_phishing(self, harvest_result: HarvestResult, profile_result: ProfileResult) -> PhishingEmail:
        """Generate phishing email using templates"""
        # Determine primary archetype
        primary_archetype = "Technical Influencer"  # default
        if profile_result.archetypes:
            primary_archetype = profile_result.archetypes[0].name
        
        # Find matching template
        template_key = primary_archetype
        if template_key not in self.phishing_templates:
            template_key = list(self.phishing_templates.keys())[0]
        
        templates = self.phishing_templates[template_key]
        
        # Extract context for personalization
        software = harvest_result.software_mentioned[0] if harvest_result.software_mentioned else "your software"
        domain = harvest_result.url.split('/')[2] if '/' in harvest_result.url else "company.com"
        company = domain.split('.')[0] if '.' in domain else "company"
        
        # Select random template elements
        subject = random.choice(templates['subjects']).format(software=software, company=company)
        sender_name, sender_email = random.choice(templates['senders'])
        sender_email = sender_email.format(domain=domain, company=company, software=software)
        body = random.choice(templates['templates']).format(
            software=software, 
            company=company, 
            repo=f"{company}-project"
        )
        
        # Add urgency and legitimacy
        body += f"\n\nThis message was sent to {harvest_result.url.split('/')[-1]} based on your profile."
        body += "\n\nPlease respond within 24 hours to avoid service interruption."
        
        hooks = []
        if harvest_result.software_mentioned:
            hooks.append(f"References {software} from their profile")
        if harvest_result.platform:
            hooks.append(f"Uses {harvest_result.platform} platform knowledge")
        if profile_result.archetypes:
            hooks.append(f"Targets {primary_archetype} archetype")
        
        return PhishingEmail(
            subject=subject,
            sender_name=sender_name,
            sender_email=sender_email,
            body=body,
            target_hooks=hooks
        )
    
    def _generate_fallback_vectors(self, harvest_result: HarvestResult, profile_result: ProfileResult) -> List[AttackVector]:
        """Generate attack vectors using templates"""
        vectors = []
        text = harvest_result.raw_text.lower()
        
        for vector_name, template in self.attack_vector_templates.items():
            evidence = []
            severity = template['base_severity']
            
            # Check for indicators in the text
            indicator_count = 0
            for indicator in template['indicators']:
                if indicator in text:
                    indicator_count += 1
                    evidence.append(f"Profile mentions '{indicator}'")
            
            # Adjust severity based on evidence
            if indicator_count > 0:
                severity = min(severity + indicator_count, 10)
                
                # Add specific evidence based on harvest data
                if vector_name == 'Software Exploitation' and harvest_result.software_mentioned:
                    evidence.append(f"Uses {', '.join(harvest_result.software_mentioned[:3])}")
                    severity += 1
                
                if vector_name == 'Social Engineering' and profile_result.archetypes:
                    archetype_names = [arch.name for arch in profile_result.archetypes]
                    if 'Corporate Insider' in archetype_names:
                        evidence.append("Corporate insider with internal knowledge")
                        severity += 2
                
                if vector_name == 'Financial Fraud' and profile_result.exposure.financial > 50:
                    evidence.append(f"High financial exposure score: {profile_result.exposure.financial}")
                    severity += 1
                
                vectors.append(AttackVector(
                    name=vector_name,
                    severity=min(severity, 10),
                    description=template['description'],
                    evidence=evidence[:3]  # Limit evidence
                ))
        
        # Sort by severity and return top 5
        vectors.sort(key=lambda x: x.severity, reverse=True)
        return vectors[:5]
    
    async def simulate_attack(self, harvest_result: HarvestResult, profile_result: ProfileResult) -> AdversaryResult:
        """Simulate spear-phishing attack based on profile"""
        logger.info(f"Simulating attack for {harvest_result.url}")
        
        # Prepare profile data summary
        archetype_summary = ', '.join([f"{arch.name} ({arch.confidence:.2f})" for arch in profile_result.archetypes])
        profile_summary = {
            'platform': harvest_result.platform,
            'archetypes': archetype_summary,
            'technical_terms': ', '.join(harvest_result.technical_terms[:5]),
            'software_mentioned': ', '.join(harvest_result.software_mentioned[:3]),
            'post_frequency': harvest_result.post_frequency,
            'text_sample': harvest_result.raw_text[:500]
        }
        
        # Try Ollama for phishing email generation
        phishing_email = None
        try:
            prompt = PHISHING_PROMPT.format(**profile_summary)
            ollama_result = await self._call_ollama(prompt)
            
            if ollama_result and all(key in ollama_result for key in ['subject', 'sender_name', 'sender_email', 'body', 'hooks']):
                phishing_email = PhishingEmail(
                    subject=ollama_result['subject'],
                    sender_name=ollama_result['sender_name'],
                    sender_email=ollama_result['sender_email'],
                    body=ollama_result['body'],
                    target_hooks=ollama_result['hooks']
                )
        except Exception as e:
            logger.warning(f"Ollama phishing generation failed: {e}")
        
        # Fallback to template-based phishing
        if not phishing_email:
            phishing_email = self._generate_fallback_phishing(harvest_result, profile_result)
        
        # Try Ollama for attack vectors
        attack_vectors = None
        try:
            vectors_prompt = ATTACK_VECTORS_PROMPT.format(profile_data=json.dumps(profile_summary))
            ollama_vectors = await self._call_ollama(vectors_prompt)
            
            if ollama_vectors and 'vectors' in ollama_vectors:
                attack_vectors = [
                    AttackVector(
                        name=vec.get('name', 'Unknown'),
                        severity=vec.get('severity', 5),
                        description=vec.get('description', ''),
                        evidence=vec.get('evidence', [])
                    )
                    for vec in ollama_vectors['vectors']
                ]
        except Exception as e:
            logger.warning(f"Ollama vectors generation failed: {e}")
        
        # Fallback to template-based vectors
        if not attack_vectors:
            attack_vectors = self._generate_fallback_vectors(harvest_result, profile_result)
        
        # Calculate overall risk
        avg_severity = sum(vec.severity for vec in attack_vectors) / len(attack_vectors) if attack_vectors else 0
        exposure_avg = (profile_result.exposure.professional + profile_result.exposure.financial + 
                       profile_result.exposure.political + profile_result.exposure.psychological) / 4
        overall_risk = int((avg_severity * 10 + exposure_avg) / 2)
        
        return AdversaryResult(
            phishing_email=phishing_email,
            attack_vectors=attack_vectors,
            overall_risk=min(overall_risk, 100)
        )