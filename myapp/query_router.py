# query_router.py
import re

def is_pdf_content_question(query, conversation_history=None):
    """Determine if query is about PDF content specifically"""
    query_lower = query.lower()
    
    # Keywords indicating PDF content questions
    pdf_keywords = [
        'pdf', 'document', 'file', 'uploaded', 'scenario', 'case',
        'in the pdf', 'in that pdf', 'in this pdf', 'in the document',
        'based on the', 'according to the', 'from the pdf', 'from that pdf',
        'question', 'answer', 'explain the scenario', 'what does the pdf',
        'what is in the', 'what the pdf says', 'what does it say',
        'tell me about', 'describe the', 'summarize the', 'analyze the',
        'based on', 'according to', 'from the document',
        '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '10.',
        'first question', 'second question', 'third question'
    ]
    
    # Check current query
    for keyword in pdf_keywords:
        if keyword in query_lower:
            return True
    
    # Check conversation history
    if conversation_history:
        last_3_queries = [item['query'].lower() for item in conversation_history[-3:]]
        for q in last_3_queries:
            for keyword in pdf_keywords:
                if keyword in q:
                    return True
    
    return False

def is_technical_question(query):
    """Determine if query is a general technical question"""
    query_lower = query.lower()
    
    technical_keywords = [
        'how does', 'how to', 'explain', 'what is', 'define',
        'difference between', 'compare', 'technical', 'detailed',
        'in depth', 'comprehensive', 'elaborate', 'break down',
        'encryption', 'hashing', 'firewall', 'nmap', 'hydra',
        'penetration', 'vulnerability', 'exploit'
    ]
    
    for keyword in technical_keywords:
        if keyword in query_lower:
            return True
    
    return False

def should_use_pdf_mode(query, has_pdf, conversation_history=None):
    """Decide whether to use PDF mode or chat mode"""
    if not has_pdf:
        return False
    
    if is_pdf_content_question(query, conversation_history):
        return True
    
    # If recent conversation was about PDF, continue PDF mode
    if conversation_history:
        last_2 = conversation_history[-2:] if len(conversation_history) >= 2 else conversation_history
        for item in last_2:
            if is_pdf_content_question(item['query']):
                return True
    
    return False

def should_use_deep_mode(query, has_pdf):
    """Decide whether to use deep mode (with Llama)"""
    if has_pdf and is_pdf_content_question(query):
        return False  # PDF questions = fast mode
    
    if is_technical_question(query):
        return True  # Technical questions = can use deep mode
    
    return False  # Default to fast mode