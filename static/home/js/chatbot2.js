// ========================================
// CHATBOT2.JS - FIXED - NO DUPLICATE updateInputPosition
// History, Topic & PDF Management
// ========================================

document.addEventListener('DOMContentLoaded', function () {
    console.log('Chatbot2.js loaded - Enhanced UI Ready with Auto-Refresh');

    // ========================================
    // GLOBAL STATE
    // ========================================
    let currentTopicId = '';
    let currentPDFTopicId = null;
    let isDeepAnalysisActive = false;
    let historyRefreshInterval = null;
    let lastHistoryUpdate = Date.now();


    // ========================================
    // REMOVED DUPLICATE - Use global function from chatbot.js
    // The updateInputPosition() function is defined in chatbot.js
    // and exposed globally as window.updateInputPosition
    // ========================================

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
            currentTopicId = topicId || '';
            console.log('Topic ID updated:', topicId);
        }
    }



    function updateURLWithTopic(topicId, topicTitle) {
        // No URL persistence - keep URL clean
        return;
    }



    // ========================================
    // AUTO-REFRESH CHAT HISTORY WITH AJAX
    // ========================================

    function startHistoryAutoRefresh() {
        // Initial load
        refreshChatHistory();
        
        // Set up periodic refresh every 30 seconds
        historyRefreshInterval = setInterval(() => {
            refreshChatHistory();
        }, 30000); // 30 seconds
        
        console.log('Auto-refresh started: History will update every 30 seconds');
    }

    function stopHistoryAutoRefresh() {
        if (historyRefreshInterval) {
            clearInterval(historyRefreshInterval);
            historyRefreshInterval = null;
            console.log('Auto-refresh stopped');
        }
    }

    async function tryAlternativeEndpoint() {
        try {
            console.log('Trying /myapp/api/chat/topics/ endpoint...');
            const response = await fetch('/myapp/api/chat/topics/', {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Content-Type': 'application/json'
                },
                credentials: 'include'
            });

            if (response.ok) {
                const data = await response.json();
                if (data.success && data.topics && Array.isArray(data.topics)) {
                    console.log(`Loaded ${data.topics.length} topics from alternative endpoint`);
                    updateHistorySidebar(data.topics);
                    lastHistoryUpdate = Date.now();
                    return true;
                }
            }
        } catch (error) {
            console.error('Alternative endpoint also failed:', error);
        }
        
        showEmptyHistoryState();
        return false;
    }

    function showEmptyHistoryState() {
        const chatHistory = document.getElementById('chatHistory');
        if (chatHistory) {
            chatHistory.innerHTML = `
                <div class="no-results">
                    <i class="fas fa-comment-slash"></i>
                    <div>No chat history yet</div>
                    <small style="color: rgba(255,255,255,0.5); margin-top: 5px;">
                        Start a conversation to see it here
                    </small>
                </div>
            `;
        }
    }

    async function refreshChatHistory() {
        try {
            console.log('Fetching chat history from API...');
            const response = await fetch('/myapp/api/chat/history/', {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Content-Type': 'application/json'
                },
                credentials: 'include'
            });

            if (!response.ok) {
                console.error(`Server responded with ${response.status}: ${response.statusText}`);
                
                if (response.status === 500 || response.status === 404) {
                    console.log('Trying alternative endpoint...');
                    return await tryAlternativeEndpoint();
                }
                
                throw new Error(`HTTP ${response.status}`);
            }

            const data = await response.json();

            if (data.success && data.topics && Array.isArray(data.topics)) {
                console.log(`Loaded ${data.topics.length} topics from API`);
                updateHistorySidebar(data.topics);
                lastHistoryUpdate = Date.now();
                return true;
            } else {
                console.warn('API returned success=false:', data.error || 'Unknown error');
                showEmptyHistoryState();
                return false;
            }

        } catch (error) {
            console.error('Error refreshing chat history:', error);
            
            if (error.message.includes('404') || error.message.includes('500')) {
                console.log('API endpoint not available yet. Using placeholder.');
                showEmptyHistoryState();
                stopHistoryAutoRefresh();
            }
            
            return false;
        }
    }

    function updateHistorySidebar(topics) {
        const chatHistory = document.getElementById('chatHistory');
        if (!chatHistory) return;

        const currentScrollPosition = chatHistory.scrollTop;
        const currentTopicId = getCurrentTopicId();

        chatHistory.innerHTML = '';

        if (!topics || topics.length === 0) {
            showEmptyHistoryState();
            return;
        }

        const today = new Date();
        const yesterday = new Date(today);
        yesterday.setDate(yesterday.getDate() - 1);
        const lastWeek = new Date(today);
        lastWeek.setDate(lastWeek.getDate() - 7);

        const grouped = {
            today: [],
            yesterday: [],
            lastWeek: [],
            older: []
        };

        topics.forEach(topic => {
            const topicDate = new Date(topic.created_at);
            if (isSameDay(topicDate, today)) {
                grouped.today.push(topic);
            } else if (isSameDay(topicDate, yesterday)) {
                grouped.yesterday.push(topic);
            } else if (topicDate > lastWeek) {
                grouped.lastWeek.push(topic);
            } else {
                grouped.older.push(topic);
            }
        });

        if (grouped.today.length > 0) {
            appendHistorySection('Today', grouped.today, chatHistory);
        }
        if (grouped.yesterday.length > 0) {
            appendHistorySection('Yesterday', grouped.yesterday, chatHistory);
        }
        if (grouped.lastWeek.length > 0) {
            appendHistorySection('Last 7 Days', grouped.lastWeek, chatHistory);
        }
        if (grouped.older.length > 0) {
            appendHistorySection('Older', grouped.older, chatHistory);
        }

        chatHistory.scrollTop = currentScrollPosition;
        highlightCurrentTopic();
    }

    function appendHistorySection(title, topics, container) {
        const section = document.createElement('div');
        section.className = 'history-section';

        const sectionTitle = document.createElement('div');
        sectionTitle.className = 'history-section-title';
        sectionTitle.textContent = title;
        section.appendChild(sectionTitle);

        topics.forEach(topic => {
            const historyItem = createHistoryItem(topic);
            section.appendChild(historyItem);
        });

        container.appendChild(section);
    }

    function createHistoryItem(topic) {
        const historyItem = document.createElement('div');
        historyItem.className = 'history-item';
        historyItem.dataset.chatId = topic.id;

        const time = formatTopicTime(topic.created_at);
        const title = topic.title || 'Untitled Chat';

        historyItem.innerHTML = `
            <i class="fas fa-comment"></i>
            <div class="history-item-text">${escapeHtml(title)}</div>
            <div class="history-item-time">${time}</div>
        `;

        historyItem.addEventListener('click', function() {
            const clickedTopicId = this.dataset.chatId;
            console.log('Loading topic:', clickedTopicId);

            setCurrentTopicId(clickedTopicId);
            highlightCurrentTopic();
            loadChatMessages(clickedTopicId);
        });

        return historyItem;
    }

    function formatTopicTime(timestamp) {
        const date = new Date(timestamp);
        const hours = date.getHours();
        const minutes = date.getMinutes();
        const ampm = hours >= 12 ? 'PM' : 'AM';
        const displayHours = hours % 12 || 12;
        const displayMinutes = minutes < 10 ? '0' + minutes : minutes;
        return `${displayHours}:${displayMinutes} ${ampm}`;
    }

    function isSameDay(date1, date2) {
        return date1.getFullYear() === date2.getFullYear() &&
               date1.getMonth() === date2.getMonth() &&
               date1.getDate() === date2.getDate();
    }

    // ========================================
    // LISTEN FOR NEW TOPICS FROM chatbot.js
    // ========================================

    document.addEventListener('topicUpdated', function(e) {
        console.log('Topic update event received:', e.detail);
        
        refreshChatHistory();
        
        if (e.detail.topicId) {
            setCurrentTopicId(e.detail.topicId);
            highlightCurrentTopic();
        }
    });

    // ========================================
    // ANALYSIS STATUS INDICATOR
    // ========================================

    function showAnalysisStatus(text, duration = 0) {
        const statusEl = document.getElementById('analysisStatus');
        const textEl = document.getElementById('analysisStatusText');

        if (statusEl && textEl) {
            textEl.textContent = text;
            statusEl.classList.add('active');
            isDeepAnalysisActive = true;

            if (duration > 0) {
                setTimeout(() => {
                    hideAnalysisStatus();
                }, duration);
            }
        }
    }

    function hideAnalysisStatus() {
        const statusEl = document.getElementById('analysisStatus');
        if (statusEl) {
            statusEl.classList.remove('active');
            isDeepAnalysisActive = false;
        }
    }

    // ========================================
    // PDF PROCESSING OVERLAY
    // ========================================

    function setProcessingUploadLabel(label) {
        const uploadStep = document.querySelector('.pdf-processing-step[data-step="upload"] .processing-step-text');
        if (uploadStep) {
            uploadStep.textContent = label;
        }
    }

function showProcessingOverlay(uploadLabel = 'Uploading file...', fileType = 'Document') {
        const overlay = document.getElementById('pdfProcessingOverlay');
        if (overlay) {
        setProcessingUploadLabel(uploadLabel);
        
        const titleEl = document.getElementById('processingTitle');
        if (titleEl) {
            titleEl.textContent = `Processing ${fileType}`;
        }
        
        overlay.classList.add('active');
            resetProcessingSteps();
        }
    }

    function hideProcessingOverlay() {
        const overlay = document.getElementById('pdfProcessingOverlay');
        if (overlay) {
            overlay.classList.remove('active');
        }
    }

    function resetProcessingSteps() {
        const steps = document.querySelectorAll('.pdf-processing-step');
        steps.forEach(step => {
            step.classList.remove('active', 'complete');
            const icon = step.querySelector('i');
            icon.className = 'fas fa-circle';
        });
    }

    function updateProcessingStep(stepName, status = 'active') {
        const step = document.querySelector(`.pdf-processing-step[data-step="${stepName}"]`);
        if (!step) return;

        const icon = step.querySelector('i');

        if (status === 'active') {
            step.classList.add('active');
            step.classList.remove('complete');
            icon.className = 'fas fa-circle-notch fa-spin';
        } else if (status === 'complete') {
            step.classList.remove('active');
            step.classList.add('complete');
            icon.className = 'fas fa-check-circle';
        }
    }

    // ========================================
    // PDF UPLOAD WITH AUTO DEEP ANALYSIS
    // ========================================

    function initializePDFUpload() {
        const pdfUploadInput = document.getElementById('pdfUploadInput');
        const docxUploadInput = document.getElementById('docxUploadInput');
        const pdfMenuItem = document.querySelector('.upload-menu-item[data-action="pdf"]');
        const docxMenuItem = document.querySelector('.upload-menu-item[data-action="docx"]');

        // PDF Upload
        if (pdfMenuItem) {
            pdfMenuItem.addEventListener('click', function() {
                console.log('PDF upload triggered from menu');
                pdfUploadInput.click();
            });
        }

        if (pdfUploadInput) {
            pdfUploadInput.addEventListener('change', handlePDFUpload);
        }

        // DOCX Upload
        if (docxMenuItem) {
            docxMenuItem.addEventListener('click', function() {
                console.log('DOCX upload triggered from menu');
                docxUploadInput.click();
            });
        }

        if (docxUploadInput) {
            docxUploadInput.addEventListener('change', handleDocxUpload);
        }

        console.log('PDF and DOCX upload initialized');
    }

    function handlePDFUpload(e) {
        const file = e.target.files[0];
        if (file) {
            uploadAndAnalyzePDF(file);
            e.target.value = '';
        }
    }

    function handleDocxUpload(e) {
        const file = e.target.files[0];
        if (file) {
            uploadAndAnalyzeDocx(file);
            e.target.value = '';
        }
    }

    async function uploadAndAnalyzePDF(file) {
        if (!file.type.includes('pdf')) {
            showToast('Please select a PDF file', 'error');
            return;
        }

        if (file.size > 20 * 1024 * 1024) {
            showToast('File too large (max 20MB)', 'error');
            return;
        }

        console.log('Starting PDF upload and analysis:', file.name);

        showProcessingOverlay('Uploading PDF...', 'PDF');
        updateProcessingStep('upload', 'active');

        const formData = new FormData();
        formData.append('pdf_file', file);

        const currentTopic = getCurrentTopicId();
        if (currentTopic) {
            formData.append('topic_id', currentTopic);
        }

        try {
            const response = await fetch('/myapp/api/pdf/upload/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCSRFToken(),
                },
                body: formData
            });

            updateProcessingStep('upload', 'complete');
            updateProcessingStep('extract', 'active');

            await new Promise(resolve => setTimeout(resolve, 500));

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `Upload failed (${response.status})`);
            }

            if (!data.success) {
                throw new Error(data.error || 'Upload failed');
            }

            updateProcessingStep('extract', 'complete');
            updateProcessingStep('analyze', 'active');

            console.log('PDF uploaded successfully:', {
                topicId: data.topic_id,
                filename: data.filename,
                pages: data.pages
            });

            currentPDFTopicId = data.topic_id;
            setCurrentTopicId(data.topic_id);

            await refreshChatHistory();

            await new Promise(resolve => setTimeout(resolve, 2000));

            updateProcessingStep('analyze', 'complete');
            updateProcessingStep('complete', 'active');

            await new Promise(resolve => setTimeout(resolve, 500));
            updateProcessingStep('complete', 'complete');

            setTimeout(() => {
                hideProcessingOverlay();
            }, 1000);

            // Use the global appendMessage from chatbot.js
            if (window.appendMessage) {
                const uploadMsg = `PDF Uploaded & Analyzed\n\nFile: ${data.filename}\nPages: ${data.pages}\nAnalysis: Complete\n\n${data.key_findings_count > 0 ? `Key Findings: ${data.key_findings_count} security-related items detected\n` : ''}I've analyzed this document using Deep Analysis Mode. You can now ask questions about the content.`;

                window.appendMessage('bot', uploadMsg, true);
                addModeBadgeToLastMessage('deep', data.filename);
            }

            showAnalysisStatus(`Deep Analysis Active: ${data.filename}`);
            showToast('PDF analyzed successfully!', 'success');

            return true;

        } catch (error) {
            console.error('PDF upload error:', error);
            hideProcessingOverlay();
            showToast('Upload failed: ' + error.message, 'error');

            if (window.appendMessage) {
                window.appendMessage('bot', `Failed to upload PDF: ${error.message}`);
            }

            return false;
        }
    }

    // ========================================
    // UPLOAD AND ANALYZE DOCX
    // ========================================

    async function uploadAndAnalyzeDocx(file) {
        const validTypes = ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/msword'];
        if (!validTypes.includes(file.type)) {
            showToast('Please select a DOCX or DOC file', 'error');
            return;
        }

        if (file.size > 20 * 1024 * 1024) {
            showToast('File too large (max 20MB)', 'error');
            return;
        }

        console.log('Starting DOCX upload and analysis:', file.name);

        showProcessingOverlay('Uploading DOCX...', 'DOCX');
        updateProcessingStep('upload', 'active');

        const formData = new FormData();
        formData.append('docx_file', file);

        const currentTopic = getCurrentTopicId();
        if (currentTopic) {
            formData.append('topic_id', currentTopic);
        }

        try {
            const response = await fetch('/myapp/api/docx/upload/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCSRFToken(),
                },
                body: formData
            });

            updateProcessingStep('upload', 'complete');
            updateProcessingStep('extract', 'active');

            await new Promise(resolve => setTimeout(resolve, 500));

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `Upload failed (${response.status})`);
            }

            if (!data.success) {
                throw new Error(data.error || 'Upload failed');
            }

            updateProcessingStep('extract', 'complete');
            updateProcessingStep('analyze', 'active');

            console.log('DOCX uploaded successfully:', {
                topicId: data.topic_id,
                filename: data.filename,
                pages: data.pages
            });

            currentPDFTopicId = data.topic_id;
            setCurrentTopicId(data.topic_id);

            await refreshChatHistory();

            await new Promise(resolve => setTimeout(resolve, 2000));

            updateProcessingStep('analyze', 'complete');
            updateProcessingStep('complete', 'active');

            await new Promise(resolve => setTimeout(resolve, 500));
            updateProcessingStep('complete', 'complete');

            setTimeout(() => {
                hideProcessingOverlay();
            }, 1000);

            // Use the global appendMessage from chatbot.js
            if (window.appendMessage) {
                const uploadMsg = `DOCX Uploaded & Analyzed\n\nFile: ${data.filename}\nPages: ${data.pages}\nAnalysis: Complete\n\n${data.key_findings_count > 0 ? `Key Findings: ${data.key_findings_count} security-related items detected\n` : ''}I've analyzed this document using Deep Analysis Mode. You can now ask questions about the content.`;

                window.appendMessage('bot', uploadMsg, true);
                addModeBadgeToLastMessage('deep', data.filename);
            }

            showAnalysisStatus(`Deep Analysis Active: ${data.filename}`);
            showToast('DOCX analyzed successfully!', 'success');

            return true;

        } catch (error) {
            console.error('DOCX upload error:', error);
            hideProcessingOverlay();
            showToast('Upload failed: ' + error.message, 'error');

            if (window.appendMessage) {
                window.appendMessage('bot', `Failed to upload DOCX: ${error.message}`);
            }

            return false;
        }
    }

    // ========================================
    // ASK ABOUT PDF
    // ========================================

    async function askAboutPDF(question, topicId) {
        if (!topicId) {
            showToast('No PDF topic found', 'error');
            return null;
        }

        console.log('Asking about PDF:', question);
        showAnalysisStatus('Analyzing with Deep Mode...', 0);

        try {
            const response = await fetch(`/myapp/api/pdf/ask/${topicId}/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCSRFToken(),
                },
                body: JSON.stringify({
                    message: question,
                    mode: 'auto'
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `Analysis failed (${response.status})`);
            }

            if (!data.success) {
                throw new Error(data.error || 'Analysis failed');
            }

            console.log('PDF analysis complete:', {
                mode: data.mode_used,
                hasPdf: data.has_pdf_content,
                filename: data.pdf_filename
            });

            hideAnalysisStatus();
            return data;

        } catch (error) {
            console.error('PDF analysis error:', error);
            hideAnalysisStatus();
            showToast('Analysis failed: ' + error.message, 'error');
            return null;
        }
    }

    // ========================================
    // MESSAGE DISPLAY WITH MODE BADGES
    // ========================================

    function addModeBadgeToLastMessage(mode, pdfFilename = null) {
        const messages = document.querySelectorAll('.chat-message.bot-message');
        if (messages.length === 0) return;

        const lastMessage = messages[messages.length - 1];
        const messageContent = lastMessage.querySelector('.message-content');

        if (!messageContent) return;

        const modeBadge = document.createElement('span');
        modeBadge.className = `message-mode-badge mode-badge-${mode}`;
        modeBadge.innerHTML = mode === 'deep'
            ? '<i class="fas fa-brain"></i> Deep Analysis'
            : '<i class="fas fa-bolt"></i> Fast Mode';

        if (pdfFilename) {
            const pdfBadge = document.createElement('div');
            pdfBadge.className = 'pdf-info-badge';
            pdfBadge.innerHTML = `<i class="fas fa-file-pdf"></i> ${pdfFilename}`;
            messageContent.appendChild(pdfBadge);
        }

        messageContent.appendChild(modeBadge);
    }

    // ========================================
    // INTEGRATION WITH MAIN CHAT
    // ========================================

    document.addEventListener('chatMessageSending', async function(e) {
        const message = e.detail.message;
        const topicId = getCurrentTopicId();

        if (topicId && currentPDFTopicId === topicId) {
            console.log('Topic has PDF, using PDF analysis endpoint');
            e.preventDefault();

            const result = await askAboutPDF(message, topicId);

            if (result) {
                document.dispatchEvent(new CustomEvent('pdfResponseReceived', {
                    detail: {
                        message: message,
                        response: result.response,
                        mode: result.mode_used,
                        pdfFilename: result.pdf_filename
                    }
                }));
            }
        }
    });

    // ========================================
    // SIDEBAR TOPIC MANAGEMENT
    // ========================================

    function highlightCurrentTopic() {
        const currentId = getCurrentTopicId();
        const allItems = document.querySelectorAll('.history-item');

        allItems.forEach(item => {
            if (item.dataset.chatId === currentId) {
                item.style.background = 'rgba(0, 120, 255, 0.3)';
                item.style.borderLeft = '3px solid #0078ff';
            } else {
                item.style.background = 'rgba(255,255,255,0.05)';
                item.style.borderLeft = 'none';
            }
        });
    }

    // ========================================
    // LOAD CHAT MESSAGES
    // ========================================

    function loadChatMessages(topicId) {
        if (!topicId) return;

        console.log('Loading messages for topic:', topicId);

        fetch('/myapp/load_chat/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCSRFToken(),
            },
            body: JSON.stringify({
                topic_id: topicId
            })
        })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                return response.json().catch(() => {
                    throw new Error('Server returned invalid JSON response');
                });
            })
        .then(data => {
            if (!data || typeof data !== 'object') {
                throw new Error('Invalid response from server');
            }
            if (!('success' in data) || !data.success) {
                throw new Error(data.error || 'Request failed');
            }
            if (!('messages' in data) || !Array.isArray(data.messages)) {
                throw new Error('Invalid messages format');
            }

            console.log('Loaded messages:', data.messages.length);

                const chatMessages = document.getElementById('chat-messages');
                if (chatMessages) {
                    chatMessages.innerHTML = '';

                // Remove duplicates based on content and timestamp
                const uniqueMessages = data.messages.filter((msg, index, self) =>
                    index === self.findIndex(m =>
                        m.content === msg.content &&
                        (m.timestamp || m.created_at) === (msg.timestamp || msg.created_at) &&
                        m.role === msg.role
                    )
                );

                console.log('After deduplication:', uniqueMessages.length, 'unique messages');

                // Sort messages by timestamp to ensure proper chronological order
                const sortedMessages = uniqueMessages.sort((a, b) => {
                    const timeA = new Date(a.timestamp || a.created_at || 0);
                    const timeB = new Date(b.timestamp || b.created_at || 0);
                    return timeA - timeB;
                });

                sortedMessages.forEach(msg => {
                    const sender = msg.role === 'user' ? 'user' : 'bot';
                    if (window.appendMessage) {
                        // Apply formatting to bot messages when loading from history
                        if (sender === 'bot' && window.formatBotReply) {
                            const formattedContent = window.formatBotReply(msg.content);
                            window.appendMessage(sender, formattedContent, true, msg.timestamp);
                        } else {
                            // Remove timestamp for user messages
                            window.appendMessage(sender, msg.content, false);
                        }
                    }
                });

                    chatMessages.scrollTop = chatMessages.scrollHeight;

                    // Use the global updateInputPosition from chatbot.js
                    if (window.updateInputPosition) {
                        window.updateInputPosition();
                    }
                }

                highlightCurrentTopic();
                checkTopicForPDF(topicId);
            })
            .catch(error => {
                console.error('Error loading chat:', error);
                showToast('Failed to load conversation', 'error');
            });
    }

    async function checkTopicForPDF(topicId) {
        try {
            const response = await fetch(`/myapp/api/pdf/list/${topicId}/`);
            const data = await response.json();

            if (data.success && data.pdfs && data.pdfs.length > 0) {
                const latestPDF = data.pdfs[0];
                currentPDFTopicId = topicId;
                showAnalysisStatus(`PDF Active: ${latestPDF.filename}`);
                console.log('Topic has PDF:', latestPDF.filename);
            } else {
                currentPDFTopicId = null;
                hideAnalysisStatus();
            }
        } catch (error) {
            console.error('Error checking for PDFs:', error);
        }
    }

    // ========================================
    // NEW CHAT BUTTON - CLEAR URL AND RELOAD
    // ========================================

    const newChatBtn = document.getElementById('newChatBtn');
    if (newChatBtn) {
        newChatBtn.addEventListener('click', function () {
            console.log('Starting new chat - clearing URL and reloading');

            // Clear topic state
            setCurrentTopicId('');

            // Clear URL to show clean state
            updateURLWithTopic('', '');

            // Clear chat messages
            const chatMessages = document.getElementById('chat-messages');
            if (chatMessages) {
                chatMessages.innerHTML = '';
            }

            const userInput = document.getElementById('user-input');
            if (userInput) {
                userInput.value = '';
            }

            // Use the global updateInputPosition from chatbot.js
            if (window.updateInputPosition) {
                window.updateInputPosition();
            }

            // Hide any analysis status
            hideAnalysisStatus();

            console.log('New chat initialized - URL cleared');
        });
    }

    // ========================================
    // SEARCH FUNCTIONALITY
    // ========================================

    const searchHistory = document.getElementById('searchHistory');
    if (searchHistory) {
        searchHistory.addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase().trim();
            const items = document.querySelectorAll('.history-item');

            items.forEach(item => {
                const text = item.querySelector('.history-item-text')?.textContent.toLowerCase();
                item.style.display = (searchTerm === '' || text?.includes(searchTerm)) ? 'flex' : 'none';
            });
        });
    }

    // ========================================
    // UTILITY FUNCTIONS
    // ========================================

    function cleanResponseText(text) {
        if (!text) return text;
        return text
            .replace(/\r\n/g, '\n')
            .replace(/\r/g, '\n')
            .replace(/\n{3,}/g, '\n\n')
            .replace(/[ \t]{2,}/g, ' ')
            .trim();
    }

    function formatTimestamp(timestampString) {
        const date = new Date(timestampString);
        let hours = date.getHours();
        const minutes = date.getMinutes();
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12 || 12;
        const strMinutes = minutes < 10 ? '0' + minutes : minutes;
        return `${hours}:${strMinutes} ${ampm}`;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function getCSRFToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }

    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            padding: 12px 20px;
            background: ${type === 'error' ? '#ff6b6b' : type === 'success' ? '#51cf66' : '#339af0'};
            color: white;
            border-radius: 5px;
            z-index: 10000;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            animation: slideIn 0.3s ease;
        `;

        document.body.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // ========================================
    // EXPOSE FUNCTIONS GLOBALLY
    // ========================================

    window.askAboutPDF = askAboutPDF;
    window.showAnalysisStatus = showAnalysisStatus;
    window.hideAnalysisStatus = hideAnalysisStatus;
    window.refreshChatHistory = refreshChatHistory;
    window.uploadAndAnalyzePDF = uploadAndAnalyzePDF;
    window.uploadAndAnalyzeDocx = uploadAndAnalyzeDocx;

    // ========================================
    // INITIALIZATION - FRESH CHAT ON LOAD
    // ========================================

    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes slideOut {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(100%); opacity: 0; }
        }
    `;
    document.head.appendChild(style);

    setTimeout(() => {
        initializePDFUpload();
        setCurrentTopicId('');
        
        const chatMessages = document.getElementById('chat-messages');
        if (chatMessages) {
            chatMessages.innerHTML = '';
        }
        
        const userInput = document.getElementById('user-input');
        if (userInput) {
            userInput.value = '';
        }
        
        // Use the global updateInputPosition from chatbot.js
        if (window.updateInputPosition) {
            window.updateInputPosition();
        }
        
        startHistoryAutoRefresh();

        console.log('Chatbot2.js fully initialized - Fresh chat ready with auto-refresh');
    }, 500);

    window.addEventListener('beforeunload', function() {
        stopHistoryAutoRefresh();
    });

    console.log('Chatbot2.js loaded - Auto-refresh enabled');
});


