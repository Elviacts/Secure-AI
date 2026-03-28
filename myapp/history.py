# ========================================
# FILE 1: myapp/utils/history.py - FIXED VERSION
# ========================================

from django.utils import timezone
from myapp.models import ChatHistory, ChatTopic
from myapp.context_manager import ConversationContext


def save_message(user, user_message=None, bot_answer=None, file=None, file_type=None, topic=None,
                 extract_pdf_text=True):
    """
    Enhanced to handle PDF extraction automatically
    """
    # If it's a PDF file, extract text and append to bot_answer
    if file and file_type == 'application/pdf' and extract_pdf_text:
        try:
            from .pdf_handler import SimplePDFHandler
            pdf_text, page_count, _ = SimplePDFHandler.extract_text_from_pdf(file)
            summary = SimplePDFHandler.extract_key_info(pdf_text, 300)

            # Add PDF info to bot_answer
            if bot_answer:
                bot_answer += f"\n\n[PDF extracted: {page_count} pages, {len(pdf_text)} characters]\n"
                bot_answer += f"[PDF_CONTENT_START]\n{summary}\n[PDF_CONTENT_END]"
            else:
                bot_answer = f"PDF processed: {page_count} pages\n\n[PDF_CONTENT_START]\n{summary}\n[PDF_CONTENT_END]"

        except Exception as e:
            print(f"PDF extraction failed: {e}")

    # Create separate records for user and bot messages (no duplication)
    if user_message:
        ChatHistory.objects.create(
            user=user,
            user_message=user_message,
            bot_answer=None,  # Explicitly set to None for user messages
            file=file,
            file_type=file_type,
            date=timezone.now(),
            chat_topic=topic
        )

    if bot_answer:
        ChatHistory.objects.create(
            user=user,
            user_message=None,  # Explicitly set to None for bot messages
            bot_answer=bot_answer,
            file=file,
            file_type=file_type,
            date=timezone.now(),
            chat_topic=topic
        )

    # Return the last created message (for compatibility)
    chat_message = ChatHistory.objects.filter(
        user=user,
        chat_topic=topic
    ).order_by('-date').first()

    # Auto-update context if topic exists
    if topic:
        if user_message:
            ConversationContext.update_context(topic, user_message=user_message)
        if bot_answer:
            # Don't include PDF content in context (too large)
            clean_bot_answer = bot_answer.split('[PDF_CONTENT_START]')[
                0] if '[PDF_CONTENT_START]' in bot_answer else bot_answer
            ConversationContext.update_context(topic, bot_response=clean_bot_answer)

    print(f"✓ Saved message to topic {topic.id if topic else 'None'}")
    return chat_message


def get_chat_context(topic, max_messages=10):
    """
    Enhanced version that uses new context system
    """
    # Try to use new context system first
    context_text, _ = ConversationContext.get_context_for_prompt(topic)
    if context_text:
        return context_text

    # Fallback to original method
    messages = ChatHistory.objects.filter(chat_topic=topic).order_by('-date')[:max_messages]
    context_parts = []

    for msg in reversed(messages):  # Chronological order
        if msg.user_message:
            context_parts.append(f"User: {msg.user_message}")
        if msg.bot_answer:
            context_parts.append(f"Bot: {msg.bot_answer}")
        if msg.file:
            context_parts.append(f"[File: {msg.file_type}] {msg.file.url}")

    return "\n".join(context_parts)


# ========================================
# FILE 2: myapp/utils/context_manager.py - FIXED VERSION
# ========================================

from django.utils import timezone
from myapp.models import ChatContext, ChatTopic, ChatHistory


class ConversationContext:
    """
    Manages conversation context using the ChatContext table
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
    def update_context(topic, user_message=None, bot_response=None):
        """
        Update context with new messages
        This should be called AFTER saving to ChatHistory
        """
        context = ConversationContext.get_or_create_context(topic)

        if user_message:
            context.add_message('user', user_message)
            print(f"✓ Added user message to context: {user_message[:50]}...")

        if bot_response:
            context.add_message('assistant', bot_response)
            print(f"✓ Added bot response to context: {bot_response[:50]}...")

        return context

    @staticmethod
    def get_context_for_prompt(topic, include_summary=False):
        """
        Get formatted context for AI prompt
        Returns: (context_text, conversation_history)
        """
        try:
            context = ChatContext.objects.get(chat_topic=topic)

            # Get recent messages formatted for prompt
            context_text = context.get_formatted_context(max_messages=6)

            # Get history in model format
            conversation_history = context.get_conversation_history(max_exchanges=3)

            # Add summary if requested and available
            if include_summary and context.context_summary:
                context_text = f"Conversation Summary: {context.context_summary}\n\nRecent Messages:\n{context_text}"

            return context_text, conversation_history

        except ChatContext.DoesNotExist:
            # Fallback to ChatHistory if no context exists yet
            return ConversationContext._get_fallback_context(topic)

    @staticmethod
    def _get_fallback_context(topic):
        """Fallback using ChatHistory if ChatContext doesn't exist"""
        messages = ChatHistory.objects.filter(
            chat_topic=topic
        ).order_by('-date')[:6]

        if not messages:
            return "", []

        # Format for prompt
        context_parts = []
        for msg in reversed(messages):  # Chronological order
            if msg.user_message:
                context_parts.append(f"User: {msg.user_message}")
            if msg.bot_answer:
                context_parts.append(f"Assistant: {msg.bot_answer}")

        # Create conversation_history format
        conversation_history = []
        messages_list = list(reversed(messages))

        for i in range(0, len(messages_list)):
            msg = messages_list[i]
            if msg.user_message and msg.bot_answer:
                conversation_history.append({
                    'query': msg.user_message,
                    'response': msg.bot_answer
                })

        return "\n".join(context_parts), conversation_history

    @staticmethod
    def summarize_conversation(topic):
        """
        Create a summary of long conversations
        This can be called when context gets too long
        """
        context = ConversationContext.get_or_create_context(topic)

        if context.context_length > 10:
            # Get recent messages for summary
            recent_messages = context.get_recent_messages(4)
            summary_parts = []

            for msg in recent_messages:
                if msg['role'] == 'user':
                    summary_parts.append(msg['content'][:100])

            if summary_parts:
                context.context_summary = " | ".join(summary_parts)[:300]
                context.save()
                print(f"✓ Created summary for topic {topic.id}")

        return context.context_summary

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