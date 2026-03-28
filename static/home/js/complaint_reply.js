// Get elements
const complaintTextarea = document.getElementById('complaint-sendbox');
const charCount = document.getElementById('char-count');
const charCounter = document.querySelector('.char-counter');
const errorMessage = document.getElementById('errorMessage');
const successMessage = document.getElementById('successMessage');

const MAX_CHARS = 1000;

// Character counter
if (complaintTextarea && charCount) {
    complaintTextarea.addEventListener('input', function() {
        const currentLength = this.value.length;
        charCount.textContent = currentLength;

        // Update counter styling based on character count
        charCounter.classList.remove('warning', 'danger');

        if (currentLength >= MAX_CHARS) {
            charCounter.classList.add('danger');
            this.value = this.value.substring(0, MAX_CHARS);
            charCount.textContent = MAX_CHARS;
        } else if (currentLength >= MAX_CHARS * 0.9) {
            charCounter.classList.add('warning');
        }
    });
}

// Show message function
function showMessage(element, message, type) {
    if (!element) return;

    // Hide both messages first
    errorMessage.classList.remove('show');
    successMessage.classList.remove('show');
    errorMessage.textContent = '';
    successMessage.textContent = '';

    // Show the appropriate message
    if (type === 'error') {
        errorMessage.textContent = message;
        errorMessage.classList.add('show');
    } else if (type === 'success') {
        successMessage.textContent = message;
        successMessage.classList.add('show');
    }

    // Auto-hide after 5 seconds
    setTimeout(() => {
        element.classList.remove('show');
    }, 5000);
}

// Handle complaint send
function handleComplaintSend() {
    const complaintText = complaintTextarea.value.trim();

    // Validation
    if (!complaintText) {
        showMessage(errorMessage, 'Please enter your reply message.', 'error');
        complaintTextarea.focus();
        return;
    }

    if (complaintText.length < 10) {
        showMessage(errorMessage, 'Reply message must be at least 10 characters long.', 'error');
        complaintTextarea.focus();
        return;
    }

    if (complaintText.length > MAX_CHARS) {
        showMessage(errorMessage, `Reply message must not exceed ${MAX_CHARS} characters.`, 'error');
        complaintTextarea.focus();
        return;
    }

    // Here you would typically send the data to your server
    // For now, we'll simulate a successful submission

    // Simulate API call
    setTimeout(() => {
        showMessage(successMessage, 'Reply sent successfully! The user will be notified.', 'success');

        // Clear form after successful submission
        setTimeout(() => {
            clearForm();
        }, 2000);
    }, 500);

    // You would replace the above with actual API call like:
    /*
    fetch('/api/complaint-reply', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            complaintId: 'COMP-2024-001',
            reply: complaintText,
            adminId: 'ADMIN-001'
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showMessage(successMessage, 'Reply sent successfully!', 'success');
            setTimeout(() => clearForm(), 2000);
        } else {
            showMessage(errorMessage, data.message || 'Failed to send reply.', 'error');
        }
    })
    .catch(error => {
        showMessage(errorMessage, 'An error occurred. Please try again.', 'error');
        console.error('Error:', error);
    });
    */
}

// Clear form function
function clearForm() {
    if (complaintTextarea) {
        complaintTextarea.value = '';
        charCount.textContent = '0';
        charCounter.classList.remove('warning', 'danger');
    }

    errorMessage.classList.remove('show');
    successMessage.classList.remove('show');
    errorMessage.textContent = '';
    successMessage.textContent = '';
}

// Handle Enter key (optional - Ctrl+Enter to submit)
if (complaintTextarea) {
    complaintTextarea.addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            handleComplaintSend();
        }
    });
}

// Auto-resize textarea (optional enhancement)
if (complaintTextarea) {
    complaintTextarea.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = (this.scrollHeight) + 'px';
    });
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Any initialization code can go here
    console.log('Complaint Reply page loaded');
});