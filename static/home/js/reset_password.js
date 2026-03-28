document.addEventListener('DOMContentLoaded', function() {
    // DOM Elements
    const step1Form = document.getElementById('step1-form');
    const step2Form = document.getElementById('step2-form');
    const step1ErrorMessage = document.getElementById('step1-error-message');
    const step1SuccessMessage = document.getElementById('step1-success-message');
    const step2ErrorMessage = document.getElementById('step2-error-message');
    const step2SuccessMessage = document.getElementById('step2-success-message');
    const resendOtpLink = document.getElementById('resend-otp-link');
    
    // Password toggle for new password
    const newPasswordField = document.getElementById('new-password');
    const newPasswordToggle = document.getElementById('new-password-toggle');
    
    // Get references to individual password rule elements
    const ruleLength = document.getElementById('rule-length');
    const ruleUppercase = document.getElementById('rule-uppercase');
    const ruleLowercase = document.getElementById('rule-lowercase');
    const ruleNumber = document.getElementById('rule-number');
    const ruleSpecial = document.getElementById('rule-special');

    /**
     * Updates the visual status of a password rule.
     * @param {HTMLElement} element The HTML element representing the rule.
     * @param {boolean} condition The condition to check (true for met, false for unmet).
     */
    function updateRuleStatus(element, condition) {
        if (!element) return;
        if (condition) {
            element.classList.add('met-rule');
            element.classList.remove('unmet-rule');
        } else {
            element.classList.add('unmet-rule');
            element.classList.remove('met-rule');
        }
    }

    /**
     * Displays or hides a message in the UI.
     * @param {HTMLElement} element The HTML element to display the message in.
     * @param {string} message The message text.
     * @param {string|null} type The type of message ('success', 'error', or null to hide).
     */
    function showMessage(element, message, type) {
        if (!element) return;
        element.textContent = message;
        if (type === 'success') {
            element.style.color = '#7aff7a'; // Bright green
            element.style.display = 'block';
            element.style.fontWeight = 'bold'; // Make it bold for better visibility
        } else if (type === 'error') {
            element.style.color = '#ff6b6b'; // Red
            element.style.display = 'block';
        } else {
            element.style.display = 'none';
        }
    }

    // Password strength check
    if (newPasswordField) {
        newPasswordField.addEventListener('input', function() {
            const password = newPasswordField.value;
            updateRuleStatus(ruleLength, password.length >= 8);
            updateRuleStatus(ruleUppercase, /[A-Z]/.test(password));
            updateRuleStatus(ruleLowercase, /[a-z]/.test(password));
            updateRuleStatus(ruleNumber, /[0-9]/.test(password));
            updateRuleStatus(ruleSpecial, /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?~`]/g.test(password));
        });
    }

    // Password toggle for new password
    if (newPasswordToggle && newPasswordField) {
        newPasswordToggle.addEventListener('click', function() {
            const type = newPasswordField.getAttribute('type') === 'password' ? 'text' : 'password';
            newPasswordField.setAttribute('type', type);
            // Toggle eye icons for password visibility
            this.querySelector('i').classList.toggle('fa-eye');
            this.querySelector('i').classList.toggle('fa-eye-slash');
        });
    }


    // Countdown Timer Function
    function startCountdown(seconds = 60) {
        const resendLink = document.getElementById('resend-otp-link');
        const countdownSpan = document.getElementById('countdown-timer');
        
        if (!countdownSpan || !resendLink) return;

        let timeLeft = seconds;
        
        // Disable the resend link
        resendLink.style.pointerEvents = 'none';
        resendLink.style.color = '#888';
        resendLink.style.textDecoration = 'none';
        
        // Show countdown timer
        countdownSpan.style.display = 'inline';
        countdownSpan.textContent = `(${timeLeft}s)`;

        const countdownInterval = setInterval(() => {
            timeLeft--;
            countdownSpan.textContent = `(${timeLeft}s)`;

            if (timeLeft <= 0) {
                clearInterval(countdownInterval);
                
                // Re-enable the resend link
                resendLink.style.pointerEvents = 'auto';
                resendLink.style.color = '#8BC34A';
                resendLink.style.textDecoration = 'underline';
                countdownSpan.style.display = 'none';
            }
        }, 1000);
    }

});
