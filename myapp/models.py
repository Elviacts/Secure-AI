from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()
# Create your models here.
class user_table(models.Model):
    Fname = models.CharField(max_length=100)
    Uname = models.CharField(max_length=100)
    Email = models.EmailField()
    Phone = models.CharField(max_length=20)
    photo = models.CharField(max_length=200)
    Status = models.CharField(max_length=50)
    LOGIN = models.OneToOneField(User,on_delete=models.CASCADE)
    
    # Inappropriate content tracking
    violation_count = models.IntegerField(default=0)
    last_violation_date = models.DateTimeField(null=True, blank=True)

class ChatTopic(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, default="New Chat")
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

class ChatHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    user_message = models.TextField(blank=True, null=True)
    bot_answer = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='chat_files/', blank=True, null=True)
    file_type = models.CharField(max_length=300, blank=True, null=True)
    date = models.CharField(max_length=100)
    chat_topic = models.ForeignKey(ChatTopic, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        ordering = ['date']


class feedback(models.Model):
    star = models.CharField(max_length=50)
    helpness = models.CharField(max_length=50)
    information = models.CharField(max_length=50)
    Subject = models.CharField(max_length=100)
    comments = models.CharField(max_length=200)
    User = models.ForeignKey(user_table,on_delete=models.CASCADE)


class complaint(models.Model):
    USER = models.ForeignKey(user_table,on_delete=models.CASCADE)
    Complaint = models.CharField(max_length=300)
    Date = models.DateTimeField()
    Reply = models.CharField(max_length=200)


class userotp_table(models.Model):
    Date = models.DateTimeField()
    otp = models.CharField(max_length=50)
    email = models.CharField(max_length=200)
    status = models.CharField(max_length=100)


class ChatContext(models.Model):
    """
    NEW TABLE: Dedicated context manager for continuous conversations
    This table stores conversation context separately without changing ChatHistory
    """
    chat_topic = models.OneToOneField(
        'ChatTopic',  # Reference your existing ChatTopic
        on_delete=models.CASCADE,
        related_name='context'
    )

    # Store conversation as JSON for easy retrieval
    conversation_memory = models.JSONField(default=list)

    # Store context summary for long chats
    context_summary = models.TextField(blank=True, null=True)

    # Metadata
    last_updated = models.DateTimeField(auto_now=True)
    context_length = models.IntegerField(default=0)
    context_version = models.IntegerField(default=1)

    class Meta:
        ordering = ['-last_updated']
        verbose_name_plural = "Chat Contexts"

    def __str__(self):
        return f"Context for {self.chat_topic.title}"

    def add_message(self, role, content, message_type="text"):
        """Add a message to conversation memory"""
        message = {
            'id': len(self.conversation_memory) + 1,
            'role': role,  # 'user' or 'assistant'
            'content': str(content),
            'type': message_type,
            'timestamp': timezone.now().isoformat()
        }

        self.conversation_memory.append(message)
        self.context_length = len(self.conversation_memory)

        # Keep only last 20 messages in memory (configurable)
        if self.context_length > 20:
            self.conversation_memory = self.conversation_memory[-20:]
            self.context_length = 20

        self.save()

    def get_recent_messages(self, count=6):
        """Get recent messages for context"""
        return self.conversation_memory[-count:] if self.conversation_memory else []

    def get_formatted_context(self, max_messages=6):
        """Format context for AI prompt"""
        messages = self.get_recent_messages(max_messages)

        formatted = []
        for msg in messages:
            role_display = "User" if msg['role'] == 'user' else "Assistant"
            formatted.append(f"{role_display}: {msg['content']}")

        return "\n".join(formatted)

    def get_conversation_history(self, max_exchanges=3):
        """Get history in format expected by model_run.ask()"""
        messages = self.get_recent_messages(max_exchanges * 2)

        history = []
        for i in range(0, len(messages), 2):
            if i + 1 < len(messages):
                history.append({
                    'query': messages[i]['content'],
                    'response': messages[i + 1]['content']
                })

        return history

class PDFDocument(models.Model):
    topic = models.ForeignKey(ChatTopic, on_delete=models.CASCADE, related_name='pdf_documents')
    filename = models.CharField(max_length=255)
    extracted_text = models.TextField()  # Full extracted text
    pages = models.IntegerField()
    key_findings = models.JSONField(default=list, blank=True)  # Llama-generated findings
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.filename} ({self.pages} pages)"

class CyberData(models.Model):
    question = models.TextField()
    answer = models.TextField()
    category = models.CharField(max_length=100, blank=True, null=True)
    is_good = models.BooleanField(default=False)  # sir will mark good ones
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question[:70]

    class Meta:
        db_table = 'cyberdata'  # matches your table name
        verbose_name = "Cybersecurity Q&A"
        verbose_name_plural = "Cybersecurity Q&A"

