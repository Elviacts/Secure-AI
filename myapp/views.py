import json
import random
from datetime import datetime
from django.utils import timezone
import re

import pdfplumber
import pytz
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import Group, User
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import FileSystemStorage, default_storage
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
from django.http import JsonResponse, StreamingHttpResponse  # ADDED StreamingHttpResponse

from .pdf_processor import process_pdf_query

# ADDED: Import security decorators for cache protection
from myapp.security_decorators import require_login_and_no_cache, require_admin_and_no_cache, no_cache

# Context and AI imports
from myapp.advanced_context_manager import AdvancedContextManager as ConversationContext
from myapp.model_run import ai, get_ai_response

# ===== NEW: Session-based Context Tracking with Follow-Up Questions =====
from myapp.session_context_classifier import (
    initialize_session_context,
    update_session_context,
    check_needs_followup,
    get_context_for_prompt as get_session_context_for_prompt,
    clear_session_context
)

# Feature and processing imports
from myapp.Extraction import getResult
from myapp.feature_extraction import generate_data_set
from myapp.history import save_message, get_chat_context
from myapp.inappropriate_content import check_and_report_inappropriate_content
from myapp.pdf_handler import logger
import os

# Model imports - ADDED missing models
from myapp.models import (
    user_table, 
    complaint, 
    userotp_table, 
    feedback,
    ChatTopic,      # ADDED
    ChatHistory,    # ADDED
    ChatContext,    # ADDED
    PDFDocument     # ADDED
)

from Secure_AI import settings

# ===== COMMAND HANDLER =====
def handle_command(command_input):
    """
    Handle preset commands like /help, /commands, /about, etc.
    Returns (is_command, response_text) tuple
    """
    command_input = command_input.strip().lower()
    
    COMMAND_RESPONSES = {
        '/help': """📚 **HELP & COMMANDS GUIDE** 📚

Available commands:
• **/help** - Shows this help message
• **/commands** - List all available commands
• **/about** - Information about this AI assistant
• **/credits** - Developer and model training credits
• **/clear** - Clear current conversation context

💡 **How to use the chatbot:**
1. Ask cybersecurity questions about penetration testing, vulnerability assessment, networks, etc.
2. Upload PDF documents for analysis (technical papers, security reports)
3. Request scripts, commands, or technical code examples
4. Use follow-up questions to refine complex topics

🎯 **Command Format:**
- Start any command with a forward slash (/)
- Example: /help, /commands, /about

⚙️ **Tips:**
• For complex topics, ask follow-up questions to get more detailed responses
• Provide context when asking about specific scenarios
• Upload relevant PDFs for document-based analysis
• Use "fast" or "detailed" mode for faster or comprehensive responses

Need help with something specific? Just ask! 🚀""",

        '/commands': """⚡ **AVAILABLE COMMANDS** ⚡

/help
└─ Display this help message with commands guide

/commands
└─ Show list of all available commands

/about
└─ Information about the AI assistant and capabilities

/credits
└─ Developer and model training credits

/clear
└─ Clear the current conversation context and start fresh

📝 **Regular Chat:**
• Just type your question normally without commands
• Ask about cybersecurity, penetration testing, vulnerability assessment, network security, etc.
• Request code, scripts, or technical commands
• Upload and discuss PDF documents

💬 **Example Queries:**
• "How do I perform a port scan?"
• "Explain SQL injection vulnerabilities"
• "Give me a Python script for..."
• "Analyze this PDF document"

Type a command or ask a question! 🎯""",

        '/about': """🤖 **ABOUT THIS AI ASSISTANT** 🤖

**Model Information:**
🧠 **Base Model:** Meta Llama 3.1 (70B Instruct)
⚙️ **Fine-tuning:** LoRA (Low-Rank Adaptation)
📦 **Quantization:** 4-bit NF4 with BFloat16 compute
🔧 **Framework:** Transformers + BitsAndBytes + PyTorch

**Purpose:**
This is an advanced cybersecurity AI assistant designed for:
✓ Educational cybersecurity training
✓ Technical vulnerability assessment guidance
✓ Penetration testing support
✓ Network security analysis
✓ PDF document analysis and review
✓ Code and script generation

**Capabilities:**
• Provide technical commands and scripts
• Explain cybersecurity concepts deeply
• Analyze uploaded security documents (PDFs)
• Generate exploitation demonstrations
• Answer security-related follow-up questions
• Context-aware responses based on conversation history

**Safety & Ethics:**
⚠️ This tool is for AUTHORIZED EDUCATIONAL USE ONLY
• Always follow laws and regulations in your jurisdiction
• Only test systems you have permission to test
• Use knowledge responsibly and ethically
• Report vulnerabilities through proper channels

**Modes:**
• Fast Mode: Quick answers and basic information
• Detailed Mode: Comprehensive explanations with examples

👤 **Developer:** Elvis David Fenny
📌 **See /credits for technical details**

Type /help for command guide or /credits for more info! 🔐""",

        '/credits': """👨‍🔬 **DEVELOPER & MODEL TRAINING CREDITS** 👨‍🔬

**Lead Developer & Model Trainer:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📛 **Elvis David Fenny**
• AI/ML Engineer & Cybersecurity Specialist
• Llama 3.1 LoRA Model Fine-tuning
• Advanced Context Management System Design
• Session-based Context Classification
• PDF Processing & Document Analysis Integration

**Model Training Details:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🏗️ **Architecture:**
  • Base: Meta Llama 3.1 8B Instruct
  • LoRA Rank: 16 (Low-rank adaptation layers)
  • LoRA Alpha: 32 (Scaling factor)

⚡ **Optimization Settings:**
  • Quantization Type: 4-bit NF4 (Normal Float 4)
  • Compute Precision: BFloat16
  • Double Quantization: Enabled
  • CPU Offload: Disabled (Pure GPU inference)

💾 **Hardware & Performance:**
  • Target GPU: NVIDIA RTX 3050 (6GB VRAM)
  • Memory Strategy: Ultra-aggressive caching
  • Inference Mode: CUDA with mixed precision (AMP)
  • Max Context: 3072 tokens
  • Generation: Up to 1024+ new tokens

🔌 **Technical Stack:**
  • Framework: PyTorch + Transformers
  • Quantization: BitsAndBytes
  • Serving: Django REST + Streaming HTTP
  • Database: SQLite with advanced context management
  • PDF Processing: PDFPlumber + Custom extraction

**Key Innovations:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✨ Advanced conversation context auto-compression
✨ Session-based context classification & follow-up logic
✨ Real-time streaming responses with token-level updates
✨ Intelligent PDF document analysis
✨ Multi-mode (Fast/Detailed) response generation
✨ Inappropriate content detection & safety filtering

**Security & Training:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔐 Cybersecurity-focused model fine-tuning
📚 Educational vulnerability assessment training
⚠️  Responsible disclosure & ethical use emphasis
🛡️  Anti-jailbreak context management

**Special Thanks:**
Meta AI for Llama 3.1 | BitsAndBytes & Hugging Face Teams

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
For technical inquiries or collaboration: Contact Elvis David Fenny
Model Version: 1.0 (February 2026) 🚀""",

        '/clear': """🔄 **CONTEXT CLEARED** 🔄

Your conversation context has been cleared. Starting fresh!

All previous messages and context from this session have been removed.
This gives the AI a clean slate for your next question.

Ready to help with new questions! Just ask away. 🚀"""
    }
    
    if command_input in COMMAND_RESPONSES:
        return True, COMMAND_RESPONSES[command_input]
    
    return False, None

@login_required
def user_home(request):
    # SECURITY: User home requires authentication
    if not request.user.is_authenticated:
        return redirect('/myapp/login/')
    
    a = user_table.objects.get(LOGIN=request.user)

    # Get topics and convert to local timezone
    topics = ChatTopic.objects.filter(user=request.user, is_active=True).order_by('-created_at')

    # Convert timezone to IST
    local_tz = pytz.timezone('Asia/Kolkata')
    for topic in topics:
        topic.created_at = topic.created_at.astimezone(local_tz)

    # Check for topic_id in URL parameters for chat persistence
    topic_id_from_url = request.GET.get('topic_id')
    context = {'data': a, 'user': a, 'topics': topics}

    if topic_id_from_url:
        try:
            # Validate that the topic belongs to the current user
            topic = ChatTopic.objects.get(id=topic_id_from_url, user=request.user, is_active=True)
            context['initial_topic_id'] = topic_id_from_url
            context['initial_topic_title'] = topic.title
            print(f"URL contains valid topic ID: {topic_id_from_url} - {topic.title}")
        except (ChatTopic.DoesNotExist, ValueError):
            # Invalid topic ID, ignore it
            print(f"Invalid topic ID in URL: {topic_id_from_url}")

    return render(request, 'chatbot.html', context)



def reset_password(request):
    return render(request,'reset_password.html')

def login_get(request):
    return render(request, 'login.html')

def forgotpasss(request):
    return  render(request,'user/forgotpass.html')

def signup_get(request):
    return render(request, 'signup.html')

@login_required
def feedback_get(request):
    return render(request, 'user/feedback.html')

def feedbackview_admin(request):
    data = feedback.objects.all()
    
    # Calculate statistics
    total_feedback = data.count()
    
    # Calculate average rating
    total_stars = 0
    for item in data:
        try:
            total_stars += int(item.star)
        except (ValueError, TypeError):
            pass  # Skip invalid star values
    
    average_rating = round(total_stars / total_feedback, 1) if total_feedback > 0 else 0
    
    context = {
        'data': data,
        'total_feedback': total_feedback,
        'average_rating': average_rating,
    }
    
    return render(request,'admin/feedbackview_admin.html', context)

@login_required
def changepass_user(request):
    a = user_table.objects.get(LOGIN=request.user)
    return render(request, 'user/changepass_user.html',{'data':a})

@login_required
def complaint_send(request):
    a = user_table.objects.get(LOGIN=request.user)
    return render(request, 'user/complaint_send.html',{'data':a})

def complaint_reply(request,id):
    request.session['id'] = id
    complaint_obj = complaint.objects.get(id=id)
    return render(request, 'admin/complaint_reply.html', {'complaint': complaint_obj})

def changepass_admin(request):
    return render(request,'admin/changepass_admin.html')

def verify_user(request):
    data = user_table.objects.all()
    return render(request, 'admin/verify_user.html', {'data': data})

@login_required
def phishing_link(request):
    a = user_table.objects.get(LOGIN=request.user)
    return render(request,'user/Phishing_user.html',{'user':a})

def admin_page(request):
    # SECURITY: Admin page requires authentication and admin permission
    if not request.user.is_authenticated:
        return redirect('/myapp/login/')
    
    if not request.user.groups.filter(name='Admin').exists():
        return redirect('/myapp/login/')
    
    # User statistics
    user = user_table.objects.all()
    userc = user.count()
    request.session['userc'] = userc
    
    # Chat statistics
    total_chats = ChatTopic.objects.count()
    total_messages = ChatHistory.objects.count()
    
    # Feedback statistics
    total_feedback = feedback.objects.count()
    avg_rating = feedback.objects.aggregate(avg_star=models.Avg('star'))['avg_star'] or 0
    
    # Complaint statistics
    total_complaints = complaint.objects.count()
    pending_complaints = complaint.objects.filter(Reply='').count()
    
    # API Usage statistics (estimated from ChatHistory)
    total_api_calls = total_messages  # Each message likely involves an API call
    
    # Calculate total tokens and average message length from ChatHistory
    messages = ChatHistory.objects.all()
    total_chars = 0
    message_count = 0
    
    for message in messages:
        user_len = len(message.user_message or '')
        bot_len = len(message.bot_answer or '')
        total_chars += user_len + bot_len
        message_count += 1
    
    # Rough token estimation: ~4 characters per token for English text
    total_tokens = total_chars // 4 if total_chars > 0 else 0
    
    # Average message length
    avg_message_length = total_chars / message_count if message_count > 0 else 0
    
    # Recent messages (last 10)
    recent_messages = ChatHistory.objects.select_related('user', 'chat_topic').order_by('-id')[:10]
    
    # Today's message count and token calculation
    today = timezone.now().date()
    today_messages_queryset = ChatHistory.objects.filter(date__startswith=str(today))
    today_messages = today_messages_queryset.count()
    
    # Calculate today's tokens
    today_chars = 0
    for message in today_messages_queryset:
        user_len = len(message.user_message or '')
        bot_len = len(message.bot_answer or '')
        today_chars += user_len + bot_len
    
    today_tokens_est = today_chars // 4 if today_chars > 0 else 0
    
    # ChatHistory file statistics (replacing CyberData)
    messages_with_files = ChatHistory.objects.exclude(file='').count()
    total_chat_sessions = ChatHistory.objects.values('chat_topic').distinct().count()
    
    context = {
        'userc': userc,
        'total_chats': total_chats,
        'total_messages': total_messages,
        'total_feedback': total_feedback,
        'avg_rating': round(avg_rating, 1),
        'total_complaints': total_complaints,
        'pending_complaints': pending_complaints,
        'total_api_calls': total_api_calls,
        'total_tokens': total_tokens,
        'avg_message_length': round(avg_message_length, 1),
        'recent_messages': recent_messages,
        'today_messages': today_messages,
        'today_tokens': today_tokens_est,
        'messages_with_files': messages_with_files,
        'total_chat_sessions': total_chat_sessions,
    }
    
    return render(request,'admin/admin_page.html', context)


def otp_interface(request):
    # Get email from session
    email = request.session.get('signup_email', '')

    if not email:
        messages.error(request, 'Session expired. Please sign up again.')
        return redirect('/myapp/signup/')

    return render(request, 'otp_interface.html', {'email': email})


def loginpost(request):
    uname = request.POST['username']
    passwd = request.POST['password']

    # Check if username exists
    if not User.objects.filter(username=uname).exists():
        # Username doesn't exist
        return render(request, 'login.html', {'login_error': 'Invalid username'})

    # Username exists, check password
    user = authenticate(request, username=uname, password=passwd)
    if user is not None:
        if user.groups.filter(name='Admin'):
            login(request, user)
            return redirect('/myapp/admin_page/')
        elif user.groups.filter(name='Users'):
            # u = user_table.objects.get(LOGIN=user)
            # if u.Status=='Accepted':
            login(request, user)
            return redirect('/myapp/userhome/')
            # else:
            #     return render(request, 'login.html', {'login_error': 'Your account is not verified by admin'})
        else:
            return render(request, 'login.html', {'login_error': 'Invalid user'})
    else:
        # Username exists but password is wrong
        return render(request, 'login.html', {'login_error': 'Invalid password'})

def admin_change_POST(request):
    currentpassword = request.POST['old']
    newpassword = request.POST['new']
    confirmpassword = request.POST['new1']
    print(currentpassword,newpassword,confirmpassword)
    user = request.user
    if not check_password(currentpassword, user.password):
        messages.error(request,'current password is not correct...!')
        return redirect('/myapp/admin/changepass_admin/')
    if newpassword == confirmpassword:
        user.set_password(newpassword)
        user.save()
        messages.error(request,'Password changed succesfully')
        return redirect('/myapp/login/')
    else:
        messages.error(request,'Password does not match...!')
        return redirect('/myapp/admin/changepass_admin/')


def user_change_POST(request):
    currentpassword = request.POST['old']
    newpassword = request.POST['new']
    confirmpassword = request.POST['new1']
    print(currentpassword, newpassword, confirmpassword)
    user = request.user
    data = user_table.objects.get(LOGIN = user)
    email = data.Email
    if not check_password(currentpassword, user.password):
        messages.error(request, 'current password is not correct...!')
        return redirect('/myapp/changepass_user/')
    if newpassword == confirmpassword:
        user.set_password(newpassword)
        user.save()
        messages.success(request, 'Password changed succesfully')
        return redirect('/myapp/login/')
    else:
        messages.error(request, 'Password does not match...!')
        return redirect('/myapp/changepass_user/')

def signpost(request):
    if request.method == 'POST':
        Fname = request.POST['name']
        uname = request.POST['username']
        email = request.POST['email']
        phone = request.POST['phone_number']
        photo = request.FILES['photo']
        password = request.POST['password']
        cpassword = request.POST['confirm_password']

        if password != cpassword:
            return render(request, 'signup.html', {'signup_error': 'Passwords do not match'})

        if User.objects.filter(username=uname).exists():
            return render(request, 'signup.html', {'signup_error': 'Username already exists. Please choose a different username.'})

        if User.objects.filter(email=email).exists():
            return render(request, 'signup.html', {'signup_error': 'Email already registered. Please use a different email or login.'})

        fs = FileSystemStorage()
        path = fs.save(photo.name, photo)


        u = User.objects.create(
            username=uname,
            password=make_password(password),
            email=email,
        )
        group = Group.objects.get(name='Users')
        u.groups.add(group)


        us = user_table()
        us.Fname = Fname
        us.Uname = uname
        us.Email = email
        us.Phone = phone
        us.photo = path
        us.Status = "Pending"
        us.LOGIN = u
        us.save()

        send_otp_email(email)


        request.session['signup_email'] = email
        request.session.set_expiry(600)

        messages.success(request, 'OTP has been sent to your email.')
        return redirect('/myapp/otp_interface/')

    return redirect('/myapp/signup/')


def accept_user(request,id):
    acc = user_table.objects.get(id=id)
    acc.Status = 'Allow'
    acc.save()
    return redirect('/myapp/verify_user/')

def reject_user(request,id):
    acc = user_table.objects.get(id=id)
    acc.Status = 'Blocked'
    acc.save()
    return redirect('/myapp/verify_user/')


def complaint_user(request):
    if request.method == 'POST':
        com = request.POST.get('complaint', '').strip()

        if not com:
            messages.error(request, 'Complaint cannot be empty')
            return redirect('/myapp/complaint_send/')
        u = user_table.objects.get(LOGIN=request.user)
        c = complaint()
        c.Complaint = com
        c.Date = timezone.now()
        c.Reply = 'Pending'
        c.USER = u
        c.save()

        messages.success(request, 'Complaint sent successfully!')
        return redirect('/myapp/complaint_view_user/')

    return redirect('/myapp/complaint_send/')

def complaint_user_view(request):
    u = user_table.objects.get(LOGIN=request.user)
    data = complaint.objects.filter(USER=u)
    a = user_table.objects.get(LOGIN=request.user)
    return render(request, 'user/complaint_view_user.html',{'data':data,'user':a})

def complaint_view_admin(request):
    data = complaint.objects.all()
    return render(request,'admin/complaint_view_admin.html',{'data':data})

def complaint_reply_post(request):
    if 'id' not in request.session:
        messages.error(request, 'Session expired. Please select a complaint to reply.')
        return redirect('/myapp/complaint_view_admin/')

    try:
        comp = complaint.objects.get(id=request.session['id'])
    except complaint.DoesNotExist:
        messages.error(request, 'Complaint not found.')
        return redirect('/myapp/complaint_view_admin/')

    rep = request.POST['reply']
    comp.Reply = rep
    comp.save()
    messages.success(request,'Reply sent successfully!')
    return render(request, 'admin/complaint_reply.html', {'complaint': comp})


def send_otp_email(email):
    from django.utils import timezone

    userotp_table.objects.filter(email=email).delete()

    otp = random.randint(100000, 999999)

    # Store with timezone-aware datetime
    userotp_table.objects.create(
        email=email,
        otp=otp,
        Date=timezone.now()  # Use timezone-aware datetime
    )

    # Render HTML email template
    html_message = render_to_string('email/otp_verification.html', {'otp': otp})

    send_mail(
        'Your verification Code',
        f'Your verification code is {otp}',  # Plain text fallback
        settings.EMAIL_HOST_USER,
        [email],
        html_message=html_message,
        fail_silently=False
    )
    return otp

def user_otp_email(email):

    userotp_table.objects.filter(email=email).delete()


    otp = random.randint(100000, 999999)
    userotp_table.objects.create(email=email, otp=otp, Date=timezone.now())

    # Render HTML email template
    html_message = render_to_string('email/otp_verification.html', {'otp': otp})

    send_mail(
        'Your verification Code',
        f'Your verification code is {otp}',  # Plain text fallback
        settings.EMAIL_HOST_USER,
        [email],
        html_message=html_message,
        fail_silently=False
    )
    return otp

def resend_otp(request):
    if request.method == 'POST':

        email = request.session.get('signup_email')

        if email:
            try:

                send_otp_email(email)
                messages.success(request, 'New OTP has been sent to your email.')
            except Exception as e:
                messages.error(request, f'Failed to resend OTP: {str(e)}')
        else:
            messages.error(request, 'Session expired. Please try signing up again.')
            return redirect('/myapp/signup/')

    return redirect('/myapp/otp_interface/')

def send_otp_email_password_reset(email):
    userotp_table.objects.filter(email=email).delete()

    otp = random.randint(100000, 999999)
    userotp_table.objects.create(email=email, otp=otp, Date=timezone.now())

    send_mail(
        'Password Reset Verification Code',
        f'Your password reset verification code is {otp}. This code will expire in 10 minutes.',
        settings.EMAIL_HOST_USER,
        [email],
        fail_silently=False
    )
    return otp


def resend_otp_password_reset(request):
    if request.method == 'POST':
        email = request.session.get('forgotemail')

        if email:
            try:
                send_otp_email_password_reset(email)
                messages.success(request, 'New OTP has been sent to your email.')
                return JsonResponse({'success': True, 'message': 'OTP sent successfully'})
            except Exception as e:
                messages.error(request, f'Failed to resend OTP: {str(e)}')
                return JsonResponse({'success': False, 'message': str(e)})
        else:
            messages.error(request, 'Session expired. Please start the process again.')
            return JsonResponse({'success': False, 'message': 'Session expired'})

    return JsonResponse({'success': False, 'message': 'Invalid request'})


def verifyotp(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('entered_otp')
        email = request.session.get('signup_email')

        if not email:
            messages.error(request, 'Session expired. Please sign up again.')
            return redirect('/myapp/signup/')

        try:
            otp_record = userotp_table.objects.filter(email=email).order_by('-Date').first()

            if not otp_record:
                messages.error(request, 'No OTP found. Please request a new OTP.')
                return redirect('/myapp/otp_interface/')

            from django.utils import timezone

            # Get current time as timezone-aware datetime
            current_time = timezone.now()

            # otp_record.Date is already timezone-aware
            otp_time = otp_record.Date

            time_difference = current_time - otp_time

            if time_difference.total_seconds() > 3600:
                otp_record.delete()
                messages.error(request, 'OTP has expired. Please request a new OTP.')
                return redirect('/myapp/otp_interface/')

            # Rest of your original code...
            if str(otp_record.otp) == str(entered_otp):
                user_profile = user_table.objects.filter(Email=email, Status="Pending").order_by('-id').first()

                if user_profile:
                    # user_profile.Status = "Active"
                    user_profile.save()
                    userotp_table.objects.filter(email=email).delete()
                    request.session.pop('signup_email', None)
                    messages.success(request, 'Email verified successfully! You can now login.')
                    return redirect('/myapp/login/')
                else:
                    messages.error(request, 'User profile not found. Please sign up again.')
                    return redirect('/myapp/signup/')
            else:
                messages.error(request, 'Invalid OTP. Please try again.')
                return redirect('/myapp/otp_interface/')

        except Exception as e:
            messages.error(request, f'Error verifying OTP: {str(e)}')
            return redirect('/myapp/otp_interface/')


def cleanup_pending_users():
    try:

        pending_users = user_table.objects.filter(Status="Pending")

        count = 0
        for user_profile in pending_users:

            user_profile.LOGIN.delete()

            user_profile.delete()
            count += 1


        userotp_table.objects.all().delete()

        return f"Successfully cleaned {count} pending users"

    except Exception as e:
        return f"Error during cleanup: {str(e)}"

def feedbackpost(request):
    star = request.POST['rating']
    helpness = request.POST['bot_helpfulness']
    information = request.POST['info_found']
    subject = request.POST['subject']
    comments = request.POST['additional_comments']
    print(request.user)
    user = user_table.objects.get(LOGIN=request.user)

    feed = feedback()
    feed.star=star
    feed.helpness=helpness
    feed.information=information
    feed.Subject=subject
    feed.comments=comments
    feed.User=user
    feed.save()
    messages.success(request,'Feedback send')
    return redirect('/myapp/userhome/')

def logoutall(request):
    # SECURITY: Properly logout and fully clear session data
    logout(request)
    request.session.flush()  # ensure session is invalidated and removed

    # Create response with explicit cache-control headers
    response = redirect('/myapp/login/')
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0, private'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    response['Cache-Control'] = 'no-cache, no-store, no-transform, max-age=0, private'

    # Remove session cookie from browser cleanly
    response.delete_cookie('sessionid')

    return response


def forgotpass(request):
    if request.method == 'POST':
        email = request.POST['user_identifier']
        print(f"Email received: {email}")

        # try:
        user_exists = user_table.objects.filter(Email=email).exists()
        if user_exists:
            send_otp_email_password_reset(email)  # Use the password reset specific function
            request.session['forgotemail'] = email
            return redirect("/myapp/forgotpasss/")
        else:
            messages.error(request, 'Email does not exist in our system.')
            return redirect("/myapp/login/")
        # except Exception as e:
        #     messages.error(request, 'An error occurred. Please try again.')
        #     print(email)
        #     return redirect("/myapp/login/")

    return render(request, 'forgotpass.html')


def verifyotp_forgotpass(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('entered_otp')
        new_password = request.POST.get('new_password')
        confirm_new_password = request.POST.get('confirm_new_password')

        email = request.session.get('forgotemail')

        if not email:
            messages.error(request, 'Session expired. Please start the process again.')
            return redirect('/myapp/login/')

        # Validate passwords
        if new_password != confirm_new_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'user/forgotpass.html')

        if len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return render(request, 'user/forgotpass.html')

        try:
            otp_record = userotp_table.objects.filter(email=email).order_by('-Date').first()

            if not otp_record:
                messages.error(request, 'No OTP found. Please request a new OTP.')
                return render(request, 'user/forgotpass.html')

            time_difference = timezone.now() - otp_record.Date
            if time_difference.total_seconds() > 600:
                otp_record.delete()
                messages.error(request, 'OTP has expired. Please request a new OTP.')
                return render(request, 'user/forgotpass.html')

            if str(otp_record.otp) == str(entered_otp):
                # Update password
                try:
                    user = User.objects.get(email=email)
                    user.set_password(new_password)
                    user.save()

                    custom_user = user_table.objects.get(Email=email)
                    custom_user.Password = make_password(new_password)
                    custom_user.save()

                    # Clean up
                    otp_record.delete()
                    if 'forgotemail' in request.session:
                        del request.session['forgotemail']

                    messages.success(request, 'Password reset successfully! You can now login with your new password.')
                    return redirect('/myapp/login/')

                except (User.DoesNotExist, user_table.DoesNotExist):
                    messages.error(request, 'User not found in system.')
                    return render(request, 'user/forgotpass.html')
                except Exception as e:
                    messages.error(request, f'Error updating password: {str(e)}')
                    return render(request, 'user/forgotpass.html')
            else:
                messages.error(request, 'Invalid OTP. Please try again.')
                return render(request, 'user/forgotpass.html')

        except Exception as e:
            messages.error(request, f'Error verifying OTP: {str(e)}')
            return render(request, 'user/forgotpass.html')

    return redirect('/myapp/login/')


@login_required
def phishing_link_post(request):
    if request.method == 'POST':
        url = request.POST.get('url')

        try:
            # Debug: show model file presence and incoming URL
            model_path = os.path.join(os.path.dirname(__file__), 'phish_model.joblib')
            print(f"[views] phish_model path: {model_path}; exists: {os.path.exists(model_path)}")
            print(f"[views] Incoming phishing check URL: {url}")

            # Get prediction result from ML model
            prediction = getResult(url)
            print(f"[views] Raw prediction result: {prediction}")  # Debug log
            print(f"[views] Prediction type: {type(prediction)}")  # Debug log

            # Handle prediction format: ('Legitimate Url', '97.06') or ('Phishing Url', '85.23')
            if isinstance(prediction, (list, tuple)):
                prediction_label = prediction[0]
                confidence = float(prediction[1]) if len(prediction) > 1 else 0
            else:
                prediction_label = str(prediction)
                confidence = 0

            # Check if URL is safe based on ML model prediction
            is_safe = 'legitimate' in prediction_label.lower()

            print(f"[views] Prediction label: {prediction_label}")  # Debug log
            print(f"[views] Confidence: {confidence}%")  # Debug log
            print(f"[views] Is Safe: {is_safe}")  # Debug log

        except Exception as e:
            print(f"Error in prediction: {str(e)}")  # Debug log
            import traceback
            traceback.print_exc()  # Print full traceback
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'error': f'Error processing URL: {str(e)}',
                    'isSafe': False,
                    'url': url,
                    'domain': url,
                    'prediction': 'Unable to analyze',
                    'confidence': 0
                })
            return render(request, 'user/Phishing_user.html', {'user': request.user})

        # Extract domain for display
        try:
            # Extract domain from URL properly
            from urllib.parse import urlparse
            parsed_url = urlparse(url)
            domain = parsed_url.netloc or parsed_url.path.split('/')[0]
            if domain.startswith("www."):
                domain = domain.replace("www.", "")
        except:
            try:
                domain_match = re.findall(r"://([^/]+)/?", url)
                if domain_match:
                    domain = domain_match[0]
                    if domain.startswith("www."):
                        domain = domain.replace("www.", "")
                else:
                    domain = url.split('/')[2] if len(url.split('/')) > 2 else url
            except:
                domain = url

        print(f"URL: {url}")  # Debug log
        print(f"Domain extracted: {domain}")  # Debug log
        print(f"ML Prediction: {prediction_label} ({confidence}%)")  # Debug log

        # Extract feature details for UI display (informational only)
        details = {
            'hasIPAddress': 'Unknown',
            'protocol': 'Unknown',
            'urlLength': 'Unknown',
            'isShortened': 'Unknown',
            'subdomainCount': 'Unknown',
            'suspiciousIndicators': 'Unknown'
        }
        
        try:
            features = generate_data_set(url)
            
            # 1. IP Address in URL (index 0)
            if len(features) > 0 and features[0] == -1:
                details['hasIPAddress'] = 'Yes (Suspicious)'
            else:
                details['hasIPAddress'] = 'No'
            
            # 12. HTTPS Protocol (index 11)
            if len(features) > 11:
                details['protocol'] = 'HTTPS ✓' if features[11] == 1 else 'HTTP (Not Secure)'
            
            # URL Length (index 1)
            details['urlLength'] = f"{len(url)} characters"
            if len(features) > 1:
                if features[1] == -1:
                    details['urlLength'] += " (Very Long - Suspicious)"
                elif features[1] == 0:
                    details['urlLength'] += " (Long)"
            
            # 3. URL Shortening Service (index 2)
            if len(features) > 2 and features[2] == -1:
                details['isShortened'] = 'Yes (Suspicious)'
            else:
                details['isShortened'] = 'No'
            
            # 7. Multiple Subdomains (index 6)
            subdomain_count = url.count('.')
            details['subdomainCount'] = f"{subdomain_count} subdomain(s)"
            if len(features) > 6 and features[6] == -1:
                details['subdomainCount'] += " (Suspicious)"
            
            # Count suspicious features
            suspicious_count = sum(1 for f in features if f == -1)
            total_features = len(features)
            details['suspiciousIndicators'] = f"{suspicious_count} out of {total_features}"
            
        except Exception as e:
            print(f"[views] Error extracting features for display: {e}")
        
        # If AJAX request, return JSON with ML prediction + display details
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            response_data = {
                'isSafe': is_safe,
                'url': url,
                'domain': domain,
                'prediction': prediction_label,
                'confidence': confidence,
                'hasIPAddress': details['hasIPAddress'],
                'protocol': details['protocol'],
                'urlLength': details['urlLength'],
                'isShortened': details['isShortened'],
                'subdomainCount': details['subdomainCount'],
                'suspiciousIndicators': details['suspiciousIndicators']
            }
            print(f"Sending response: {response_data}")  # Debug log
            return JsonResponse(response_data)

        # Regular POST (non-AJAX fallback)
        context = {
            'user': request.user,
            'result': {
                'isSafe': is_safe,
                'url': url,
                'domain': domain,
                'prediction': prediction_label,
                'confidence': confidence,
                'hasIPAddress': details['hasIPAddress'],
                'protocol': details['protocol'],
                'urlLength': details['urlLength'],
                'isShortened': details['isShortened'],
                'subdomainCount': details['subdomainCount'],
                'suspiciousIndicators': details['suspiciousIndicators']
            }
        }
        return render(request, 'user/Phishing_user.html', context)

    return render(request, 'user/Phishing_user.html', {'user': request.user})


@login_required
def new_chat(request):
    """
    Reload to new chat page without creating a new topic
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required', 'status': 401})

    # Instead of creating a new topic, redirect to the user home page for a fresh start
    return redirect('/myapp/userhome/')

@csrf_exempt
def stop_generation(request):
    """
    Endpoint to stop ongoing AI generation
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        # Import the AI instance and call stop_generation
        from myapp.model_run import ai
        ai.stop_generation()
        return JsonResponse({'success': True, 'message': 'Generation stopped'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def model_call(request):
    """
    Main model call function for AI responses - WITH ADVANCED CONTEXT
    Requires topic_id to be provided - no automatic topic creation
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    # Check if streaming is requested
    stream = request.GET.get('stream') == 'true'

    # Get input parameters
    user_input = request.POST.get('user-input', '').strip()
    topic_id = request.POST.get('topic_id')
    mode = request.POST.get("mode", "fast").lower()
    clear_context = request.POST.get('clear_context', 'false').lower() == 'true'

    # Authentication check
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required', 'status': 401})

    # Input validation
    if not user_input or not user_input.strip():
        return JsonResponse({'error': 'No input provided', 'status': 400})

    user_input = user_input.strip()

    # ===== CHECK FOR COMMANDS (handles /help, /commands, etc.) =====
    is_command, command_response = handle_command(user_input)
    if is_command:
        return JsonResponse({
            'response': command_response,
            'is_command': True,
            'status': 200
        })

    # Check user status
    try:
        user_profile = user_table.objects.get(LOGIN=request.user)
        if user_profile.Status == 'Blocked':
            return JsonResponse({'error': 'Account blocked', 'status': 403})
    except user_table.DoesNotExist:
        pass

    # Get or create topic
    if topic_id and topic_id.isdigit():
        try:
            topic = ChatTopic.objects.get(id=topic_id, user=request.user)
        except ChatTopic.DoesNotExist:
            return JsonResponse({'error': 'Topic not found', 'status': 404})
    else:
        # Create new topic if none provided
        topic = ChatTopic.objects.create(
            user=request.user,
            title=user_input[:60] or "New Chat"
        )

    # Check inappropriate content (now with valid topic_id)
    is_inappropriate, report_created, should_block, detected_words, violation_count = check_and_report_inappropriate_content(
        request.user, user_input, topic.id
    )

    if should_block:
        return JsonResponse({
            'error': 'Account blocked due to violations',
            'blocked': True,
            'violation_count': violation_count,
            'status': 403
        }, status=403)

    if is_inappropriate:
        # Return hard-coded warning message instead of processing the request
        warning_message = "Your message contains inappropriate content. Please maintain respectful communication."

        # Always return JSON for warnings (even when streaming is requested)
        # Warnings are not streamed - they are immediate responses
        return JsonResponse({
            'response': warning_message,
            'blocked': False,
            'violation_count': violation_count,
            'warning': True
        })

    # Clear context if requested
    if clear_context:
        ConversationContext.clear_context(topic)
        clear_session_context(request.session)  # NEW: Also clear session context

    # Save user message to ChatHistory (separate record for user messages)
    ChatHistory.objects.create(
        user=request.user,
        user_message=user_input,
        bot_answer=None,  # Explicitly set to None for user messages
        date=timezone.now().isoformat(),
        chat_topic=topic
    )

    # ============================================================
    # ADVANCED CONTEXT MANAGEMENT - KEY CHANGES HERE
    # ============================================================

    try:
        # Update context with user message (this now handles auto-compression)
        ConversationContext.update_context(topic, user_message=user_input)

        # Get conversation context (now returns optimized context)
        context_text, conversation_history, pdf_content = ConversationContext.get_context_for_prompt(
            topic, include_summary=True
        )
    except Exception as context_error:
        print(f"Context management error: {context_error}")
        # Fallback to empty context if context management fails
        context_text = ""
        conversation_history = []
        pdf_content = {'exists': False}
    
    # Get the context summary (for old compressed conversations)
    try:
        context_obj = ChatContext.objects.get(chat_topic=topic)
        context_summary = context_obj.context_summary
    except ChatContext.DoesNotExist:
        context_summary = None

    # Optional: Get context stats for debugging
    context_stats = ConversationContext.get_context_stats(topic)
    print(f"[CONTEXT STATS] {context_stats}")
    
    # ============================================================
    # END ADVANCED CONTEXT MANAGEMENT
    # ============================================================

    
    # ============================================================
    # NEW: SESSION-BASED FOLLOW-UP QUESTION LOGIC
    # ============================================================
    
    # Step 1: Initialize session context if not exists
    initialize_session_context(request.session)
    
    # Step 2: Classify user message and update session schema
    print(f"[SESSION] Classifying user message...")
    updated_schema = update_session_context(request.session, user_input)
    print(f"[SESSION] Schema updated: {updated_schema}")
    
    # Step 3: Check if follow-up question is needed
    needs_followup = check_needs_followup(request.session)
    context_info = get_session_context_for_prompt(request.session)
    
    print(f"[SESSION] Needs follow-up: {needs_followup}")
    print(f"[SESSION] Context info:\n{context_info}")
    
    # Step 4: Build session context for AI
    session_context = {
        'needs_followup': needs_followup,
        'context_info': context_info,
        'schema': updated_schema
    }
    
    # ============================================================
    # END SESSION-BASED FOLLOW-UP QUESTION LOGIC
    # ============================================================

    # Determine if PDF processing is needed
    query_lower = user_input.lower()
    needs_pdf = (
        pdf_content.get('exists', False) and
        any(keyword in query_lower for keyword in [
            'pdf', 'document', 'scenario', 'explain', 'what does',
            'what is in', 'summarize', 'describe', 'tell me about'
        ])
    )

    if stream:
        # For streaming response with REAL-TIME FORMATTING
        from django.http import StreamingHttpResponse

        # Use the existing user message record created above for real-time updates
        chat_message = ChatHistory.objects.filter(
            user=request.user,
            user_message=user_input,
            chat_topic=topic
        ).order_by('-date').first()

        if not chat_message:
            # Fallback: create if not found (shouldn't happen)
            chat_message = ChatHistory.objects.create(
                user=request.user,
                user_message=user_input,
                bot_answer="",  # Will be updated in real-time
                date=timezone.now().isoformat(),
                chat_topic=topic
            )

        def generate():
            full_response = ""
            try:
                # Send topic_id FIRST so frontend can set it even if stopped early
                yield f"[TOPIC_ID:{topic.id}]".encode('utf-8')

                for token in get_ai_response(
                user_input,
                mode=mode,
                conversation_history=conversation_history,
                pdf_content=pdf_content if needs_pdf else None,
                context_summary=context_summary,
                stream=True,
                session_context=session_context  # NEW: Pass session context
            ):
                    full_response += token

                    # REAL-TIME FORMATTING: Save raw chunk to database immediately
                    # This allows frontend to apply formatting progressively
                    try:
                        # Update the ChatHistory with current raw text
                        chat_message.bot_answer = full_response
                        chat_message.save(update_fields=['bot_answer'])
                    except Exception as db_error:
                        print(f"Database update error: {db_error}")

                    yield token.encode('utf-8')

                # Send topic_id marker again at end for consistency (frontend will ignore duplicates)
                yield f"[TOPIC_ID:{topic.id}]".encode('utf-8')

            except StopIteration:
                # Send topic_id marker even if stopped
                yield f"[TOPIC_ID:{topic.id}]".encode('utf-8')
            except Exception as e:
                error_msg = f"\n\n[CRITICAL ERROR: {str(e)}. Please refresh and try again.]"
                full_response += error_msg

                # Update database with error
                try:
                    chat_message.bot_answer = full_response
                    chat_message.save(update_fields=['bot_answer'])
                except Exception as db_error:
                    print(f"Database error update: {db_error}")

                yield error_msg.encode('utf-8')
                # Send topic_id marker even on error
                yield f"[TOPIC_ID:{topic.id}]".encode('utf-8')
                return

            # Final cleanup and context update
            try:
                import re
                cleaned_response = str(full_response)
                # Remove topic_id marker from response
                cleaned_response = re.sub(r'\[TOPIC_ID:\d+\]', '', cleaned_response)
                cleaned_response = cleaned_response.replace('[CONVERSATION HISTORY]', '').replace('[CONVERSATION_HISTORY]', '')
                cleaned_response = re.sub(r'Next Q:.*$', '', cleaned_response, flags=re.MULTILINE)
                cleaned_response = re.sub(r'Don\'t send to front end.*$', '', cleaned_response, flags=re.MULTILINE | re.IGNORECASE)
                cleaned_response = re.sub(r'Front-end display.*$', '', cleaned_response, flags=re.MULTILINE | re.IGNORECASE)
                cleaned_response = re.sub(r'\[.*?\]', '', cleaned_response)
                cleaned_response = re.sub(r'<.*?>', '', cleaned_response)
                cleaned_response = cleaned_response.strip()

                if not cleaned_response:
                    cleaned_response = "[No response generated]"

                # Create separate record for bot response (cleaned)
                ChatHistory.objects.create(
                    user=request.user,
                    user_message=None,  # Explicitly set to None for bot messages
                    bot_answer=cleaned_response,
                    date=timezone.now().isoformat(),
                    chat_topic=topic
                )

                # Update the streaming record with the final cleaned response
                chat_message.bot_answer = cleaned_response
                chat_message.save(update_fields=['bot_answer'])

                # Update context with bot response (auto-compression handled)
                ConversationContext.update_context(topic, bot_response=cleaned_response)

            except Exception as cleanup_error:
                print(f"Cleanup error: {cleanup_error}")

        return StreamingHttpResponse(generate(), content_type='text/plain; charset=utf-8')
    
    else:
        # Generate response using AI with ADVANCED CONTEXT and FOLLOW-UP LOGIC
        response = get_ai_response(
        user_input,
        mode=mode,
        conversation_history=conversation_history,
        pdf_content=pdf_content if needs_pdf else None,
        context_summary=context_summary,
        session_context=session_context  # NEW: Pass session context
    )

        # Debug: Log raw response
        print(f"DEBUG: Raw AI response: '{response}'")

        # ===== BACKUP FOLLOW-UP QUESTION ADDITION =====
        # If session context indicates follow-up is needed but not present in response, add it
        if session_context and session_context.get('needs_followup', False):
            if 'FOLLOW-UP QUESTION' not in response.upper():
                print(f"[BACKUP] Adding follow-up question - not found in response")
                from myapp.model_run import _generate_followup_question
                followup_question = _generate_followup_question(session_context)
                if followup_question:
                    response = response.strip()
                    if not response.endswith('?') and not response.endswith('.'):
                        response += '.'
                    response += f"\n\nFOLLOW-UP QUESTION: {followup_question}"
                    print(f"[BACKUP FOLLOWUP] Added: {followup_question}")

        # Clean response
        response = str(response)
        import re
        response = response.replace('[CONVERSATION HISTORY]', '').replace('[CONVERSATION_HISTORY]', '')
        response = re.sub(r'Next Q:.*$', '', response, flags=re.MULTILINE)
        response = re.sub(r'Don\'t send to front end.*$', '', response, flags=re.MULTILINE | re.IGNORECASE)
        response = re.sub(r'Front-end display.*$', '', response, flags=re.MULTILINE | re.IGNORECASE)
        # Keep follow-up questions - don't remove them
        response = re.sub(r'\[.*?\]', '', response)
        response = re.sub(r'<.*?>', '', response)
        response = response.strip()

        # Debug: Log cleaned response
        print(f"DEBUG: Cleaned response: '{response}'")

        if not response or len(response.strip()) < 3:
            print("⚠️ WARNING: Response is too short or empty!")
            response = "I apologize, but I couldn't generate a proper response. Please try rephrasing your question."

        # Create separate record for bot response
        ChatHistory.objects.create(
            user=request.user,
            user_message=None,  # Explicitly set to None for bot messages
            bot_answer=response,
            date=timezone.now().isoformat(),
            chat_topic=topic
        )

        # Update context with bot response (auto-compression handled)
        ConversationContext.update_context(topic, bot_response=response)

        return JsonResponse({
            'response': response,
            'topic_id': topic.id,
            'topic_title': topic.title
        })


@login_required
def load_chat(request):
    """Load chat messages for a specific topic"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        # Parse JSON body for topic_id
        body_data = json.loads(request.body.decode('utf-8'))
        topic_id = body_data.get('topic_id')
        if not topic_id:
            return JsonResponse({'error': 'topic_id required'}, status=400)

        # Get topic by ID
        topic = get_object_or_404(ChatTopic, id=topic_id, user=request.user)

        # Get all messages for this topic, ordered by date
        messages = ChatHistory.objects.filter(chat_topic=topic).order_by('date')

        # Debug logging
        print(f"DEBUG: Loading {len(messages)} messages for topic {topic.id}")
        for i, msg in enumerate(messages):
            print(f"  {i+1}. ID:{msg.id} User:'{msg.user_message[:50] if msg.user_message else None}' Bot:'{msg.bot_answer[:50] if msg.bot_answer else None}'")

        # Format messages for frontend - now each record contains one message type
        messages_data = []
        for msg in messages:
            # Each record now contains either user_message OR bot_answer, not both
            if msg.user_message and msg.user_message.strip():
                messages_data.append({
                    'role': 'user',
                    'content': msg.user_message.strip(),
                    'timestamp': msg.date or timezone.now().isoformat()
                })
            elif msg.bot_answer and msg.bot_answer.strip():
                messages_data.append({
                    'role': 'bot',
                    'content': msg.bot_answer.strip(),
                    'timestamp': msg.date or timezone.now().isoformat()
                })

        print(f"DEBUG: Formatted {len(messages_data)} messages for frontend")

        return JsonResponse({
            'success': True,
            'messages': messages_data,
            'topic_title': topic.title or 'Untitled Chat',
            'topic_id': topic.id
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


def ask_about_pdf(request, topic_id):
    """
    API Endpoint: /myapp/api/pdf/ask/{topic_id}/
    - Retrieves PDF extracted_text
    - Combines with query and context
    - Sends to Llama for preprocessing: "PDF: {text}\nQuery: {question}"
    - Then to Phi with enhanced + context
    - Returns intermediates for display
    """
    topic = get_object_or_404(ChatTopic, id=topic_id, user=request.user)
    body_data = json.loads(request.body)
    question = body_data.get('message', '')
    mode = body_data.get('mode', 'deep')

    if not question:
        return JsonResponse({'success': False, 'error': 'No question provided'}, status=400)

    # Check for inappropriate content
    is_inappropriate, report_created, should_block, detected_words, violation_count = check_and_report_inappropriate_content(
        request.user, question, topic_id
    )

    if is_inappropriate:
        # Return hard-coded warning message instead of processing the request
        warning_message = "Your message contains inappropriate content. Please maintain respectful communication."

        return JsonResponse({
            'success': True,
            'response': warning_message,
            'blocked': should_block,
            'violation_count': violation_count
        })

    try:
        # Step 1: Get latest PDFDocument
        pdf_doc = PDFDocument.objects.filter(topic=topic).order_by('-uploaded_at').first()
        if not pdf_doc:
            return JsonResponse({'success': False, 'error': 'No PDF found for this topic'}, status=404)

        pdf_text = pdf_doc.extracted_text

        # Step 2: Create PDF content dictionary
        pdf_content = {
            'filename': pdf_doc.filename,
            'content': pdf_text,
            'key_findings': pdf_doc.key_findings,
            'pages': pdf_doc.pages
        }

        # Step 3: Get context (NOW UNPACKING 3 VALUES!)
        context_text, conv_history, _ = ConversationContext.get_context_for_prompt(
            topic,
            include_summary=True,
            include_pdf=False  # We'll pass PDF separately
        )

        # Step 4: Route based on mode - Deep mode goes directly to Qwen, others use Llama preprocessing
        if mode == 'deep':
            # Deep mode: Direct to Qwen without Llama preprocessing
            print(f"[MODE] Deep analysis mode detected - using Qwen2.5-72B-Instruct directly for PDF query")
            phi_response = ai.ask_qwen_deep_analysis(
                question,
                conversation_history=conv_history,
                pdf_content=pdf_content
            )
            llama_input = "Direct Qwen processing - no Llama preprocessing in deep mode"
            llama_output = question  # Original question used directly
        else:
            # Other modes: Use Llama preprocessing then Phi
            llama_input = f"""
PDF Content (for reference):
{pdf_text[:3000]}

Previous Context Summary: {context_text}

User Query: {question}

Task: Enhance this query into a detailed cybersecurity prompt incorporating PDF insights.
Output only the enhanced technical query.
"""

            llama_output = ai.preprocess(llama_input, deep=True, pdf_content=pdf_content)

            # Step 5: Generate response with PDF content
            phi_response = ai.ask(
                llama_output,
                mode=mode,
                conversation_history=conv_history,
                pdf_content=pdf_content  # Pass PDF content to AI
            )

        # Clean response to remove conversation history metadata and unwanted assumptions
        if isinstance(phi_response, str):
            phi_response = phi_response.replace('[CONVERSATION HISTORY]', '').replace('[CONVERSATION_HISTORY]', '')
            # Remove common conversation history patterns
            phi_response = re.sub(r'Next Q:.*$', '', phi_response, flags=re.MULTILINE)
            phi_response = re.sub(r'This chat history demonstrates.*$', '', phi_response, flags=re.MULTILINE)
            phi_response = re.sub(r'By adhering to these guidelines.*$', '', phi_response, flags=re.MULTILINE)
            phi_response = re.sub(r'The assistant provides clear.*$', '', phi_response, flags=re.MULTILINE)
            phi_response = re.sub(r'The assistant responds appropriately.*$', '', phi_response, flags=re.MULTILINE)
            phi_response = re.sub(r'The AI assistant ensures effective.*$', '', phi_response, flags=re.MULTILINE)

            # Remove patterns that assume next questions or future interactions
            phi_response = re.sub(r'If the user asks.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'When asked about.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'For questions about.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'In response to.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'The user might ask.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'Common questions include.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'Users often inquire about.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'Don\'t send to front end.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)
            phi_response = re.sub(r'Front-end display.*$', '', phi_response, flags=re.MULTILINE | re.IGNORECASE)

            # Additional aggressive cleaning for inappropriate content and assumptions
            phi_response = re.sub(r'fuck.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'shit.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'asshole.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'bitch.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'cunt.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'nigger.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'porn.*', '', phi_response, flags=re.IGNORECASE)
            phi_response = re.sub(r'sex.*', '', phi_response, flags=re.IGNORECASE)

            # Remove any remaining metadata markers and HTML
            phi_response = re.sub(r'\[.*?\]', '', phi_response)
            phi_response = re.sub(r'<.*?>', '', phi_response)

            phi_response = phi_response.strip()

        # Step 6: Update ChatHistory and Context
        from myapp.models import ChatHistory
        ChatHistory.objects.create(
            user=request.user,
            user_message=question,
            bot_answer=phi_response,
            chat_topic=topic,
            date=timezone.now()
        )
        ConversationContext.update_context(topic, user_message=question, bot_response=phi_response)

        # Return with intermediates
        response_data = {
            'success': True,
            'response': phi_response,
            'mode_used': mode,
            'has_pdf_content': True,
            'pdf_filename': pdf_doc.filename,
            'extracted_text_preview': pdf_text[:500] + "..." if len(pdf_text) > 500 else pdf_text,
            'llama_input': llama_input[:600] + "..." if len(llama_input) > 600 else llama_input,
            'llama_output': llama_output,
            'phi_input_preview': f"Enhanced query + {len(pdf_text)} chars of PDF + conversation context"
        }

        return JsonResponse(response_data)

    except Exception as e:
        logger.error(f"PDF ask error: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


def list_pdfs(request, topic_id):
    """
    API Endpoint: /myapp/api/pdf/list/{topic_id}/
    - Lists PDFs for topic
    """
    topic = get_object_or_404(ChatTopic, id=topic_id, user=request.user)
    pdfs = PDFDocument.objects.filter(topic=topic).order_by('-uploaded_at').values(
        'id', 'filename', 'pages', 'uploaded_at'
    )
    return JsonResponse({'success': True, 'pdfs': list(pdfs)})


@login_required
def api_chat_history(request):
    """
    API endpoint to fetch user's chat history for auto-refresh
    Returns all topics/conversations for the logged-in user
    """
    try:
        print(f"DEBUG: api_chat_history called by user {request.user.username} (ID: {request.user.id})")
        user = request.user

        # Get all topics for this user, ordered by most recent
        # Using ChatTopic model from your history.py file
        topics = ChatTopic.objects.filter(user=user).order_by('-created_at')[:50]  # Limit to 50 most recent
        print(f"DEBUG: Found {topics.count()} topics for user {user.username}")

        # Convert to list of dictionaries
        topics_list = []
        for topic in topics:
            message_count = ChatHistory.objects.filter(chat_topic=topic).count()
            topics_list.append({
                'id': str(topic.id),
                'title': topic.title or 'Untitled Chat',
                'created_at': topic.created_at.isoformat() if topic.created_at else timezone.now().isoformat(),
                'message_count': message_count
            })
            print(f"DEBUG: Topic {topic.id}: '{topic.title}' with {message_count} messages")

        print(f"DEBUG: Returning {len(topics_list)} topics")
        return JsonResponse({
            'success': True,
            'topics': topics_list,
            'total': len(topics_list),
            'timestamp': timezone.now().isoformat()
        })

    except Exception as e:
        print(f"ERROR in api_chat_history: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
def get_user_topics(request):
    """Alternative endpoint - get all user topics with basic info"""
    try:
        topics = ChatTopic.objects.filter(user=request.user).order_by('-created_at')

        topics_data = []
        for topic in topics:
            # Get last message for preview
            last_message = ChatHistory.objects.filter(chat_topic=topic).order_by('-date').first()

            topics_data.append({
                'id': topic.id,
                'title': topic.title or 'New Chat',
                'created_at': topic.created_at.isoformat(),
                'updated_at': topic.updated_at.isoformat() if hasattr(topic,
                                                                      'updated_at') else topic.created_at.isoformat(),
                'last_message_preview': last_message.user_message[
                                        :50] + '...' if last_message and last_message.user_message else '',
                'message_count': ChatHistory.objects.filter(chat_topic=topic).count()
            })

        return JsonResponse({
            'success': True,
            'topics': topics_data
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
def router_ai_response(request):
    """
    SMART ROUTER: Routes between PDF Pipeline and Chat Pipeline
    Based on the PDF vs Chat Coexistence Plan
    """
    if request.method == 'POST':
        print(f"DEBUG get_response: method={request.method}, user={request.user.is_authenticated}, body_len={len(request.body)}")
        # Check authentication manually for AJAX requests
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required. Please log in again.', 'auth_required': True}, status=401)

        try:
            # Parse request data
            print(f"DEBUG: raw body = {request.body}")
            data = json.loads(request.body.decode('utf-8'))
            print(f"DEBUG: parsed data = {data}")
            query = data.get('query', '').strip()
            pdf_id = data.get('pdf_id', None)
            has_pdf = data.get('has_pdf', False) or bool(pdf_id)
            topic_id = data.get('topic_id')

            # Validate required data
            if not query:
                return JsonResponse({
                    'error': 'No query provided',
                    'response': 'Please provide a question to answer.'
                }, status=400)

            query_lower = query.lower()

            # --- SMART ROUTING LOGIC ---

            # RULE 1: Simple greetings - hardcoded responses
            greeting_keywords = ['hi', 'hello', 'hey', 'greetings', 'good morning', 'good afternoon']
            if any(greet in query_lower for greet in greeting_keywords) and len(query.split()) <= 3:
                return JsonResponse({
                    'response': 'Hello! How can I help you today?',
                    'source': 'hardcoded',
                    'pdf_used': False
                })

            # RULE 2: If has PDF AND query is about PDF content
            if has_pdf and pdf_id and topic_id:
                # Keywords that indicate PDF-related queries
                pdf_keywords = [
                    'pdf', 'document', 'file', 'scenario', 'explain', 'what does',
                    'what is in', 'summarize', 'chapter', 'section', 'page',
                    'paragraph', 'content', 'text', 'describe', 'tell me about',
                    'in the', 'from the', 'based on', 'according to'
                ]

                # Check if query mentions PDF or is asking about content
                is_pdf_query = (
                    any(keyword in query_lower for keyword in pdf_keywords) or
                    'explain scenario' in query_lower or
                    'answer questions' in query_lower or
                    'about the pdf' in query_lower or
                    'in this document' in query_lower
                )

                if is_pdf_query:
                    try:
                        # Route to PDF Pipeline (clean, no Llama interference)
                        response = process_pdf_query(query, str(topic_id))
                        return JsonResponse({
                            'response': response,
                            'source': 'pdf_pipeline',
                            'pdf_used': True,
                            'pdf_id': pdf_id,
                            'topic_id': topic_id
                        })
                    except Exception as pdf_error:
                        print(f"PDF pipeline failed, falling back to chat: {pdf_error}")
                        # Continue to chat pipeline below

            # RULE 3: Default to Chat Pipeline (existing system)
            # This calls your existing model_call function
            # We need to simulate a request object for model_call
            from django.http import HttpRequest, QueryDict
            from django.contrib.auth.models import AnonymousUser

            # Create a proper mock request for model_call
            mock_request = HttpRequest()
            mock_request.method = 'POST'
            mock_request.user = request.user
            mock_request.META = request.META
            mock_request.session = request.session

            # Create POST data properly
            post_data = QueryDict('', mutable=True)
            post_data['user-input'] = query
            post_data['mode'] = 'fast'  # Default mode
            if topic_id:
                post_data['topic_id'] = str(topic_id)
            if pdf_id:
                post_data['pdf_id'] = str(pdf_id)
            mock_request.POST = post_data
            mock_request.headers = request.headers

            # Call your existing model_call function
            try:
                response_obj = model_call(mock_request)

                # Extract response from JsonResponse
                response_data = json.loads(response_obj.content.decode('utf-8'))
                response_text = response_data.get('response', '')

                # Determine if PDF was potentially used
                pdf_context_used = has_pdf and any(word in query_lower for word in ['pdf', 'document', 'scenario'])

                return JsonResponse({
                    'response': response_text,
                    'source': 'chat_pipeline',
                    'pdf_used': pdf_context_used,
                    'pdf_id': pdf_id if pdf_context_used else None,
                    'topic_id': topic_id
                })
            except Exception as model_error:
                print(f"Model call failed: {model_error}")
                return JsonResponse({
                    'response': 'I encountered an error processing your request. Please try again.',
                    'source': 'error_fallback',
                    'error': str(model_error)
                }, status=500)

        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data',
                'response': 'Please send valid JSON data.'
            }, status=400)
        except Exception as e:
            print(f"Unexpected error in get_response: {e}")
            # Ultimate fallback
            return JsonResponse({
                'response': 'I encountered an error. Please try rephrasing your question.',
                'source': 'error_fallback',
                'error': str(e)
            }, status=500)

    return JsonResponse({'error': 'Only POST requests are allowed'}, status=405)


def get_context_stats(request, topic_id):
    """
    NEW ENDPOINT: Get context statistics for debugging/monitoring
    """
    try:
        topic = ChatTopic.objects.get(id=topic_id, user=request.user)
        stats = ConversationContext.get_context_stats(topic)
        
        return JsonResponse({
            'success': True,
            'stats': stats
        })
    except ChatTopic.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Topic not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)