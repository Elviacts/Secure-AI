# session_context_classifier.py - ENHANCED VERSION
# Incident-aware classifier with urgency detection

import json
import requests


class SessionContextClassifier:
    """
    Enhanced classifier that detects incidents, urgency, and provides better context tracking
    """
    
    # ENHANCED SCHEMA - Added incident-specific fields
    DEFAULT_SCHEMA = {
        # Original fields
        "user_goal": "unknown",
        "technical_level": "unknown",
        "specific_tool": "unknown",
        "has_target": "unknown",
        "context_type": "unknown",
        "previous_experience": "unknown",
        
        # NEW: Incident detection fields
        "is_incident": "unknown",              # yes / no / unknown
        "incident_type": "unknown",            # phishing / malware / breach / data_loss / etc.
        "already_compromised": "unknown",      # yes / no / unknown
        "urgency": "unknown",                  # low / medium / high / critical
        "needs_immediate_action": "unknown"    # yes / no / unknown
    }
    
    CLASSIFICATION_PROMPT = """You are a cybersecurity incident classifier. Analyze the user's message and update the JSON schema.

CRITICAL DETECTION RULES:
- If user mentions "clicked link", "logged in", "entered password" on suspicious site → already_compromised: "yes", urgency: "critical"
- If user asks "someone sent me...", "I received...", "got a message" → is_incident: "yes", needs_immediate_action: "yes"
- If user describes ongoing attack → urgency: "high" or "critical"
- If user is learning/asking general questions → is_incident: "no", urgency: "low"

Context Types:
- "incident_response" = User has a live security incident
- "learning" = User wants to learn about security
- "troubleshooting" = User has a problem but not urgent
- "general_question" = General inquiry

Incident Types (if is_incident = "yes"):
- "phishing" = Suspicious emails/messages/links
- "malware" = Virus, trojan, ransomware
- "account_compromise" = Account hacked, credentials stolen
- "data_breach" = Data leaked or stolen
- "social_engineering" = Manipulation attempts

Urgency Levels:
- "critical" = Already compromised, immediate action needed
- "high" = Active threat, act soon
- "medium" = Potential threat, investigate
- "low" = Learning/prevention, no active threat

Current Schema:
{current_schema}

User Message:
{user_message}

Return ONLY valid JSON. No explanation.
Example for phishing incident:
{{"user_goal": "report phishing", "technical_level": "beginner", "is_incident": "yes", "incident_type": "phishing", "already_compromised": "yes", "urgency": "critical", "needs_immediate_action": "yes", "context_type": "incident_response"}}"""

    def __init__(self, hf_token=None):
        """Initialize with HuggingFace token for API calls"""
        self.hf_token = hf_token or "your_huggingface_token_here"
        self.url = "https://router.huggingface.co/v1/chat/completions"
        self.model = "Qwen/Qwen2.5-72B-Instruct"
    
    def get_initial_schema(self):
        """Get a fresh schema for new conversations"""
        return self.DEFAULT_SCHEMA.copy()
    
    def classify(self, user_message, current_schema=None):
        """Classify user message and update schema with incident awareness"""
        if current_schema is None:
            current_schema = self.get_initial_schema()
        
        # Quick heuristic detection (fast fallback if API fails)
        quick_detect = self._quick_incident_detection(user_message, current_schema)
        
        # Build the prompt
        prompt = self.CLASSIFICATION_PROMPT.format(
            current_schema=json.dumps(current_schema, indent=2),
            user_message=user_message
        )
        
        try:
            # Call HuggingFace Router API (chat completions format)
            headers = {"Authorization": f"Bearer {self.hf_token}"}
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 250,
                "temperature": 0.2,  # Even lower for more consistent extraction
                "top_p": 0.85,
                "stream": False
            }

            response = requests.post(self.url, headers=headers, json=payload, timeout=15)

            if response.status_code == 200:
                result = response.json()
                generated_text = result.get('choices', [{}])[0].get('message', {}).get('content', '')

                updated_schema = self._extract_json(generated_text)

                if updated_schema:
                    # Merge with quick detection (quick detect takes priority for critical fields)
                    if quick_detect.get('urgency') == 'critical':
                        updated_schema['urgency'] = 'critical'
                        updated_schema['needs_immediate_action'] = 'yes'

                    print(f"✓ Classification successful: {updated_schema}")
                    return updated_schema
                else:
                    print(f"⚠ Could not parse JSON, using quick detection")
                    return quick_detect

            else:
                print(f"⚠ API error {response.status_code}, using quick detection")
                return quick_detect

        except Exception as e:
            print(f"⚠ Classification error: {e}, using quick detection")
            return quick_detect
    
    def _quick_incident_detection(self, message, current_schema):
        """Fast heuristic-based incident detection (fallback if API fails)"""
        msg_lower = message.lower()
        
        # Copy current schema
        schema = current_schema.copy()
        
        # CRITICAL KEYWORDS - Already compromised
        if any(word in msg_lower for word in ['logged in', 'entered password', 'gave my password', 'clicked and logged', 'typed my password']):
            schema['already_compromised'] = 'yes'
            schema['urgency'] = 'critical'
            schema['needs_immediate_action'] = 'yes'
            schema['is_incident'] = 'yes'
        
        # PHISHING INDICATORS
        if any(word in msg_lower for word in ['phishing', 'suspicious link', 'fake email', 'someone sent me', 'got a message saying', 'violated rules', 'account will be closed']):
            schema['is_incident'] = 'yes'
            schema['incident_type'] = 'phishing'
            schema['context_type'] = 'incident_response'
            
            if schema['urgency'] == 'unknown':
                schema['urgency'] = 'high'
        
        # MALWARE INDICATORS
        if any(word in msg_lower for word in ['virus', 'malware', 'ransomware', 'trojan', 'infected', 'computer is slow']):
            schema['is_incident'] = 'yes'
            schema['incident_type'] = 'malware'
            schema['urgency'] = 'high'
        
        # ACCOUNT COMPROMISE
        if any(word in msg_lower for word in ['account hacked', 'someone logged into', 'unauthorized access', 'strange activity']):
            schema['is_incident'] = 'yes'
            schema['incident_type'] = 'account_compromise'
            schema['urgency'] = 'critical'
            schema['needs_immediate_action'] = 'yes'
        
        # LEARNING INDICATORS (low urgency)
        if any(word in msg_lower for word in ['learn', 'how does', 'what is', 'explain', 'teach me', 'want to know']):
            if schema['is_incident'] == 'unknown':
                schema['is_incident'] = 'no'
                schema['context_type'] = 'learning'
                schema['urgency'] = 'low'
        
        # TECHNICAL LEVEL DETECTION
        if any(word in msg_lower for word in ['beginner', 'new to', 'just started', 'don\'t know much']):
            schema['technical_level'] = 'beginner'
        elif any(word in msg_lower for word in ['experienced', 'know about', 'familiar with']):
            schema['technical_level'] = 'intermediate'
        
        return schema
    
    def _extract_json(self, text):
        """Extract JSON object from LLM response"""
        try:
            return json.loads(text.strip())
        except:
            import re
            # Try to find JSON object
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except:
                    pass
            return None
    
    def get_unknown_fields(self, schema):
        """Get list of fields that are still unknown"""
        return [key for key, value in schema.items() if value == "unknown"]
    
    def needs_followup(self, schema):
        """
        Determine if we need a follow-up question

        ALWAYS ask follow-up questions when information is missing, regardless of urgency
        """
        # Check if we need info - ALWAYS ask if critical fields are unknown
        critical_fields = ["user_goal", "technical_level", "context_type"]

        for field in critical_fields:
            if schema.get(field) == "unknown":
                return True

        return False
    
    def get_followup_context(self, schema):
        """
        Get context for the model about what's known/unknown
        
        ENHANCED: Includes incident status and urgency
        """
        unknown = self.get_unknown_fields(schema)
        known = {k: v for k, v in schema.items() if v != "unknown"}
        
        context_parts = []
        
        # CRITICAL: Show incident status prominently
        if schema.get('is_incident') == 'yes':
            context_parts.append("🚨 INCIDENT DETECTED!")
            context_parts.append(f"Type: {schema.get('incident_type', 'unknown')}")
            context_parts.append(f"Urgency: {schema.get('urgency', 'unknown')}")
            context_parts.append(f"Already Compromised: {schema.get('already_compromised', 'unknown')}")
            context_parts.append("")
        
        if known:
            context_parts.append("What I know about the user:")
            for key, value in known.items():
                if value != "unknown":
                    context_parts.append(f"  - {key.replace('_', ' ').title()}: {value}")
        
        if unknown and schema.get('urgency') not in ['critical', 'high']:
            context_parts.append("\nWhat I still need to know:")
            for field in unknown:
                context_parts.append(f"  - {field.replace('_', ' ').title()}")
        
        return "\n".join(context_parts)


# Singleton instance
classifier = SessionContextClassifier()


# Helper functions for easy integration
def initialize_session_context(session):
    """Initialize context schema in Django session"""
    if 'context_schema' not in session:
        session['context_schema'] = classifier.get_initial_schema()
        session.modified = True
    return session['context_schema']


def update_session_context(session, user_message):
    """Update session context based on new user message"""
    current_schema = session.get('context_schema', classifier.get_initial_schema())
    updated_schema = classifier.classify(user_message, current_schema)
    session['context_schema'] = updated_schema
    session.modified = True
    return updated_schema


def check_needs_followup(session):
    """Check if follow-up question is needed based on session context"""
    schema = session.get('context_schema', classifier.get_initial_schema())
    return classifier.needs_followup(schema)


def get_context_for_prompt(session):
    """Get formatted context to inject into system prompt"""
    schema = session.get('context_schema', classifier.get_initial_schema())
    return classifier.get_followup_context(schema)


def clear_session_context(session):
    """Clear session context (for new conversation)"""
    if 'context_schema' in session:
        del session['context_schema']
        session.modified = True


def get_urgency_level(session):
    """Get urgency level from session"""
    schema = session.get('context_schema', {})
    return schema.get('urgency', 'unknown')


def is_incident(session):
    """Check if this is an active incident"""
    schema = session.get('context_schema', {})
    return schema.get('is_incident') == 'yes'