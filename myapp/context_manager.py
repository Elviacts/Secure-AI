# context_manager.py - FIXED VERSION
# Simplified and cleaner context management

from django.utils import timezone
from myapp.models import ChatContext, ChatTopic, ChatHistory, PDFDocument
import json


class ConversationContext:
    """
    Manages conversation context for chat topics
    """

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
    def update_context(topic, user_message=None, bot_response=None):
        """
        Update context with new messages
        This should be called AFTER saving to ChatHistory
        """
        context = ConversationContext.get_or_create_context(topic)

        # Ensure conversation_memory is initialized as a list
        if not isinstance(context.conversation_memory, list):
            context.conversation_memory = []

        if user_message:
            context.add_message('user', str(user_message))
            print(f"✓ Added user message to context")

        if bot_response:
            context.add_message('assistant', str(bot_response))
            print(f"✓ Added bot response to context")

        # Save context after updating
        context.save()
        return context

    @staticmethod
    def get_context_for_prompt(topic, include_summary=False, max_history=6):
        """
        Get context for AI prompt
        
        Returns: (context_text, conversation_history, pdf_content)
        - context_text: Human-readable string of conversation
        - conversation_history: List of {'query': '...', 'response': '...'} dicts for model
        - pdf_content: Dict with PDF info
        """
        try:
            context = ChatContext.objects.get(chat_topic=topic)
            
            # Get PDF content if available
            pdf_content = ConversationContext.get_pdf_content(topic)
            
            # Get recent messages from ChatContext
            recent_messages = context.get_recent_messages(count=max_history * 2)
            
            # Build conversation_history for model (in format it expects)
            conversation_history = []
            context_parts = []
            
            i = 0
            while i < len(recent_messages):
                msg = recent_messages[i]
                
                if msg['role'] == 'user':
                    user_msg = msg['content']
                    
                    # Look for corresponding assistant response
                    if i + 1 < len(recent_messages) and recent_messages[i + 1]['role'] == 'assistant':
                        assistant_msg = recent_messages[i + 1]['content']
                        
                        # Add to conversation_history (format for model)
                        conversation_history.append({
                            'query': user_msg,
                            'response': assistant_msg
                        })
                        
                        # Add to context text (for humans/debugging)
                        context_parts.append(f"User: {user_msg}")
                        context_parts.append(f"Assistant: {assistant_msg}")
                        
                        i += 2
                    else:
                        # User message without response
                        context_parts.append(f"User: {user_msg}")
                        i += 1
                else:
                    i += 1
            
            context_text = "\n\n".join(context_parts)
            
            # Add PDF info to context text if available (for debugging)
            if pdf_content['exists']:
                pdf_info = f"\n\n📄 PDF: {pdf_content['filename']} ({pdf_content['pages']} pages)\n"
                context_text = pdf_info + context_text
            
            print(f"[Context] Retrieved {len(conversation_history)} conversation pairs, PDF: {pdf_content['exists']}")
            
            return context_text, conversation_history, pdf_content

        except ChatContext.DoesNotExist:
            # Fallback: Try to get from ChatHistory directly
            print("[Context] No ChatContext found, using fallback")
            return ConversationContext._get_fallback_context(topic)

    @staticmethod
    def _get_fallback_context(topic):
        """Fallback using ChatHistory if ChatContext doesn't exist yet"""
        messages = ChatHistory.objects.filter(
            chat_topic=topic
        ).order_by('-date')[:8]

        if not messages:
            return "", [], {'exists': False}

        context_parts = []
        conversation_history = []
        messages_list = list(reversed(messages))

        for msg in messages_list:
            if msg.user_message and msg.bot_answer:
                # Add to conversation history
                conversation_history.append({
                    'query': msg.user_message,
                    'response': msg.bot_answer
                })
                
                # Add to context text
                context_parts.append(f"User: {msg.user_message}")
                context_parts.append(f"Assistant: {msg.bot_answer}")

        # Get PDF content
        pdf_content = ConversationContext.get_pdf_content(topic)
        
        context_text = "\n\n".join(context_parts)
        
        if pdf_content['exists']:
            pdf_info = f"\n\n📄 PDF: {pdf_content['filename']} ({pdf_content['pages']} pages)\n"
            context_text = pdf_info + context_text

        print(f"[Fallback] Retrieved {len(conversation_history)} conversation pairs, PDF: {pdf_content['exists']}")
        
        return context_text, conversation_history, pdf_content

    @staticmethod
    def clear_context(topic):
        """Clear conversation context (start fresh)"""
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
    def get_context_stats(topic):
        """Get statistics about the context"""
        try:
            context = ChatContext.objects.get(chat_topic=topic)
            pdf_content = ConversationContext.get_pdf_content(topic)
            
            return {
                'message_count': context.context_length,
                'has_summary': bool(context.context_summary),
                'has_pdf': pdf_content['exists'],
                'pdf_filename': pdf_content.get('filename', None) if pdf_content['exists'] else None,
                'last_updated': context.last_updated.isoformat() if context.last_updated else None
            }
        except ChatContext.DoesNotExist:
            return {
                'message_count': 0,
                'has_summary': False,
                'has_pdf': False,
                'pdf_filename': None,
                'last_updated': None
            }