# pdf_handler.py - ENHANCED VERSION WITH DOCX SUPPORT

import os
import json
import logging
import re
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404
from django.utils import timezone
import pdfplumber
from docx import Document

from myapp.models import ChatTopic, PDFDocument, ChatHistory
from myapp.model_run import ai
from myapp.context_manager import ConversationContext
from myapp.pdf_processor import pdf_processor
from myapp.inappropriate_content import check_and_report_inappropriate_content

logger = logging.getLogger(__name__)


def extract_text_from_docx(docx_file):
    """
    Extract text from DOCX file.
    Returns the extracted text and estimated page count.
    """
    try:
        doc = Document(docx_file)
        extracted_text = ""
        
        # Extract paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                extracted_text += para.text.strip() + "\n\n"
        
        # Extract tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text:
                    extracted_text += " | ".join(row_text) + "\n"
            extracted_text += "\n"
        
        # Estimate pages (rough estimate: ~3000 chars per page)
        pages = max(1, len(extracted_text) // 3000)
        
        return extracted_text, pages
        
    except Exception as e:
        logger.error(f"DOCX text extraction error: {str(e)}")
        raise


@csrf_exempt
@require_http_methods(["POST"])
def upload_pdf(request):
    # Accept either `pdf_file`, `docx_file`, `file`, or any uploaded file
    if not request.FILES:
        return JsonResponse({'success': False, 'error': 'No file provided'}, status=400)

    uploaded_file = request.FILES.get('pdf_file') or request.FILES.get('docx_file') or \
                    request.FILES.get('file') or next(iter(request.FILES.values()))
    topic_id = request.POST.get('topic_id')

    filename = uploaded_file.name
    lower_name = filename.lower()
    is_pdf = lower_name.endswith('.pdf')
    is_docx = lower_name.endswith('.docx') or lower_name.endswith('.doc')

    if not (is_pdf or is_docx):
        return JsonResponse({'success': False, 'error': 'Invalid file type'}, status=400)

    try:
        # Extract text depending on file type
        extracted_text = ""
        pages = 0

        if is_pdf:
            with pdfplumber.open(uploaded_file) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        extracted_text += page_text + "\n\n"
                    pages += 1
        else:
            # DOCX/DOC: extract text using python-docx and estimate pages
            extracted_text, pages = extract_text_from_docx(uploaded_file)

        if not extracted_text.strip():
            return JsonResponse({'success': False, 'error': 'No text extracted'}, status=400)

        logger.info(f"Extracted {len(extracted_text)} chars from {pages} pages (from {filename})")

        # Get or create topic
        if topic_id:
            topic = get_object_or_404(ChatTopic, id=topic_id, user=request.user)
        else:
            topic = ChatTopic.objects.create(user=request.user, title=f"Document: {filename}")
            topic_id = topic.id

        # Process document text with enhanced processor
        structured_data = pdf_processor.process_pdf(extracted_text, topic_id, filename)
        
        # Create key findings from structured data
        key_findings = []
        
        # Add question count
        if structured_data['questions']:
            key_findings.append(f"Contains {len(structured_data['questions'])} questions for analysis")
            # Add first few questions as findings
            for q in structured_data['questions'][:3]:
                key_findings.append(f"Q{q['number']}: {q['text'][:80]}...")
        
        # Add scenario summary
        if structured_data['scenario']:
            scenario_preview = structured_data['scenario'][:150]
            key_findings.append(f"Scenario: {scenario_preview}...")
        
        # Add technical terms found
        if structured_data['key_phrases']:
            key_findings.append(f"Technical topics: {', '.join(structured_data['key_phrases'][:5])}")
        
        # Save to database
        pdf_doc = PDFDocument.objects.create(
            topic=topic,
            filename=filename,
            extracted_text=extracted_text,
            pages=pages,
            key_findings=key_findings
        )

        # Create initial chat message
        initial_message = f"Uploaded: {filename}"
        
        # Build initial response with questions if found
        if structured_data['questions']:
            questions_list = "\n".join([f"{q['number']}. {q['text'][:100]}..." 
                                       for q in structured_data['questions'][:5]])
            initial_response = f"""✓ **{filename}** uploaded

**Found {len(structured_data['questions'])} questions:**

{questions_list}

Type "answer the questions" to get responses."""
        else:
            initial_response = f"""✓ **{filename}** uploaded

**Summary:**
{chr(10).join(['• ' + kf for kf in key_findings[:4]])}

Ready for questions."""
        
        # Save to ChatHistory - separate records for user and bot messages
        ChatHistory.objects.create(
            user=request.user,
            user_message=initial_message,
            bot_answer=None,  # User message record
            chat_topic=topic,
            date=timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        )

        ChatHistory.objects.create(
            user=request.user,
            user_message=None,  # Bot message record
            bot_answer=initial_response,
            chat_topic=topic,
            date=timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        )

        # Update context
        ConversationContext.update_context(topic, user_message=initial_message, bot_response=initial_response)

        return JsonResponse({
            'success': True,
            'topic_id': topic_id,
            'filename': filename,
            'pages': pages,
            'questions_found': len(structured_data['questions']),
            'key_findings': key_findings,
            'key_findings_count': len(key_findings),
            'message': initial_response
        })

    except Exception as e:
        logger.error(f"PDF upload error: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def ask_about_pdf(request, topic_id):
    # Temporarily remove auth for testing
    # topic = get_object_or_404(ChatTopic, id=topic_id, user=request.user)
    topic = get_object_or_404(ChatTopic, id=topic_id)
    body_data = json.loads(request.body)
    question = body_data.get('message', '').strip()

    if not question:
        return JsonResponse({'success': False, 'error': 'No question provided'}, status=400)

    # Check inappropriate content
    is_inappropriate, report_created, should_block, detected_words, violation_count = check_and_report_inappropriate_content(
        request.user, question, topic_id
    )

    if is_inappropriate:
        warning_message = f"Inappropriate content detected. Violation #{violation_count}."
        if should_block:
            warning_message += " Account blocked."
        return JsonResponse({
            'success': True,
            'response': warning_message,
            'blocked': should_block,
            'violation_count': violation_count
        })

    try:
        # Get context
        context_text, conv_history, pdf_content = ConversationContext.get_context_for_prompt(topic)

        if not pdf_content or not pdf_content.get('exists'):
            return JsonResponse({'success': False, 'error': 'No PDF found'}, status=404)

        print(f"\n[PDF Query] Question: {question[:80]}...")
        print(f"[PDF Query] PDF: {pdf_content.get('filename')} ({pdf_content.get('pages')} pages)")

        query_lower = question.lower()
        
        # DETECT QUESTION TYPE
        is_asking_about_questions = any(word in query_lower for word in [
            'questions in', 'answer the questions', 'questions from', 
            'all questions', 'pdf questions', 'what are the questions',
            'questions mentioned', 'list questions'
        ])
        
        is_asking_specific_question = any(f"question {i}" in query_lower or f"{i}." in query_lower 
                                         for i in range(1, 11))
        
        # BUILD ENHANCED PDF CONTENT
        if is_asking_about_questions or is_asking_specific_question:
            # User wants to see/answer questions from PDF
            print("[PDF Mode] Detected question answering request")
            
            # Get full structured context
            if topic_id in pdf_processor.cache:
                structured = pdf_processor.cache[topic_id]
                
                # Build comprehensive content for AI
                enhanced_content = {
                    'filename': pdf_content['filename'],
                    'pages': pdf_content['pages'],
                    'exists': True,
                    'content': f"""**SCENARIO:**
{structured.get('scenario', '')}

**QUESTIONS TO ANSWER:**
"""
                }
                
                # Add all questions
                for q in structured.get('questions', []):
                    enhanced_content['content'] += f"\n{q['number']}. {q['text']}\n"
                
                # Add observations if available
                if structured.get('observations'):
                    enhanced_content['content'] += "\n**RELEVANT DETAILS:**\n"
                    for obs in structured['observations'][:5]:
                        enhanced_content['content'] += f"• {obs}\n"
                
                pdf_content = enhanced_content
                print(f"[PDF Mode] Enhanced content prepared with {len(structured['questions'])} questions")
            else:
                print("[PDF Mode] WARNING: Structured data not in cache, using raw content")
        
        # GENERATE RESPONSE
        response = ai.ask(
            question, 
            mode='fast',  # Always use fast for PDF
            conversation_history=conv_history, 
            pdf_content=pdf_content
        )

        # CLEAN RESPONSE
        response = response.replace("_x000D_", "").replace("_x000D", "").strip()
        
        # FORMAT NUMBERED RESPONSES
        if is_asking_about_questions and response:
            # Ensure proper numbering
            lines = response.split('\n')
            formatted_lines = []
            
            # Check if already well-formatted
            has_numbering = any(re.match(r'^\d+\.', line.strip()) for line in lines)
            
            if not has_numbering:
                # Try to add numbering
                question_sections = []
                current = []
                
                for line in lines:
                    line = line.strip()
                    if line and len(line) > 30:  # Substantial line
                        current.append(line)
                    elif current:
                        question_sections.append(' '.join(current))
                        current = []
                
                if current:
                    question_sections.append(' '.join(current))
                
                if question_sections:
                    response = '\n\n'.join([f"{i}. {section}" 
                                          for i, section in enumerate(question_sections, 1)])

        # Save to history - separate records for user and bot messages
        ChatHistory.objects.create(
            user=request.user,
            user_message=question,
            bot_answer=None,  # User message record
            chat_topic=topic,
            date=timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        )

        ChatHistory.objects.create(
            user=request.user,
            user_message=None,  # Bot message record
            bot_answer=response,
            chat_topic=topic,
            date=timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        )
        
        ConversationContext.update_context(topic, user_message=question, bot_response=response)

        return JsonResponse({
            'success': True,
            'response': response,
            'pdf_filename': pdf_content['filename'],
            'questions_detected': is_asking_about_questions or is_asking_specific_question
        })

    except Exception as e:
        logger.error(f"PDF ask error: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@require_http_methods(["GET"])
def list_pdfs(request, topic_id):
    topic = get_object_or_404(ChatTopic, id=topic_id, user=request.user)
    pdfs = PDFDocument.objects.filter(topic=topic).order_by('-uploaded_at').values(
        'id', 'filename', 'pages', 'uploaded_at', 'key_findings'
    )
    return JsonResponse({'success': True, 'pdfs': list(pdfs)})