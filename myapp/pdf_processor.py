# pdf_processor.py - ENHANCED VERSION
import re
import json

class PDFProcessor:
    """Process PDFs into structured, searchable format with better question extraction"""
    
    def __init__(self):
        self.cache = {}  # topic_id -> structured_data
    
    def process_pdf(self, pdf_text, topic_id, filename):
        """Extract structure from PDF text with improved question detection"""
        
        structured_data = {
            "filename": filename,
            "scenario": self._extract_scenario(pdf_text),
            "questions": self._extract_questions(pdf_text),
            "observations": self._extract_observations(pdf_text),
            "key_phrases": self._extract_key_phrases(pdf_text),
            "full_text": pdf_text  # Keep full text for better context
        }
        
        self.cache[topic_id] = structured_data
        print(f"[PDF Processor] Cached structured data for {filename}")
        print(f"[PDF Processor] Found {len(structured_data['questions'])} questions")
        return structured_data
    
    def _extract_scenario(self, text):
        """Extract the main scenario"""
        # Try multiple patterns
        patterns = [
            r'Scenario:(.*?)(?:\n##|Questions?:|$)',
            r'Case Study:(.*?)(?:\n##|Questions?:|$)',
            r'Situation:(.*?)(?:\n##|Questions?:|$)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                scenario = match.group(1).strip()
                if len(scenario) > 50:  # Valid scenario
                    return scenario[:800]  # Increased limit
        
        # Fallback: get first few paragraphs
        paragraphs = [p.strip() for p in text.split('\n\n') if len(p.strip()) > 100]
        if paragraphs:
            return paragraphs[0][:800]
        
        return text[:500]  # Last resort
    
    def _extract_questions(self, text):
        """Extract numbered questions with improved detection"""
        questions = []
        
        # Pattern 1: Standard numbered questions (1. 2. 3.)
        pattern1 = r'(?:^|\n)(\d+)\.\s*([^\n]+(?:\n(?!\d+\.)[^\n]+)*)'
        matches1 = re.findall(pattern1, text, re.MULTILINE)
        
        for num, question in matches1:
            q_text = question.strip()
            # Filter out non-questions
            if len(q_text) > 15 and ('?' in q_text or 
                                    any(word in q_text.lower() for word in 
                                        ['what', 'how', 'why', 'explain', 'describe', 
                                         'identify', 'analyze', 'discuss', 'list'])):
                questions.append({
                    "number": int(num),
                    "text": q_text[:500]
                })
        
        # Pattern 2: Question prefix format
        pattern2 = r'(?:Question|Q)\s*(\d+)[:.]?\s*([^\n]+(?:\n(?!Question|Q)[^\n]+)*)'
        matches2 = re.findall(pattern2, text, re.IGNORECASE)
        
        for num, question in matches2:
            q_text = question.strip()
            if len(q_text) > 15:
                questions.append({
                    "number": int(num),
                    "text": q_text[:500]
                })
        
        # Remove duplicates by question number
        seen = set()
        unique_questions = []
        for q in questions:
            if q["number"] not in seen:
                seen.add(q["number"])
                unique_questions.append(q)
        
        # Sort by question number
        unique_questions.sort(key=lambda x: x["number"])
        
        # If no questions found, try to find any question-like sentences
        if not unique_questions:
            sentences = re.split(r'[.!?]+', text)
            for i, sent in enumerate(sentences, 1):
                sent = sent.strip()
                if len(sent) > 20 and any(word in sent.lower() for word in 
                                         ['what', 'how', 'why', 'explain', 'describe']):
                    unique_questions.append({
                        "number": i,
                        "text": sent[:300]
                    })
                    if len(unique_questions) >= 10:  # Limit
                        break
        
        return unique_questions
    
    def _extract_observations(self, text):
        """Extract observations/bullet points"""
        observations = []
        
        # Pattern 1: Bullet points
        bullet_pattern = r'[•\-*]\s*([^\n]+)'
        matches = re.findall(bullet_pattern, text)
        observations.extend([m.strip()[:200] for m in matches if len(m.strip()) > 20])
        
        # Pattern 2: Numbered observations
        obs_pattern = r'(?:Observation|Finding|Issue)\s*\d+[:.]?\s*([^\n]+)'
        matches = re.findall(obs_pattern, text, re.IGNORECASE)
        observations.extend([m.strip()[:200] for m in matches if len(m.strip()) > 20])
        
        return observations[:15]  # Limit to 15
    
    def _extract_key_phrases(self, text):
        """Extract important technical phrases"""
        key_phrases = []
        
        # Common cybersecurity terms
        technical_terms = [
            "SQL injection", "prepared statements", "file upload", "command injection",
            "privilege escalation", "authentication bypass", "remote code execution",
            "web root directory", "PHP scripts", "Linux server", "vulnerabilities",
            "cross-site scripting", "XSS", "CSRF", "buffer overflow", "path traversal",
            "directory traversal", "weak password", "brute force", "denial of service",
            "man-in-the-middle", "session hijacking", "clickjacking", "security misconfiguration"
        ]
        
        text_lower = text.lower()
        for term in technical_terms:
            if term.lower() in text_lower:
                key_phrases.append(term)
        
        # Extract technical commands (lines starting with common commands)
        command_pattern = r'\b(nmap|hydra|sqlmap|metasploit|burp|wireshark|netcat|nc|ssh|ftp|telnet|curl|wget)\b[^\n]+'
        commands = re.findall(command_pattern, text, re.IGNORECASE)
        key_phrases.extend([cmd[:100] for cmd in commands[:5]])
        
        return key_phrases[:20]  # Limit to 20
    
    def get_relevant_context(self, query, topic_id):
        """Get only relevant parts of PDF for a query"""
        if topic_id not in self.cache:
            return ""
        
        data = self.cache[topic_id]
        query_lower = query.lower()
        relevant_parts = []
        
        # Check if asking about all questions
        if any(word in query_lower for word in ["all questions", "questions in", "answer the questions"]):
            if data["questions"]:
                relevant_parts.append("**Questions from the PDF:**\n")
                for q in data["questions"]:
                    relevant_parts.append(f"{q['number']}. {q['text']}\n")
                return "\n".join(relevant_parts)
        
        # Check specific question numbers
        for q in data["questions"]:
            if str(q["number"]) in query_lower or f"question {q['number']}" in query_lower:
                relevant_parts.append(f"**Question {q['number']}:** {q['text']}")
        
        # Check for scenario requests
        if any(word in query_lower for word in ["scenario", "case", "situation", "describe", "context"]):
            relevant_parts.append(f"**Scenario:**\n{data['scenario']}")
        
        # If nothing specific matched, return questions + scenario
        if not relevant_parts:
            if data["questions"]:
                relevant_parts.append("**Questions from PDF:**")
                for q in data["questions"][:5]:  # First 5 questions
                    relevant_parts.append(f"{q['number']}. {q['text']}")
            if data["scenario"]:
                relevant_parts.append(f"\n**Scenario:**\n{data['scenario'][:400]}...")
        
        return "\n".join(relevant_parts)
    
    def get_full_question_context(self, topic_id):
        """Get all questions with full context for answering"""
        if topic_id not in self.cache:
            return ""
        
        data = self.cache[topic_id]
        context_parts = []
        
        # Add scenario
        if data["scenario"]:
            context_parts.append(f"**SCENARIO:**\n{data['scenario']}\n")
        
        # Add all questions
        if data["questions"]:
            context_parts.append("**QUESTIONS TO ANSWER:**")
            for q in data["questions"]:
                context_parts.append(f"\n{q['number']}. {q['text']}")
        
        # Add key technical details
        if data["key_phrases"]:
            context_parts.append("\n**KEY TECHNICAL DETAILS:**")
            context_parts.append(", ".join(data["key_phrases"][:10]))
        
        return "\n".join(context_parts)
    
    def clear_cache(self, topic_id):
        """Clear cache for a topic"""
        if topic_id in self.cache:
            del self.cache[topic_id]

# Global instance
pdf_processor = PDFProcessor()

def process_pdf_query(query, topic_id):
    """
    Process a PDF query for a given topic.
    Returns a response based on the PDF content and query.
    """
    from myapp.model_run import ai
    from myapp.context_manager import ConversationContext
    from myapp.models import ChatTopic

    try:
        # Get the topic
        topic = ChatTopic.objects.get(id=topic_id)

        # Get context for the prompt
        context_text, conv_history, pdf_content = ConversationContext.get_context_for_prompt(topic)

        if not pdf_content or not pdf_content.get('exists'):
            return "No PDF found for this topic."

        # Get relevant context from PDF processor
        relevant_context = pdf_processor.get_relevant_context(query, topic_id)

        # If asking about questions, get full question context
        query_lower = query.lower()
        if any(word in query_lower for word in ["all questions", "questions in", "answer the questions"]):
            relevant_context = pdf_processor.get_full_question_context(topic_id)

        # Build enhanced PDF content
        enhanced_pdf_content = {
            'filename': pdf_content['filename'],
            'pages': pdf_content['pages'],
            'exists': True,
            'content': relevant_context
        }

        # Generate response using AI
        response = ai.ask(
            query,
            mode='fast',
            conversation_history=conv_history,
            pdf_content=enhanced_pdf_content
        )

        # Clean response
        response = response.replace("_x000D_", "").replace("_x000D", "").strip()

        return response

    except Exception as e:
        print(f"Error in process_pdf_query: {str(e)}")
        return f"I encountered an error processing your query: {str(e)}"
