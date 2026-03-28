// chatbot-markdown-integration.js
// Integration for glassmorphism chatbot with markdown formatting

/**
 * Display bot message with markdown formatting
 */
function displayBotMessage(text, mode = 'fast', pdfContext = null) {
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) return;
    
    // Create message wrapper
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('chat-message', 'bot-message');
    
    // Format text with markdown
    const formattedHtml = typeof formatBotResponse === 'function' 
        ? formatBotResponse(text) 
        : escapeHtml(text);
    
    // Build mode badge
    const modeBadge = mode === 'deep' 
        ? '<span class="message-mode-badge mode-badge-deep"><i class="fas fa-brain"></i> Deep</span>'
        : '<span class="message-mode-badge mode-badge-fast"><i class="fas fa-bolt"></i> Fast</span>';
    
    // Build PDF badge if applicable
    const pdfBadge = pdfContext && pdfContext.exists
        ? `<div class="pdf-info-badge"><i class="fas fa-file-pdf"></i> ${pdfContext.filename}</div>`
        : '';
    
    // Build complete message HTML
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-robot"></i>
        </div>
        <div class="message-content">
            <div class="message-header">
                <span class="message-sender">SecureAI</span>
                ${modeBadge}
            </div>
            <div class="message-text">
                ${formattedHtml}
            </div>
            ${pdfBadge}
            <div class="message-actions">
                <button class="action-btn copy-btn" title="Copy">
                    <i class="fas fa-copy"></i>
                </button>
                <button class="action-btn speak-btn" title="Read aloud">
                    <i class="fas fa-volume-up"></i>
                </button>
                <button class="action-btn like-btn" title="Helpful">
                    <i class="far fa-thumbs-up"></i>
                </button>
                <button class="action-btn dislike-btn" title="Not helpful">
                    <i class="far fa-thumbs-down"></i>
                </button>
            </div>
        </div>
    `;
    
    // Add to chat
    chatMessages.appendChild(messageDiv);
    
    // Add action listeners
    addMessageActionListeners(messageDiv);
    
    // Scroll to bottom
    scrollToBottom();
}

/**
 * Display user message
 */
function displayUserMessage(text) {
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('chat-message', 'user-message');
    
    messageDiv.innerHTML = `
        <div class="message-content">
            <div class="message-text">
                ${escapeHtml(text)}
            </div>
        </div>
        <div class="message-avatar">
            <i class="fas fa-user"></i>
        </div>
    `;
    
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Show typing indicator
 */
function showTypingIndicator() {
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) return;
    
    // Remove existing typing indicator
    const existing = document.getElementById('typing-indicator');
    if (existing) existing.remove();
    
    const typingDiv = document.createElement('div');
    typingDiv.classList.add('typing-indicator');
    typingDiv.id = 'typing-indicator';
    
    typingDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-robot"></i>
        </div>
        <div class="message-content">
            <div class="typing-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    
    chatMessages.appendChild(typingDiv);
    scrollToBottom();
}

/**
 * Hide typing indicator
 */
function hideTypingIndicator() {
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

/**
 * Add action listeners to message buttons
 */
function addMessageActionListeners(messageDiv) {
    const messageText = messageDiv.querySelector('.message-text');
    if (!messageText) return;
    
    // Copy button
    const copyBtn = messageDiv.querySelector('.copy-btn');
    if (copyBtn) {
        copyBtn.addEventListener('click', () => {
            const text = messageText.innerText;
            navigator.clipboard.writeText(text).then(() => {
                const originalHtml = copyBtn.innerHTML;
                copyBtn.innerHTML = '<i class="fas fa-check"></i>';
                setTimeout(() => {
                    copyBtn.innerHTML = originalHtml;
                }, 2000);
            }).catch(err => {
                console.error('Failed to copy:', err);
            });
        });
    }
    
    // Speak button
    const speakBtn = messageDiv.querySelector('.speak-btn');
    if (speakBtn) {
        speakBtn.addEventListener('click', () => {
            const text = messageText.innerText;
            if ('speechSynthesis' in window) {
                // Stop any ongoing speech
                window.speechSynthesis.cancel();
                
                const utterance = new SpeechSynthesisUtterance(text);
                utterance.rate = 0.9;
                utterance.pitch = 1;
                utterance.volume = 1;
                
                const originalHtml = speakBtn.innerHTML;
                speakBtn.innerHTML = '<i class="fas fa-stop"></i>';
                speakBtn.classList.add('active');
                
                utterance.onend = () => {
                    speakBtn.innerHTML = originalHtml;
                    speakBtn.classList.remove('active');
                };
                
                utterance.onerror = () => {
                    speakBtn.innerHTML = originalHtml;
                    speakBtn.classList.remove('active');
                };
                
                window.speechSynthesis.speak(utterance);
            } else {
                alert('Text-to-speech is not supported in your browser.');
            }
        });
    }
    
    // Like button
    const likeBtn = messageDiv.querySelector('.like-btn');
    if (likeBtn) {
        likeBtn.addEventListener('click', () => {
            likeBtn.classList.toggle('active');
            if (likeBtn.classList.contains('active')) {
                likeBtn.innerHTML = '<i class="fas fa-thumbs-up"></i>';
                // Remove dislike if active
                const dislikeBtn = messageDiv.querySelector('.dislike-btn');
                if (dislikeBtn) {
                    dislikeBtn.classList.remove('active');
                    dislikeBtn.innerHTML = '<i class="far fa-thumbs-down"></i>';
                }
            } else {
                likeBtn.innerHTML = '<i class="far fa-thumbs-up"></i>';
            }
        });
    }
    
    // Dislike button
    const dislikeBtn = messageDiv.querySelector('.dislike-btn');
    if (dislikeBtn) {
        dislikeBtn.addEventListener('click', () => {
            dislikeBtn.classList.toggle('active');
            if (dislikeBtn.classList.contains('active')) {
                dislikeBtn.innerHTML = '<i class="fas fa-thumbs-down"></i>';
                // Remove like if active
                const likeBtn = messageDiv.querySelector('.like-btn');
                if (likeBtn) {
                    likeBtn.classList.remove('active');
                    likeBtn.innerHTML = '<i class="far fa-thumbs-up"></i>';
                }
            } else {
                dislikeBtn.innerHTML = '<i class="far fa-thumbs-down"></i>';
            }
        });
    }
}

/**
 * Smooth scroll to bottom
 */
function scrollToBottom() {
    const chatMessages = document.getElementById('chat-messages');
    if (chatMessages) {
        setTimeout(() => {
            chatMessages.scrollTo({
                top: chatMessages.scrollHeight,
                behavior: 'smooth'
            });
        }, 100);
    }
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Enhanced form submission handler
 */
function setupChatForm() {
    const chatForm = document.getElementById('chat-form');
    const userInput = document.getElementById('user-input');
    
    if (!chatForm || !userInput) return;
    
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const message = userInput.value.trim();
        if (!message) return;
        
        // Get selected mode
        const modeInput = document.querySelector('input[name="mode"]:checked');
        const mode = modeInput ? modeInput.value : 'fast';
        
        // Display user message
        displayUserMessage(message);
        
        // Show typing indicator
        showTypingIndicator();
        
        try {
            // Prepare form data
            const formData = new FormData(chatForm);
            
            // Clear and reset input
            userInput.value = '';
            userInput.style.height = 'auto';
            userInput.style.height = '45px';
            
            // Get CSRF token
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
            
            // Send request
            const response = await fetch('/myapp/model_call/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrfToken
                }
            });
            
            // Hide typing indicator
            hideTypingIndicator();
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            // Display bot response
            if (data.response) {
                displayBotMessage(data.response, mode, data.pdf_context || null);
            } else if (data.error) {
                displayBotMessage(`⚠️ Error: ${data.error}`, mode);
            } else {
                displayBotMessage('Sorry, I received an unexpected response. Please try again.', mode);
            }
            
        } catch (error) {
            hideTypingIndicator();
            console.error('Error:', error);
            displayBotMessage('❌ Sorry, there was an error processing your request. Please check your connection and try again.', mode);
        }
    });
}

/**
 * Auto-resize textarea
 */
function setupTextareaResize() {
    const userInput = document.getElementById('user-input');
    if (!userInput) return;
    
    userInput.addEventListener('input', function() {
        this.style.height = 'auto';
        const newHeight = Math.min(this.scrollHeight, 120);
        this.style.height = newHeight + 'px';
    });
    
    // Submit on Enter, new line on Shift+Enter
    userInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            const form = document.getElementById('chat-form');
            if (form) {
                form.dispatchEvent(new Event('submit'));
            }
        }
    });
}

/**
 * Stop speech synthesis
 */
function stopAllSpeech() {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        
        // Reset all speak buttons
        document.querySelectorAll('.speak-btn.active').forEach(btn => {
            btn.innerHTML = '<i class="fas fa-volume-up"></i>';
            btn.classList.remove('active');
        });
    }
}

/**
 * Initialize everything on page load
 */
document.addEventListener('DOMContentLoaded', () => {
    console.log('Initializing markdown chatbot...');
    
    // Setup form submission
    setupChatForm();
    
    // Setup textarea auto-resize
    setupTextareaResize();
    
    // Stop speech when navigating away
    window.addEventListener('beforeunload', stopAllSpeech);
    
    console.log('Markdown chatbot initialized successfully!');
});

// Export functions for external use
if (typeof window !== 'undefined') {
    window.chatbot = {
        displayBotMessage,
        displayUserMessage,
        showTypingIndicator,
        hideTypingIndicator,
        scrollToBottom,
        stopAllSpeech
    };
}