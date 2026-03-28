from django.contrib import admin
from .models import user_table, ChatTopic, ChatHistory, feedback, complaint, userotp_table, ChatContext, PDFDocument, CyberData

# Register your models here.
admin.site.register(user_table)
admin.site.register(ChatTopic)
admin.site.register(ChatHistory)
admin.site.register(feedback)
admin.site.register(complaint)
admin.site.register(userotp_table)
admin.site.register(ChatContext)
admin.site.register(PDFDocument)
admin.site.register(CyberData)
