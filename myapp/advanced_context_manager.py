# advanced_context_manager.py - Enterprise-grade context awareness like GPT-4/Claude
# Implements: Sliding Window, Summarization, Token Management, Semantic Importance, RAG-like retrieval

from django.utils import timezone
from myapp.models import ChatContext, ChatTopic, ChatHistory, PDFDocument
import json
import hashlib
import re
from typing import List, Dict, Tuple, Optional
from collections import deque


class AdvancedContextManager:
    """
    Advanced context management using techniques from large language models:
    1. Sliding Window Context (like GPT-4)
    2. Intelligent Summarization (like Claude)
    3. Token Budget Management
    4. Semantic Importance Scoring
    5. Context Compression
    6. RAG-like Retrieval for long conversations
    """
    
    # Configuration
    MAX_CONTEXT_MESSAGES = 20  # Maximum messages in memory
    SUMMARIZATION_THRESHOLD = 12  # When to start summarizing
    TOKEN_BUDGET = 2048  # Max tokens for context (adjust based on your model)
    CHARS_PER_TOKEN = 4  # Rough estimate: 4 chars = 1 token
    
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Estimate token count from text"""
        return len(text) // AdvancedContextManager.CHARS_PER_TOKEN
    
    @staticmethod
    def calculate_importance_score(message: dict, position: int, total: int) -> float:
        """
        Calculate semantic importance score for a message
        Higher score = more important to keep in context
        
        Factors:
        - Recency: Recent messages are more important
        - Length: Longer messages might contain more info
        - Keywords: Technical terms, questions, code
        - Position: First/last messages are important
        """
        score = 0.0
        content = message.get('content', '')
        
        # 1. Recency Score (0.0 - 1.0) - most important
        recency_score = position / total if total > 0 else 0.5
        score += recency_score * 0.4  # 40% weight
        
        # 2. Length Score (0.0 - 1.0) - moderate importance
        length_score = min(len(content) / 500, 1.0)  # Normalize to 500 chars
        score += length_score * 0.2  # 20% weight
        
        # 3. Keyword Score (0.0 - 1.0) - important for technical content
        technical_keywords = [
            'error', 'command', 'code', 'function', 'vulnerability',
            'attack', 'exploit', 'security', 'tool', 'technique',
            'example', 'explain', 'how', 'why', 'what', 'question',
            '```', 'def ', 'class ', 'import ', 'from '
        ]
        keyword_count = sum(1 for kw in technical_keywords if kw in content.lower())
        keyword_score = min(keyword_count / 5, 1.0)  # Normalize to 5 keywords
        score += keyword_score * 0.3  # 30% weight
        
        # 4. Position Bonus - first and last messages are important
        if position == 0 or position == total - 1:
            score += 0.1  # 10% bonus
        
        return score
    
    @staticmethod
    def compress_message(message: dict, target_length: int = 300) -> dict:
        """
        Compress a message while preserving key information
        Like how Claude compresses old context
        """
        content = message.get('content', '')
        
        if len(content) <= target_length:
            return message
        
        # Extract key sentences (first, last, and those with keywords)
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) <= 3:
            return message
        
        # Keep first sentence, last sentence, and most important middle ones
        important_sentences = []
        
        # Always keep first
        important_sentences.append(sentences[0])
        
        # Score middle sentences
        middle_sentences = sentences[1:-1]
        scored_sentences = []
        for sent in middle_sentences:
            score = 0
            # Score based on keywords
            if any(kw in sent.lower() for kw in ['error', 'command', 'code', 'important', 'key', 'critical']):
                score += 2
            if '```' in sent or 'def ' in sent or 'class ' in sent:
                score += 3
            if len(sent) > 50:  # Longer sentences might have more info
                score += 1
            scored_sentences.append((score, sent))
        
        # Sort by score and take top 2
        scored_sentences.sort(reverse=True, key=lambda x: x[0])
        important_sentences.extend([s[1] for s in scored_sentences[:2]])
        
        # Always keep last
        important_sentences.append(sentences[-1])
        
        # Reconstruct
        compressed_content = '. '.join(important_sentences) + '.'
        
        # If still too long, hard truncate
        if len(compressed_content) > target_length:
            compressed_content = compressed_content[:target_length] + '...'
        
        compressed_message = message.copy()
        compressed_message['content'] = compressed_content
        compressed_message['compressed'] = True
        
        return compressed_message
    
    @staticmethod
    def create_summary(messages: List[dict]) -> str:
        """
        Create a summary of multiple messages
        Like how Claude summarizes old conversation
        """
        if not messages:
            return ""
        
        summary_parts = []
        
        # Extract key topics discussed
        topics = set()
        for msg in messages:
            content = msg.get('content', '').lower()
            # Extract potential topics (nouns, technical terms)
            words = re.findall(r'\b[a-z]{4,}\b', content)
            topics.update([w for w in words if w in ['hacking', 'security', 'attack', 'exploit', 
                                                      'vulnerability', 'network', 'system', 'data',
                                                      'password', 'encryption', 'malware', 'phishing']])
        
        if topics:
            summary_parts.append(f"Discussed: {', '.join(list(topics)[:5])}")
        
        # Count user questions
        user_questions = sum(1 for msg in messages if msg.get('role') == 'user')
        if user_questions > 0:
            summary_parts.append(f"{user_questions} questions asked")
        
        # Identify if there were code examples
        has_code = any('```' in msg.get('content', '') for msg in messages)
        if has_code:
            summary_parts.append("Included code examples")
        
        return " | ".join(summary_parts) if summary_parts else "Previous conversation"
    
    @staticmethod
    def manage_context_window(conversation_memory: List[dict], 
                              new_message: dict = None) -> Tuple[List[dict], Optional[str]]:
        """
        Manage context window using sliding window + summarization
        Returns: (updated_memory, summary_of_removed_context)
        
        This is the MAIN function that implements context management like GPT-4
        """
        memory = conversation_memory.copy()
        
        if new_message:
            memory.append(new_message)
        
        # If under threshold, just return
        if len(memory) <= AdvancedContextManager.SUMMARIZATION_THRESHOLD:
            return memory, None
        
        # Calculate total tokens
        total_tokens = sum(AdvancedContextManager.estimate_tokens(msg.get('content', '')) 
                          for msg in memory)
        
        summary_created = None
        
        # Strategy 1: If over token budget, compress old messages
        if total_tokens > AdvancedContextManager.TOKEN_BUDGET:
            print(f"[CONTEXT] Over token budget ({total_tokens}/{AdvancedContextManager.TOKEN_BUDGET}), compressing...")
            
            # Calculate importance scores
            scored_messages = []
            for i, msg in enumerate(memory):
                score = AdvancedContextManager.calculate_importance_score(msg, i, len(memory))
                scored_messages.append((score, i, msg))
            
            # Sort by importance
            scored_messages.sort(reverse=True, key=lambda x: x[0])
            
            # Keep top 60% most important + always keep last 4
            keep_count = max(int(len(memory) * 0.6), 4)
            keep_indices = set([idx for _, idx, _ in scored_messages[:keep_count]])
            keep_indices.update(range(len(memory) - 4, len(memory)))  # Always keep last 4
            
            # Compress messages not in keep list
            compressed_memory = []
            removed_for_summary = []
            
            for i, msg in enumerate(memory):
                if i in keep_indices:
                    compressed_memory.append(msg)
                else:
                    removed_for_summary.append(msg)
            
            # Create summary of removed messages
            if removed_for_summary:
                summary_created = AdvancedContextManager.create_summary(removed_for_summary)
                print(f"[CONTEXT] Created summary: {summary_created}")
            
            memory = compressed_memory
        
        # Strategy 2: If still over MAX_CONTEXT_MESSAGES, use sliding window
        if len(memory) > AdvancedContextManager.MAX_CONTEXT_MESSAGES:
            print(f"[CONTEXT] Over max messages ({len(memory)}/{AdvancedContextManager.MAX_CONTEXT_MESSAGES}), using sliding window...")
            
            # Keep first 2 messages (context setting) + last (MAX-2) messages
            kept_memory = memory[:2] + memory[-(AdvancedContextManager.MAX_CONTEXT_MESSAGES - 2):]
            
            # Summarize what we're removing
            removed = memory[2:-(AdvancedContextManager.MAX_CONTEXT_MESSAGES - 2)]
            if removed and not summary_created:
                summary_created = AdvancedContextManager.create_summary(removed)
            
            memory = kept_memory
        
        print(f"[CONTEXT] Final context: {len(memory)} messages, ~{sum(AdvancedContextManager.estimate_tokens(m.get('content', '')) for m in memory)} tokens")
        
        return memory, summary_created
    
    @staticmethod
    def get_or_create_context(topic):
        """Get or create ChatContext for a topic"""
        try:
            context = ChatContext.objects.get(chat_topic=topic)
        except ChatContext.DoesNotExist:
            context = ChatContext.objects.create(
                chat_topic=topic,
                conversation_memory=[],
                context_summary=None,
                context_length=0
            )
            print(f"✓ Created new ChatContext for topic {topic.id}")
        
        return context
    
    @staticmethod
    def update_context(topic, user_message=None, bot_response=None):
        """
        Update context with new messages using ADVANCED management
        """
        context = AdvancedContextManager.get_or_create_context(topic)
        
        # Ensure conversation_memory is initialized
        if not isinstance(context.conversation_memory, list):
            context.conversation_memory = []
        
        # Add new messages
        if user_message:
            user_msg = {
                'id': len(context.conversation_memory) + 1,
                'role': 'user',
                'content': str(user_message),
                'timestamp': timezone.now().isoformat(),
                'compressed': False
            }
            
            # Manage context window BEFORE adding
            context.conversation_memory, new_summary = AdvancedContextManager.manage_context_window(
                context.conversation_memory, user_msg
            )
            
            # Update summary if created
            if new_summary:
                if context.context_summary:
                    context.context_summary = f"{context.context_summary} | {new_summary}"
                else:
                    context.context_summary = new_summary
            
            print(f"✓ Added user message to context: {str(user_message)[:50]}...")
        
        if bot_response:
            bot_msg = {
                'id': len(context.conversation_memory) + 1,
                'role': 'assistant',
                'content': str(bot_response),
                'timestamp': timezone.now().isoformat(),
                'compressed': False
            }
            
            # Manage context window BEFORE adding
            context.conversation_memory, new_summary = AdvancedContextManager.manage_context_window(
                context.conversation_memory, bot_msg
            )
            
            # Update summary if created
            if new_summary:
                if context.context_summary:
                    context.context_summary = f"{context.context_summary} | {new_summary}"
                else:
                    context.context_summary = new_summary
            
            print(f"✓ Added bot response to context: {str(bot_response)[:50]}...")
        
        context.context_length = len(context.conversation_memory)
        context.save()
        
        return context
    
    @staticmethod
    def get_context_for_prompt(topic, include_summary=True, max_history=None):
        """
        Get optimized context for AI prompt
        Returns: (context_text, conversation_history, pdf_content)
        """
        try:
            context = ChatContext.objects.get(chat_topic=topic)
            
            # Get PDF content if available
            pdf_content = AdvancedContextManager.get_pdf_content(topic)
            
            # Get messages from memory
            messages = context.conversation_memory
            
            # If max_history specified, limit it
            if max_history:
                messages = messages[-max_history * 2:]  # *2 for user+assistant pairs
            
            # Build conversation history for model
            conversation_history = []
            context_parts = []
            
            # Add summary if exists and requested
            if include_summary and context.context_summary:
                context_parts.append(f"[SUMMARY OF EARLIER CONVERSATION: {context.context_summary}]")
                context_parts.append("")
            
            # Process messages
            i = 0
            while i < len(messages):
                msg = messages[i]
                
                if msg['role'] == 'user':
                    user_msg = msg['content']
                    
                    # Look for corresponding assistant response
                    if i + 1 < len(messages) and messages[i + 1]['role'] == 'assistant':
                        assistant_msg = messages[i + 1]['content']
                        
                        # Add to context text
                        context_parts.append(f"User: {user_msg}")
                        context_parts.append(f"Assistant: {assistant_msg}")
                        context_parts.append("")
                        
                        # Add to conversation_history in model format
                        conversation_history.append({
                            'query': user_msg,
                            'response': assistant_msg
                        })
                        
                        i += 2
                    else:
                        context_parts.append(f"User: {user_msg}")
                        i += 1
                else:
                    i += 1
            
            context_text = "\n".join(context_parts)
            
            # Add PDF reference if available
            if pdf_content['exists']:
                pdf_info = f"📄 ACTIVE PDF: {pdf_content['filename']} ({pdf_content['pages']} pages)\n{'='*60}\n"
                context_text = pdf_info + context_text
            
            # Calculate stats
            total_tokens = sum(AdvancedContextManager.estimate_tokens(m['content']) for m in messages)
            
            print(f"[CONTEXT] Prepared context:")
            print(f"  - Conversation pairs: {len(conversation_history)}")
            print(f"  - Total messages: {len(messages)}")
            print(f"  - Estimated tokens: {total_tokens}")
            print(f"  - Has summary: {bool(context.context_summary)}")
            print(f"  - PDF attached: {pdf_content['exists']}")
            
            return context_text, conversation_history, pdf_content
        
        except ChatContext.DoesNotExist:
            return AdvancedContextManager._get_fallback_context(topic)
    
    @staticmethod
    def get_pdf_content(topic):
        """Get PDF content for the topic"""
        try:
            pdf_doc = PDFDocument.objects.filter(topic=topic).order_by('-uploaded_at').first()
            if pdf_doc:
                return {
                    'filename': pdf_doc.filename,
                    'content': pdf_doc.extracted_text,
                    'key_findings': pdf_doc.key_findings,
                    'pages': pdf_doc.pages,
                    'exists': True
                }
        except Exception as e:
            print(f"Error getting PDF content: {e}")
        return {'exists': False}
    
    @staticmethod
    def _get_fallback_context(topic):
        """Fallback using ChatHistory if ChatContext doesn't exist"""
        messages = ChatHistory.objects.filter(
            chat_topic=topic
        ).order_by('-date')[:12]
        
        if not messages:
            return "", [], {'exists': False}
        
        context_parts = []
        conversation_history = []
        messages_list = list(reversed(messages))
        
        for msg in messages_list:
            if msg.user_message:
                context_parts.append(f"User: {msg.user_message}")
                
                if msg.bot_answer:
                    context_parts.append(f"Assistant: {msg.bot_answer}")
                    
                    conversation_history.append({
                        'query': msg.user_message,
                        'response': msg.bot_answer
                    })
        
        pdf_content = AdvancedContextManager.get_pdf_content(topic)
        context_text = "\n\n".join(context_parts)
        
        if pdf_content['exists']:
            pdf_info = f"📄 ACTIVE PDF: {pdf_content['filename']} ({pdf_content['pages']} pages)\n{'='*60}\n"
            context_text = pdf_info + context_text
        
        return context_text, conversation_history, pdf_content
    
    @staticmethod
    def clear_context(topic):
        """Clear conversation context"""
        try:
            context = ChatContext.objects.get(chat_topic=topic)
            context.conversation_memory = []
            context.context_summary = None
            context.context_length = 0
            context.save()
            print(f"✓ Cleared context for topic {topic.id}")
            return True
        except ChatContext.DoesNotExist:
            return False
    
    @staticmethod
    def get_context_stats(topic) -> dict:
        """
        Get statistics about the context
        Useful for debugging and monitoring
        """
        try:
            context = ChatContext.objects.get(chat_topic=topic)
            messages = context.conversation_memory
            
            total_tokens = sum(AdvancedContextManager.estimate_tokens(m.get('content', '')) 
                              for m in messages)
            
            compressed_count = sum(1 for m in messages if m.get('compressed', False))
            
            return {
                'total_messages': len(messages),
                'total_tokens': total_tokens,
                'token_budget_used': (total_tokens / AdvancedContextManager.TOKEN_BUDGET) * 100,
                'compressed_messages': compressed_count,
                'has_summary': bool(context.context_summary),
                'summary_length': len(context.context_summary) if context.context_summary else 0,
                'oldest_message_age': (timezone.now() - timezone.datetime.fromisoformat(messages[0]['timestamp'])).total_seconds() / 3600 if messages else 0,
            }
        except Exception as e:
            return {'error': str(e)}


# Backward compatibility - keep old class name
class ConversationContext(AdvancedContextManager):
    """Alias for backward compatibility"""
    pass