// ========================================
// FIXED CHATBOT.JS - PROPER WELCOME HIDE & INPUT POSITIONING
// ========================================

let stopTyping = false;
let recognition = null;
let synth = window.speechSynthesis;
let isListening = false;
let currentUtterance = null;
let lastInputWasMic = false;
let stopTTS = false;
let recognitionStoppedByUser = false;
let isSendingMessage = false;

// ========================================
// FIXED: SINGLE GLOBAL UPDATE FUNCTION - NO DUPLICATES
// ========================================

function updateInputPosition() {
    const chatMessages = document.getElementById('chat-messages');
    const inputArea = document.getElementById('chatInputArea');
    const welcomeContainer = document.getElementById('welcomeContainer');

    if (!chatMessages || !inputArea) {
        console.error('❌ Required elements not found!');
        return;
    }

    // Count REAL messages (excluding typing indicator)
    const allMessages = chatMessages.querySelectorAll('.chat-message:not(#typing-indicator)');
    const hasMessages = allMessages.length > 0;

    if (hasMessages) {
        // FORCE HIDE WELCOME - Multiple methods
        if (welcomeContainer) {
            welcomeContainer.style.display = 'none';
            welcomeContainer.style.opacity = '0';
            welcomeContainer.style.visibility = 'hidden';
            welcomeContainer.style.pointerEvents = 'none';
            welcomeContainer.classList.add('hidden');
        }

        // FORCE MOVE INPUT TO BOTTOM
        inputArea.classList.remove('centered');
        inputArea.style.position = 'fixed';
        inputArea.style.bottom = '60px';
        inputArea.style.top = 'auto';
        inputArea.style.left = '50%';
        inputArea.style.transform = 'translateX(-50%)';

        chatMessages.classList.remove('empty-state');

    } else {
        // Show welcome
        if (welcomeContainer) {
            welcomeContainer.style.display = 'block';
            welcomeContainer.style.opacity = '1';
            welcomeContainer.style.visibility = 'visible';
            welcomeContainer.style.pointerEvents = 'none';
            welcomeContainer.classList.remove('hidden');
        }

        // Center input
        inputArea.classList.add('centered');
        inputArea.style.position = 'fixed';
        inputArea.style.top = '70%';
        inputArea.style.bottom = 'auto';
        inputArea.style.left = '50%';
        inputArea.style.transform = 'translate(-50%, -50%)';

        chatMessages.classList.add('empty-state');
    }

    // Force browser reflow
    void inputArea.offsetHeight;
    if (welcomeContainer) void welcomeContainer.offsetHeight;
    void chatMessages.offsetHeight;
}

// Expose globally so chatbot2.js can use it
window.updateInputPosition = updateInputPosition;

// ========================================
// TOPIC ID MANAGEMENT
// ========================================

function getCurrentTopicId() {
    const hiddenInput = document.getElementById('currentTopicId');
    return hiddenInput ? hiddenInput.value : '';
}

function setCurrentTopicId(topicId) {
    const hiddenInput = document.getElementById('currentTopicId');
    if (hiddenInput) {
        hiddenInput.value = topicId || '';
        console.log('Topic ID set to:', topicId);
    }
}

function updateCurrentTopic(topicId, topicTitle) {
    setCurrentTopicId(topicId);
    console.log('Updated topic to:', topicId, topicTitle);
}

// ========================================
// UTILITY FUNCTIONS
// ========================================

function getCsrfToken() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}

function formatTimestamp(timestampString) {
    const date = new Date(timestampString);
    let hours = date.getHours();
    const minutes = date.getMinutes();
    const ampm = hours >= 12 ? 'PM' : 'AM';
    hours = hours % 12;
    hours = hours ? hours : 12;
    const strMinutes = minutes < 10 ? '0' + minutes : minutes;
    return `${hours}:${strMinutes} ${ampm}`;
}

// ========================================
// FIXED: MESSAGE DISPLAY FUNCTIONS
// ========================================

function appendMessage(sender, message, isHtml = false, timestamp = null, isEmergency = false) {
    console.log('📝 Appending message from:', sender);
    
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) {
        console.error('❌ chat-messages element not found!');
        return;
    }

    const messageElement = document.createElement('div');
    messageElement.classList.add('chat-message', `${sender}-message`);

    const messageContent = document.createElement('div');
    messageContent.classList.add('message-content');

    if (isHtml) {
        messageContent.innerHTML = message;
    } else {
        // For bot messages, apply formatting
        if (sender === 'bot') {
            messageContent.innerHTML = formatBotReply(message);
        } else {
            messageContent.textContent = message;
        }
    }

    messageElement.appendChild(messageContent);

    if (timestamp) {
        const timeElement = document.createElement('div');
        timeElement.classList.add('message-time');
        timeElement.textContent = formatTimestamp(timestamp);
        messageElement.appendChild(timeElement);
    }

    // Add to DOM
    chatMessages.appendChild(messageElement);
    
    // Ensure proper structure
    ensureMessageStructure(messageElement);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    console.log('✅ Message added. Total messages now:', chatMessages.querySelectorAll('.chat-message:not(#typing-indicator)').length);
    
    // Update position
    if (window.updateInputPosition) {
        updateInputPosition();
        
        setTimeout(() => {
            updateInputPosition();
        }, 50);
    }
}

// Expose globally
window.appendMessage = appendMessage;

// ========================================
// TYPING INDICATOR
// ========================================

const typingMessages = [
    "Processing...",
    "Fine tuning...",
    "I'm taking a moment to think this through carefully.",
    "Working through the details to give you a clear and accurate response.",
    "Considering the nuances of your question.",
    "Reviewing relevant context before responding.",
    "Taking care to provide a well-reasoned answer."
];

let typingInterval;

function showTypingIndicator() {
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) return;

    const existingIndicator = document.getElementById('typing-indicator');
    if (existingIndicator) {
        existingIndicator.remove();
    }

    const typingIndicator = document.createElement('div');
    typingIndicator.id = 'typing-indicator';
    typingIndicator.classList.add('chat-message', 'bot-message', 'typing-indicator-enhanced');

    const typingMessages = [
        "Processing your request...",
        "Analyzing your question...",
        "Considering the nuances of your question.",
        "Reviewing relevant context before responding.",
        "Taking care to provide a well-reasoned answer."
    ];

    const randomMsg = typingMessages[Math.floor(Math.random() * typingMessages.length)];
    
    // Split message into sentences for better display - FIXED REGEX
    const sentences = randomMsg.split(/(?<=[.!?])\s+/).filter(s => s.trim());

    typingIndicator.innerHTML = `
        <div class="thinking-header">
            <div class="thinking-icon"></div>
            <span>Analyzing deeply...</span>
        </div>
        <div class="thinking-text">
            ${sentences.map(s => `<span class="thinking-sentence">${s}</span>`).join('')}
        </div>
        <div class="thinking-progress">
            <div class="thinking-progress-bar"></div>
        </div>
    `;

    chatMessages.appendChild(typingIndicator);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function ensureMessageStructure(messageElement) {
    // Ensure message content is properly wrapped
    const content = messageElement.querySelector('.message-content');
    if (content) {
        // Remove any excess whitespace
        content.innerHTML = content.innerHTML.trim();
        
        // Ensure paragraphs are properly closed
        let html = content.innerHTML;
        
        // Fix unclosed paragraphs
        const openP = (html.match(/<p>/g) || []).length;
        const closeP = (html.match(/<\/p>/g) || []).length;
        
        if (openP > closeP) {
            html += '</p>'.repeat(openP - closeP);
            content.innerHTML = html;
        }
    }
}


function hideTypingIndicator() {
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
    if (typingInterval) {
        clearInterval(typingInterval);
        typingInterval = null;
    }
}

// ========================================
// FAST LETTER-BY-LETTER ANIMATION
// ========================================

async function animateWordBatch(contentElement, wordBatch, fullText) {
    // PARALLEL FORMATTING: Apply formatting progressively with better chunking
    // This ensures formatting works even with small chunks by using fullText context
    const words = wordBatch.split(' ');

    for (let i = 0; i < words.length; i++) {
        if (stopTyping) break;

        const word = words[i];
        if (!word) continue;

        // Apply formatting to the full accumulated text (not just the chunk)
        // This gives the formatter enough context to work properly
        try {
            contentElement.innerHTML = formatBotReply(fullText);
        } catch (error) {
            console.warn('Parallel formatting error, using plain text:', error);
            contentElement.textContent = fullText;
        }

        // Scroll to bottom
        const chatMessages = document.getElementById('chat-messages');
        if (chatMessages) {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        // OPTIMIZED: 50ms per word for smooth parallel formatting
        await new Promise(resolve => setTimeout(resolve, 50));
    }
}

// ========================================
// ANIMATED BOT REPLY
// ========================================

async function animateBotReplyDynamic(reply, timestamp = null, isEmergency = false, messageId = null) {
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) return;

    // Reset stopTyping flag for new animation
    stopTyping = false;

    // Store message ID globally for stop button access
    window.currentMessageId = messageId;

    const messageElement = document.createElement('div');
    messageElement.classList.add('chat-message', 'bot-message');

    const messageContent = document.createElement('div');
    messageContent.classList.add('message-content');
    messageElement.appendChild(messageContent);

    if (timestamp) {
        const timeElement = document.createElement('div');
        timeElement.classList.add('message-time');
        timeElement.textContent = formatTimestamp(timestamp);
        messageElement.appendChild(timeElement);
    }

    chatMessages.appendChild(messageElement);

    // Update position immediately when bot message appears
    updateInputPosition();

    chatMessages.scrollTop = chatMessages.scrollHeight;

    const words = reply.split(' ');
    console.log('🎭 Starting animation with', words.length, 'words');
    let displayedText = '';

    const stopButton = document.getElementById('stop-button');
    const sendButton = document.getElementById('send-button');

    if (stopButton) stopButton.style.display = 'flex';
    if (sendButton) sendButton.style.display = 'none';

    // Hide typing indicator when typing animation starts
    hideTypingIndicator();

    for (let i = 0; i < words.length; i++) {
        if (stopTyping) {
            console.log('🛑 Animation stopped at word', i);
            break;
        }

        const word = words[i];
        if (!word) continue;

        displayedText += word + ' ';

        try {
            messageContent.innerHTML = formatBotReply(displayedText, isEmergency);
        } catch (error) {
            console.warn('Formatting error, using plain text:', error);
            messageContent.textContent = displayedText;
        }

        chatMessages.scrollTop = chatMessages.scrollHeight;
        await new Promise(resolve => setTimeout(resolve, 80));
    }

    console.log('✅ Animation completed, final text length:', displayedText.length);

    // Reset mic input flag after speaking response
    lastInputWasMic = false;

    if (stopButton) stopButton.style.display = 'none';
    if (sendButton) sendButton.style.display = 'flex';


}

// ========================================
// SPEECH RECOGNITION
// ========================================

function initSpeechRecognition() {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        console.warn('Speech recognition not supported in this browser');
        return null;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    let silenceTimeout;
    let lastTranscript = '';

    recognition.onstart = function() {
        isListening = true;
        updateMicButton(true);
    };

    recognition.onresult = function(event) {
        clearTimeout(silenceTimeout);
        silenceTimeout = setTimeout(() => {
            if (isListening) {
                stopSpeechRecognition();
            }
        }, 3000);

        const lastResult = event.results[event.results.length - 1];
        const transcript = lastResult[0].transcript;



        const userInput = document.getElementById('user-input');
        if (userInput) {
            if (lastResult.isFinal) {
                lastTranscript = transcript;
                userInput.value = transcript;
            } else {
                userInput.value = transcript;
                lastTranscript = transcript;
            }
            autoGrowTextarea(userInput);
        }
    };

    recognition.onerror = function(event) {
        console.error('Speech recognition error:', event.error);
        updateMicButton(false);
        isListening = false;
        clearTimeout(silenceTimeout);
    };

    recognition.onend = function() {
        isListening = false;
        updateMicButton(false);
        clearTimeout(silenceTimeout);

        if (lastTranscript) {
            const userInput = document.getElementById('user-input');
            if (userInput) {
                userInput.value = lastTranscript;
                const sendButton = document.getElementById('send-button');
                if (sendButton) {
                    lastInputWasMic = true;
                    sendButton.click();
                }
            }
        }

        // Restart wake word listening after normal voice input ends
        setTimeout(() => {
            if (window.startWakeWordListening) {
                window.startWakeWordListening();
            }
        }, 1000); // Small delay to ensure microphone is released
    };

    return recognition;
}

function startSpeechRecognition() {
    // Stop wake word recognition when starting normal voice input
    if (window.stopWakeWordListening) {
        window.stopWakeWordListening();
    }

    if (!recognition) {
        recognition = initSpeechRecognition();
    }

    if (recognition && !isListening) {
        try {
            recognition.start();
        } catch (error) {
            console.error('Error starting speech recognition:', error);
        }
    }
}

function stopSpeechRecognition() {
    if (recognition && isListening) {
        recognition.stop();
    }
}

function updateMicButton(isActive) {
    const micButton = document.getElementById('mic-button');
    if (micButton) {
        if (isActive) {
            micButton.classList.add('active');
        } else {
            micButton.classList.remove('active');
        }
    }
}

// ========================================
// TEXT-TO-SPEECH
// ========================================

function cleanTextForSpeech(text) {
    if (!text || typeof text !== 'string') return text;

    return text
        .replace(/[:;]/g, '')
        .replace(/["""]/g, '')
        .replace(/[\(\)\[\]{}]/g, '')
        .replace(/[-——]/g, ' ')
        .replace(/[_]/g, ' ')
        .replace(/[\\\/|]/g, '')
        .replace(/[@#$%^&*+=!]/g, '')
        .replace(/[~`]/g, '')
        .replace(/\s+/g, ' ')
        .trim();
}

function speakText(text) {
    return new Promise((resolve, reject) => {
        console.log('🔊 speakText called with text:', text.substring(0, 50) + '...');

        if (!synth) {
            console.warn('Speech synthesis not supported');
            resolve();
            return;
        }

        if (currentUtterance) {
            synth.cancel();
        }

        stopTTS = false;

        let processedText = cleanTextForSpeech(
            text
                .replace(/\s+/g, ' ')
                .replace(/([.!?])\s*([A-Z])/g, '$1 $2')
                .replace(/,\s*/g, ', ')
                .replace(/\s*([.!?])/g, ' $1')
        );

        console.log('🔊 Processed text for speech:', processedText.substring(0, 50) + '...');

        const utterance = new SpeechSynthesisUtterance(processedText);
        const voices = synth.getVoices();

        console.log('🔊 Available voices:', voices.length);

        // Use the first available voice or default
        if (voices.length > 0) {
            utterance.voice = voices[0];
            console.log('🔊 Using voice:', voices[0].name);
        }

        utterance.rate = 0.9;
        utterance.pitch = 1.1;
        utterance.volume = 0.8;

        utterance.onstart = function() {
            console.log('🔊 Speech started');
            updateTTSButton(true);
        };

        utterance.onend = function() {
            console.log('🔊 Speech ended successfully');
            updateTTSButton(false);
            currentUtterance = null;
            resolve();
        };

        utterance.onerror = function(event) {
            console.error('🔊 Speech error:', event.error);
            updateTTSButton(false);
            currentUtterance = null;
            resolve();
        };

        utterance.onboundary = function(event) {
            if (stopTTS) {
                console.log('🔊 Speech stopped by user');
                synth.cancel();
                updateTTSButton(false);
                currentUtterance = null;
                resolve();
            }
        };

        currentUtterance = utterance;
        console.log('🔊 Calling synth.speak()');
        synth.speak(utterance);
    });
}

function stopSpeech() {
    if (synth && currentUtterance) {
        stopTTS = true;
        synth.cancel();
        currentUtterance = null;
        updateTTSButton(false);
    }
}

function updateTTSButton(isActive) {
    const ttsButton = document.getElementById('tts-button');
    if (ttsButton) {
        if (isActive) {
            ttsButton.classList.add('active');
        } else {
            ttsButton.classList.remove('active');
        }
    }
}

function getLastBotMessage() {
    const chatMessages = document.getElementById('chat-messages');
    if (!chatMessages) return null;

    const botMessages = chatMessages.querySelectorAll('.bot-message .message-content');
    if (botMessages.length > 0) {
        return botMessages[botMessages.length - 1].textContent || botMessages[botMessages.length - 1].innerText;
    }
    return null;
}

// ========================================
// TEXTAREA AUTO-GROW
// ========================================

function autoGrowTextarea(textarea) {
    if (!textarea) return;
    textarea.style.height = 'auto';
    const newHeight = Math.min(textarea.scrollHeight, 120);
    textarea.style.height = newHeight + 'px';
}

// ========================================
// FIXED: SEND MESSAGE FUNCTION
// ========================================

// Update your sendMessage function to use the new endpoint
// Updated sendMessage function
async function sendMessage(userMessage = null, currentTopicId = null, currentPdfId = null) {
    let typingTimeout;
    const chatContainer = document.getElementById('chat-container');
    const userInput = document.getElementById('user-input');
    const stopButton = document.getElementById('stop-button');
    const sendButton = document.getElementById('send-button');

    // Reset stop flags for new message
    stopTyping = false;
    stopTTS = false;

    // Prevent multiple sends
    if (isSendingMessage) {
        console.warn('Already sending a message, ignoring duplicate send');
        return;
    }

    // Get user message from input if not provided
    if (!userMessage) {
        userMessage = userInput ? userInput.value.trim() : '';
    }

    // Validate user message
    if (!userMessage) {
        console.warn('No message to send');
        return;
    }

    // Set sending flag
    isSendingMessage = true;

    // Clear input immediately
    userInput.value = '';

    // Show stop button and hide send button immediately after sending
    if (stopButton) stopButton.style.display = 'flex';
    if (sendButton) sendButton.style.display = 'none';

    // Add user message to chat immediately
    appendMessage('user', userMessage);

    // Show typing indicator
    const typingStart = Date.now();
    showTypingIndicator();

    try {
        // Get CSRF token properly
        const csrfToken = getCsrfToken();

        // Get current topic ID from function argument or hidden input
        // `currentTopicId` may be null, so fallback to stored topic from DOM
        const currentTopic = currentTopicId ?? getCurrentTopicId();

        // Prepare request data - match what your Django view expects
        const requestData = {
            'user-input': userMessage,  // Your view expects 'user-input' not 'query'
            'topic_id': currentTopic || '',
            'mode': document.getElementById('selected-mode')?.value || 'fast'
        };

        // Check if we're asking about PDF
        const isPdfQuery = currentPdfId || userMessage.toLowerCase().includes('pdf') ||
                          userMessage.toLowerCase().includes('document');

        if (isPdfQuery && currentTopic) {
            requestData['pdf_id'] = currentPdfId || '';
        }

        console.log('Sending data:', requestData);  // Debug

        // Send to the CORRECT endpoint - use your existing model_call endpoint
        const abortController = new AbortController();
        console.log('Creating AbortController for stream');
        window.currentAbortController = abortController; // Store globally for stop button

        const response = await fetch('/myapp/model_call/?stream=true', {  // Add stream=true
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: new URLSearchParams(requestData).toString(),
            signal: abortController.signal
        });

        if (!response.ok) {
            console.error('Response status:', response.status);
            console.error('Response headers:', response.headers);
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        // Check if response is JSON (for warnings/errors) or streaming
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            // Handle JSON response (warnings, errors, blocks)
            const data = await response.json();
            hideTypingIndicator();

            // Handle blocked account
            if (data.blocked) {
                appendMessage('bot', data.error || 'Your account has been blocked due to violations.', false, new Date().toISOString());
                // Disable input and show block message
                const userInput = document.getElementById('user-input');
                if (userInput) userInput.disabled = true;
                showToast('Your account has been blocked due to repeated violations.', 'error');
                return;
            }

            // Handle warning message
            if (data.warning || data.response) {
                appendMessage('bot', data.response, false, new Date().toISOString());
                // Hide stop button and show send button
                if (stopButton) stopButton.style.display = 'none';
                if (sendButton) sendButton.style.display = 'flex';
                return;
            }

            // Handle other JSON responses
            if (data.error) {
                appendMessage('bot', data.error, false, new Date().toISOString());
                if (stopButton) stopButton.style.display = 'none';
                if (sendButton) sendButton.style.display = 'flex';
                return;
            }
        }

        // Handle streaming response
        const reader = response.body ? response.body.getReader() : null;
        if (!reader) {
            console.warn('Response body not available for streaming, falling back to full text');
            const fallbackText = await response.text();
            hideTypingIndicator();
            appendMessage('bot', fallbackText || 'No streaming response received.', false, new Date().toISOString());
            if (stopButton) stopButton.style.display = 'none';
            if (sendButton) sendButton.style.display = 'flex';
            isSendingMessage = false;
            return;
        }
        const decoder = new TextDecoder();
        let fullResponse = '';
        let messageElement = null;
        let topicId = null;

        // Show stop button
        if (stopButton) stopButton.style.display = 'flex';
        if (sendButton) sendButton.style.display = 'none';

        // Create the message element immediately
        const chatMessages = document.getElementById('chat-messages');
        if (chatMessages) {
            messageElement = document.createElement('div');
            messageElement.classList.add('chat-message', 'bot-message');
            const messageContent = document.createElement('div');
            messageContent.classList.add('message-content');

            messageElement.appendChild(messageContent);
            chatMessages.appendChild(messageElement);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        try {
            let fullText = '';
            let topicId = null;
            let firstChunk = true;
            const TOPIC_ID_REGEX = /\[TOPIC_ID:(\d+)\]/g;

            console.log('Starting stream consumption...');

            while (true) {
                // Check if user pressed stop button
                if (stopTyping) {
                    console.log('🛑 Streaming stopped by user');
                    if (messageElement && messageElement.parentNode) {
                        messageElement.parentNode.removeChild(messageElement);
                        console.log('Removed incomplete message element');
                    }
                    break;
                }

                let done, value;
                try {
                    const result = await reader.read();
                    done = result.done;
                    value = result.value;
                } catch (readError) {
                    console.error('Error reading from stream:', readError);
                    break;
                }

                if (done) break;

                let chunk = '';
                try {
                    chunk = decoder.decode(value, { stream: true });
                } catch (decodeError) {
                    console.error('Error decoding chunk:', decodeError);
                    continue;
                }

                console.log('Received stream chunk:', chunk.slice(0, 200));

                // Append incoming text and extract topic_id marker if present
                fullText += chunk;

                let match;
                while ((match = TOPIC_ID_REGEX.exec(fullText)) !== null) {
                    topicId = match[1];
                }
                fullText = fullText.replace(TOPIC_ID_REGEX, '');

                if (fullText.trim() && messageElement) {
                    const content = messageElement.querySelector('.message-content');
                    if (content) {
                        if (firstChunk) {
                            hideTypingIndicator();
                            firstChunk = false;
                        }

                        content.innerHTML = formatBotReply(fullText);
                        const chatMessages = document.getElementById('chat-messages');
                        if (chatMessages) {
                            chatMessages.scrollTop = chatMessages.scrollHeight;
                        }
                    }
                }
            }

            // Final formatting already applied in real-time above
            // No need for additional formatting here

            // Update the current topic ID if we received one
            if (topicId) {
                setCurrentTopicId(topicId);
                console.log('Updated current topic ID to:', topicId);

                // Update URL with the new topic ID for persistence
                updateUrlParameter('topic_id', topicId);
                console.log('Updated URL with topic ID:', topicId);
            }
        } catch (error) {
            console.error('Streaming error:', error);
            if (error.name === 'AbortError') {
                console.log('Streaming was aborted by user');
                // Reset sending flag for aborted requests
                isSendingMessage = false;
                // Clean up AbortController
                if (window.currentAbortController) {
                    window.currentAbortController = null;
                }
                // Hide stop button and show send button
                if (stopButton) stopButton.style.display = 'none';
                if (sendButton) sendButton.style.display = 'flex';
                return; // Exit gracefully without throwing
            }
            throw error;
        }

        // Response completed successfully

        // Clean up AbortController
        if (window.currentAbortController) {
            window.currentAbortController = null;
        }

        // Hide stop button and show send button
        if (stopButton) stopButton.style.display = 'none';
        if (sendButton) sendButton.style.display = 'flex';

        // The message is already displayed, no need for animateBotReplyDynamic
        // Add timestamp to the message content
        if (messageElement) {
            const messageContent = messageElement.querySelector('.message-content');
            if (messageContent) {
                const timestamp = document.createElement('div');
                timestamp.classList.add('message-time');
                timestamp.textContent = new Date().toLocaleTimeString();
                messageContent.appendChild(timestamp);
            }
        }

        // Update topic if needed - if response has topic_id and it's different from current
        // Since it's streaming, we don't have data.topic_id, so skip for now

    } catch (error) {
        hideTypingIndicator();
        console.error('Full error:', error);

        // Show user-friendly error
        let errorMessage = 'Sorry, I encountered an error. Please try again.';
        if (error.message.includes('401') || error.message.includes('Authentication')) {
            errorMessage = 'Session expired. Please refresh the page and log in again.';
            setTimeout(() => window.location.reload(), 2000);
        } else if (error.message.includes('400')) {
            errorMessage = 'Invalid request format. Please check your input.';
        }

        appendMessage('assistant', errorMessage);
    } finally {
        // Reset sending flag
        isSendingMessage = false;
    }
}

// ========================================
// SIDEBAR FUNCTIONALITY
// ========================================

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const mainContent = document.getElementById('mainContent');

    if (!sidebar || !sidebarToggle || !mainContent) return;

    sidebar.classList.toggle('collapsed');
    sidebarToggle.classList.toggle('shifted');

    const icon = sidebarToggle.querySelector('i');
    if (icon) {
        if (sidebar.classList.contains('collapsed')) {
            icon.classList.remove('fa-chevron-left');
            icon.classList.add('fa-bars');
        } else {
            icon.classList.remove('fa-bars');
            icon.classList.add('fa-chevron-left');
        }
    }
}

// ========================================
// TOAST NOTIFICATION
// ========================================

function showToast(message, type = 'info') {
    const existingToasts = document.querySelectorAll('.custom-toast');
    existingToasts.forEach(toast => toast.remove());
    
    const toast = document.createElement('div');
    toast.className = `custom-toast toast-${type}`;
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        top: 100px;
        right: 20px;
        padding: 12px 20px;
        background: ${type === 'error' ? 'rgba(255, 107, 107, 0.9)' : 
                     type === 'success' ? 'rgba(81, 207, 102, 0.9)' : 
                     type === 'warning' ? 'rgba(255, 193, 7, 0.9)' : 
                     'rgba(51, 154, 240, 0.9)'};
        color: white;
        border-radius: 10px;
        z-index: 10000;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        backdrop-filter: blur(10px);
        animation: slideInRight 0.3s ease, slideOutRight 0.3s ease 2.7s forwards;
        font-size: 0.9em;
        border: 1px solid rgba(255,255,255,0.2);
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        if (toast.parentNode) {
            toast.remove();
        }
    }, 3000);
}

// ========================================
// MODE/UPLOAD BUTTON MANAGEMENT
// ========================================

function initializeModeUploadButton() {
    const modeUploadButton = document.getElementById('mode-upload-button');
    const modeIcon = document.getElementById('mode-icon');
    const uploadMenu = document.getElementById('upload-menu');
    const hiddenModeInput = document.getElementById('selected-mode');
    const modeOptions = document.querySelectorAll('.mode-option');
    
    if (!modeUploadButton || !uploadMenu) return;
    
    let currentMode = hiddenModeInput ? hiddenModeInput.value : 'fast';
    
    function updateMode(mode) {
        currentMode = mode;
        
        if (hiddenModeInput) {
            hiddenModeInput.value = mode;
        }
        
        if (modeIcon) {
            if (mode === 'fast') {
                modeIcon.className = 'fas fa-bolt';
                modeUploadButton.title = 'Fast Response Mode';
            } else {
                modeIcon.className = 'fas fa-brain';
                modeUploadButton.title = 'Deep Analysis Mode';
            }
        }
        
        modeOptions.forEach(option => {
            const checkIcon = option.querySelector('.check-icon');
            if (option.dataset.mode === mode) {
                option.classList.add('active');
                if (checkIcon) {
                    checkIcon.style.display = 'inline-block';
                }
            } else {
                option.classList.remove('active');
                if (checkIcon) {
                    checkIcon.style.display = 'none';
                }
            }
        });
        
        console.log('Mode updated to:', mode);
    }
    
    updateMode(currentMode);
    
    modeUploadButton.addEventListener('click', (e) => {
        e.stopPropagation();
        e.preventDefault();
        
        uploadMenu.classList.toggle('active');
        modeUploadButton.classList.toggle('active');
    });
    
    document.addEventListener('click', (e) => {
        if (!modeUploadButton.contains(e.target) && !uploadMenu.contains(e.target)) {
            uploadMenu.classList.remove('active');
            modeUploadButton.classList.remove('active');
        }
    });
    
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && uploadMenu.classList.contains('active')) {
            uploadMenu.classList.remove('active');
            modeUploadButton.classList.remove('active');
        }
    });
    
    modeOptions.forEach(option => {
        option.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            
            const newMode = option.dataset.mode;
            if (newMode !== currentMode) {
                updateMode(newMode);
                showToast(`Switched to ${newMode === 'fast' ? 'Fast Response' : 'Deep Analysis'} mode`, 'info');
            }
            
            uploadMenu.classList.remove('active');
            modeUploadButton.classList.remove('active');
        });
    });
    
    const uploadOptions = document.querySelectorAll('.upload-menu-item[data-action]');
    uploadOptions.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();

            const action = item.getAttribute('data-action');

            switch(action) {
                case 'image':
                    showToast('Image upload coming soon!', 'info');
                    break;
            }

            uploadMenu.classList.remove('active');
            modeUploadButton.classList.remove('active');
        });
    });
}



// ========================================
// URL PARAMETER HANDLING FOR CHAT PERSISTENCE
// ========================================

function getUrlParameter(name) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(name);
}

function updateUrlParameter(key, value) {
    const url = new URL(window.location);
    if (value) {
        url.searchParams.set(key, value);
    } else {
        url.searchParams.delete(key);
    }
    window.history.replaceState({}, '', url);
}

async function loadChatFromUrl() {
    const topicId = getUrlParameter('topic_id');
    if (topicId && topicId !== 'null' && topicId !== '') {
        console.log('📖 Loading chat for topic ID:', topicId);
        try {
            const response = await fetch(`/myapp/load_chat/${topicId}/`, {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]')?.value || ''
                }
            });

            if (response.ok) {
                const data = await response.json();
                if (data.success && data.messages.length > 0) {
                    console.log('✅ Loaded', data.messages.length, 'messages for topic:', data.topic_title);

                    // Set current topic ID
                    setCurrentTopicId(topicId);

                    // Clear existing messages
                    const chatMessages = document.getElementById('chat-messages');
                    if (chatMessages) {
                        chatMessages.innerHTML = '';
                    }

                    // Load messages
                    data.messages.forEach(msg => {
                        appendMessage(msg.role, msg.content, false, msg.timestamp);
                    });

                    // Update input position since we now have messages
                    updateInputPosition();

                    return true;
                }
            }
        } catch (error) {
            console.error('❌ Error loading chat from URL:', error);
        }
    }
    return false;
}

// ========================================
// DOM CONTENT LOADED - MAIN INITIALIZATION
// ========================================

document.addEventListener('DOMContentLoaded', async function() {
    console.log('🚀 DOMContentLoaded fired - Enhanced chatbot script');

    // ========================================
    // INITIAL STATE SETUP
    // ========================================

    setCurrentTopicId('');

    const chatMessages = document.getElementById('chat-messages');
    if (chatMessages) {
        chatMessages.innerHTML = '';
    }

    const userInput = document.getElementById('user-input');
    if (userInput) {
        userInput.value = '';
        userInput.style.height = '45px';
    }

    // CRITICAL: Set initial state after short delay
    setTimeout(() => {
        console.log('🔄 Setting initial centered state...');
        updateInputPosition();
    }, 200);

    initializeModeUploadButton();

    // ========================================
    // LOAD CHAT FROM URL PARAMETERS
    // ========================================

    // Try to load chat from URL parameters
    const chatLoaded = await loadChatFromUrl();
    if (!chatLoaded) {
        console.log('ℹ️ No valid topic ID in URL or failed to load chat');
    }

    // ========================================
    // EVENT LISTENERS
    // ========================================
    
    const sendButton = document.getElementById('send-button');
    const stopButton = document.getElementById('stop-button');
    const micButton = document.getElementById('mic-button');
    const ttsButton = document.getElementById('tts-button');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarClose = document.getElementById('sidebarClose');
    const profileIndicator = document.getElementById('profile-indicator');
    const profileDropdownMenu = document.getElementById('profile-dropdown-content');
    const logoutButton = document.getElementById('logout-button');

    if (stopButton) {
        stopButton.addEventListener('click', async () => {
            stopTyping = true;
            stopTTS = true;
            stopSpeech();
            stopSpeechRecognition();
            hideTypingIndicator();

            // Reset sending flag so new messages can be sent
            isSendingMessage = false;

            // Abort the current streaming request if it exists
            if (window.currentAbortController) {
                window.currentAbortController.abort();
                window.currentAbortController = null;
                console.log('Streaming request aborted');
            }

            // Call the backend stop generation endpoint
            try {
                const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
                await fetch('/myapp/stop_generation/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken,
                        'X-Requested-With': 'XMLHttpRequest'
                    }
                });
                console.log('Stop generation signal sent to backend');
            } catch (error) {
                console.error('Error sending stop signal to backend:', error);
            }

            // Get the current partial text from the last bot message
            const chatMessages = document.getElementById('chat-messages');
            const lastBotMessage = chatMessages ? chatMessages.querySelector('.bot-message:last-child .message-content') : null;
            const partialText = lastBotMessage ? lastBotMessage.textContent || lastBotMessage.innerText : '';

            // If we have a message ID from the current animation, save the partial text
            if (window.currentMessageId && partialText.trim()) {
                try {
                    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
                    await fetch('/myapp/mark_message_complete/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrfToken,
                            'X-Requested-With': 'XMLHttpRequest'
                        },
                        body: JSON.stringify({
                            message_id: window.currentMessageId,
                            partial_text: partialText.trim()
                        })
                    });
                    console.log('Partial message saved:', partialText.trim());
                } catch (error) {
                    console.error('Error saving partial message:', error);
                }
            }

            appendMessage('bot', 'Processing has been stopped.', false, new Date().toISOString());
            stopButton.style.display = 'none';
            if (sendButton) sendButton.style.display = 'flex';
            if (userInput) userInput.disabled = false;
            if (sendButton) sendButton.disabled = false;

            // Ensure state is reset for next chat request
            stopTyping = false;
            stopTTS = false;
            if (window.currentAbortController) {
                window.currentAbortController = null;
            }
            isSendingMessage = false;
        });
    }

    if (sendButton) {
        sendButton.addEventListener('click', (e) => {
            e.preventDefault();
            sendMessage();
        });
    }

    if (userInput) {
        userInput.addEventListener('keypress', function(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                lastInputWasMic = false;
                sendMessage();
            }
        });

        userInput.addEventListener('input', function() {
            autoGrowTextarea(this);
        });
    }

    if (micButton) {
        micButton.addEventListener('click', () => {
            console.log('🎤 Mic button clicked, isListening:', isListening);
            if (isListening) {
                console.log('🎤 Stopping speech recognition');
                stopSpeechRecognition();
                // Wake word will restart automatically in onend event
            } else {
                console.log('🎤 Starting speech recognition');
                startSpeechRecognition();
            }
        });
    }

    if (ttsButton) {
        ttsButton.addEventListener('click', () => {
            if (currentUtterance) {
                stopSpeech();
            } else {
                const lastBotMessage = getLastBotMessage();
                if (lastBotMessage) {
                    updateTTSButton(true);
                    speakText(lastBotMessage);
                }
            }
        });
    }

    if (!recognition) {
        recognition = initSpeechRecognition();
    }

    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', toggleSidebar);
    }

    if (sidebarClose) {
        sidebarClose.addEventListener('click', toggleSidebar);
    }

    if (profileIndicator && profileDropdownMenu) {
        profileIndicator.addEventListener('click', function(e) {
            e.stopPropagation();
            profileIndicator.classList.toggle('active');
            profileDropdownMenu.classList.toggle('show');
        });

        document.addEventListener('click', function(e) {
            if (!profileIndicator.contains(e.target) && !profileDropdownMenu.contains(e.target)) {
                profileIndicator.classList.remove('active');
                profileDropdownMenu.classList.remove('show');
            }
        });
    }

    if (logoutButton) {
        logoutButton.addEventListener('click', async function() {
            logoutButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i><span>Logging out...</span>';
            logoutButton.disabled = true;

            try {
                await fetch('/myapp/logout/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    credentials: 'include'
                });
                window.location.href = '/myapp/login/';
            } catch (error) {
                console.error('Logout error:', error);
                window.location.href = '/myapp/login/';
            }
        });
    }



    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideInRight {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }

        @keyframes slideOutRight {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(100%); opacity: 0; }
        }

        @keyframes typingPulse {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.7; transform: scale(0.98); }
        }

        .typing-indicator {
            animation: typingPulse 2s ease-in-out infinite;
        }
    `;
    document.head.appendChild(style);

    console.log('✅ All event listeners attached successfully');
});

// ========================================
// FORMAT BOT REPLY WITH MARKDOWN SUPPORT
// ========================================

function formatBotReply(reply, isEmergency = false) {
  if (!reply || typeof reply !== 'string') return '';
  
  // Escape HTML to prevent XSS
  let text = reply
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
  
  // STEP 1: Preserve actual line breaks as markers
  text = text.replace(/\n\n+/g, '<!PARAGRAPH!>');
  text = text.replace(/\n/g, '<!LINEBREAK!>');
  
  // STEP 2: Convert markdown to HTML
  
  // Headers (must be at start of line or after paragraph break)
  text = text.replace(/<!PARAGRAPH!>### (.*?)<!PARAGRAPH!>/g, '<!PARAGRAPH!><h3>$1</h3><!PARAGRAPH!>');
  text = text.replace(/<!PARAGRAPH!>## (.*?)<!PARAGRAPH!>/g, '<!PARAGRAPH!><h2>$1</h2><!PARAGRAPH!>');
  text = text.replace(/<!PARAGRAPH!># (.*?)<!PARAGRAPH!>/g, '<!PARAGRAPH!><h1>$1</h1><!PARAGRAPH!>');
  
  // Bold
  text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  text = text.replace(/__(.+?)__/g, '<strong>$1</strong>');
  
  // Italic
  text = text.replace(/\*([^*\s][^*]*?)\*/g, '<em>$1</em>');
  text = text.replace(/\b_([^_\s][^_]*?)_\b/g, '<em>$1</em>');
  
  // Code blocks
  text = text.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
  
  // Inline code
  text = text.replace(/`([^`]+)`/g, '<code>$1</code>');
  
  // Links
  text = text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  
  // Auto-link URLs
  text = text.replace(/(^|[^"'>])(https?:\/\/[^\s<]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
  
  // Horizontal rules
  text = text.replace(/<!PARAGRAPH!>[\-*]{3,}<!PARAGRAPH!>/g, '<!PARAGRAPH!><hr><!PARAGRAPH!>');
  
  // Blockquotes
  text = text.replace(/<!PARAGRAPH!>&gt; (.+?)<!PARAGRAPH!>/g, '<!PARAGRAPH!><blockquote>$1</blockquote><!PARAGRAPH!>');
  
  // STEP 3: Handle lists as separate paragraphs

  // Numbered lists - convert to separate paragraphs
  text = text.replace(/(?:<!PARAGRAPH!>|<!LINEBREAK!>)?(\d+)\.\s+(.+?)(?=<!LINEBREAK!>|<!PARAGRAPH!>|$)/g,
    function(match, num, content) {
      return `<p>${num}. ${content.trim()}</p>`;
    });

  // Handle numbered lists in continuous text (fallback)
  text = text.replace(/(\d+)\.\s+([^.!?]+[.!?])/g, '<p>$1. $2</p>');

  // Bullet lists - convert to separate paragraphs
  text = text.replace(/(?:<!PARAGRAPH!>|<!LINEBREAK!>)?[\-*]\s+(.+?)(?=<!LINEBREAK!>|<!PARAGRAPH!>|$)/g,
    function(match, content) {
      return `<p>• ${content.trim()}</p>`;
    });

  // Handle bullet lists in continuous text (fallback)
  text = text.replace(/[\-*]\s+([^.!?]+[.!?])/g, '<p>• $1</p>');
  
  // STEP 4: Convert paragraph and line break markers to HTML
  
  // First, split by paragraph markers
  let parts = text.split('<!PARAGRAPH!>').filter(p => p.trim());
  
  // Process each part
  parts = parts.map(part => {
    // If the part contains block elements, handle wrapping of non-block text
    if (part.match(/<(h[1-6]|ol|ul|pre|blockquote|hr|p)/)) {
      // Replace line breaks
      part = part.replace(/<!LINEBREAK!>/g, '<br>');
      // Split by <p> tags and wrap non-<p> parts
      const subparts = part.split(/(<p>.*?<\/p>)/g).filter(s => s.trim());
      const wrapped = subparts.map(sub => {
        if (sub.match(/^<p/)) {
          return sub;
        } else {
          return '<p>' + sub + '</p>';
        }
      });
      return wrapped.join('');
    } else {
      // Convert line breaks to <br>
      part = part.replace(/<!LINEBREAK!>/g, '<br>');
      // Wrap in paragraph if not empty
      if (part.trim()) {
        return '<p>' + part + '</p>';
      }
      return '';
    }
  });
  
  // Join parts
  text = parts.join('\n');
  
  // STEP 5: Clean up any remaining markers and empty elements
  text = text.replace(/<!PARAGRAPH!>/g, '');
  text = text.replace(/<!LINEBREAK!>/g, '<br>');
  text = text.replace(/<p>\s*<\/p>/g, '');
  text = text.replace(/<p><\/p>/g, '');
  
  // STEP 6: Ensure proper spacing around block elements
  text = text.replace(/(<\/(?:ol|ul|blockquote|pre|h[1-6])>)(<(?:ol|ul|blockquote|pre|h[1-6]|p)>)/g, '$1\n$2');
  
  return text;
  function hasEmergencyKeywords(text) {
    const emergencyPatterns = [
      /emergency/i, /urgent/i, /critical/i, /important notice/i,
      /alert/i, /warning/i, /immediate action/i, /security breach/i
    ];
    return emergencyPatterns.some(pattern => pattern.test(text));
  }
}

// Expose globally for chatbot2.js
window.formatBotReply = formatBotReply;