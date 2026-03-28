document.addEventListener('DOMContentLoaded', function() {
    // Get URL parameters
    const urlParams = new URLSearchParams(window.location.search);

    // Get all the necessary elements
    const complaintTextarea = document.getElementById('complaint-sendbox');
    const complaintForm = document.getElementById('complaintsend-form');
    const errorMessageDiv = document.getElementById('errorMessage');
    const successMessageDiv = document.getElementById('successMessage');
    const charCountSpan = document.getElementById('char-count');
    const charCounterDiv = document.querySelector('.char-counter');

    const MAX_CHARS = 1000;

    /**
     * Show message helper function
     */
    function showMessage(element, message, type) {
        if (!element) return;
        element.textContent = message;
        if (type === 'success') {
            element.style.color = '#4CAF50';
            element.style.display = 'block';
        } else if (type === 'error') {
            element.style.color = '#F44336';
            element.style.display = 'block';
        } else {
            element.style.display = 'none';
        }
    }

    /**
     * Character counter for textarea
     */
    if (complaintTextarea && charCountSpan) {
        complaintTextarea.addEventListener('input', function() {
            const currentLength = this.value.length;
            charCountSpan.textContent = currentLength;

            // Prevent exceeding max characters
            if (currentLength > MAX_CHARS) {
                this.value = this.value.substring(0, MAX_CHARS);
                charCountSpan.textContent = MAX_CHARS;
            }

            // Add warning color when approaching limit
            if (currentLength >= MAX_CHARS * 0.9) {
                charCounterDiv.classList.add('warning');
            } else {
                charCounterDiv.classList.remove('warning');
            }
        });
    }

    /**
     * Validate complaint text
     */
    function validateComplaint() {
        const complaint = complaintTextarea.value.trim();

        if (complaint.length === 0) {
            showMessage(errorMessageDiv, 'Please enter your complaint!', 'error');
            complaintTextarea.focus();
            return false;
        }

        if (complaint.length < 10) {
            showMessage(errorMessageDiv, 'Complaint must be at least 10 characters long!', 'error');
            complaintTextarea.focus();
            return false;
        }

        if (complaint.length > MAX_CHARS) {
            showMessage(errorMessageDiv, `Complaint cannot exceed ${MAX_CHARS} characters!`, 'error');
            return false;
        }

        return true;
    }

    /**
     * Form submission handler
     */
    if (complaintForm) {
        complaintForm.addEventListener('submit', function(e) {
            e.preventDefault();

            // Clear previous messages
            showMessage(errorMessageDiv, '', 'none');
            showMessage(successMessageDiv, '', 'none');

            // Validate complaint
            if (!validateComplaint()) {
                return;
            }

            // If validation passes
            showMessage(successMessageDiv, 'Complaint validated! Submitting...', 'success');

            // Uncomment below to actually submit the form
            // this.submit();

            // Or send via AJAX
            /*
            const formData = new FormData(this);
            fetch('/your-complaint-endpoint', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showMessage(successMessageDiv, 'Complaint sent successfully!', 'success');
                    complaintTextarea.value = ''; // Clear textarea
                    charCountSpan.textContent = '0'; // Reset counter
                } else {
                    showMessage(errorMessageDiv, data.message || 'Failed to send complaint', 'error');
                }
            })
            .catch(error => {
                showMessage(errorMessageDiv, 'An error occurred. Please try again.', 'error');
                console.error('Error:', error);
            });
            */
        });
    }

    // Display error or success messages from URL parameters
    if (urlParams.has('error') && errorMessageDiv) {
        showMessage(errorMessageDiv, urlParams.get('error'), 'error');
    } else if (urlParams.has('success') && successMessageDiv) {
        showMessage(successMessageDiv, urlParams.get('success'), 'success');
    }
});