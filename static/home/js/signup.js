document.addEventListener('DOMContentLoaded', function() {
    // Get all the necessary elements
    const passwordInput = document.getElementById('password');
    const confirmPasswordInput = document.getElementById('confirm_password');
    const errorMessageDiv = document.getElementById('errorMessage');
    const successMessageDiv = document.getElementById('successMessage');
    const signupForm = document.getElementById('signupForm');
    const passwordStrengthDiv = document.getElementById('password-strength');
    const passwordToggle = document.getElementById('password-toggle');
    const confirmPasswordToggle = document.getElementById('confirm-password-toggle');
    const input = document.getElementById('Upload_photo');
    const nameEl = document.querySelector('.file-name');
    
    // OTP verification elements (these should be in your signup.html)
    const otpContainer = document.getElementById('otp-verification-container');
    const verifyOtpButton = document.getElementById('verify-otp-button');
    const otpInput = document.getElementById('otp-input');
    const otpErrorMessageDiv = document.getElementById('otp-error-message');
    const otpSuccessMessageDiv = document.getElementById('otp-success-message');
    const resendOtpLink = document.getElementById('resend-otp-link');
    const countdownTimerSpan = document.getElementById('countdown-timer');

    // Store the user's email after successful registration to use for OTP verification
    let userEmailForVerification = '';

    // Get references to individual password rule elements
    const ruleLength = document.getElementById('rule-length');
    const ruleUppercase = document.getElementById('rule-uppercase');
    const ruleLowercase = document.getElementById('rule-lowercase');
    const ruleNumber = document.getElementById('rule-number');
    const ruleSpecial = document.getElementById('rule-special');

    // Name field validation to prevent digits
    const nameInput = document.getElementById('name');
    const nameError = document.getElementById('name-error');

    if (nameInput && nameError) {
        nameInput.addEventListener('keypress', function(e) {
            // Prevent digit keys from being entered
            if (e.key >= '0' && e.key <= '9') {
                e.preventDefault();
                nameError.textContent = 'Digits are not allowed in name.';
                nameError.style.display = 'block';
                setTimeout(() => nameError.style.display = 'none', 2000);
            } else {
                nameError.style.display = 'none';
            }
        });

        nameInput.addEventListener('input', function(e) {
            // Remove any digits that might have been pasted or entered otherwise
            this.value = this.value.replace(/\d/g, '');
        });

        nameInput.addEventListener('paste', function(e) {
            let paste = (e.clipboardData || window.clipboardData).getData('text');
            paste = paste.replace(/\d/g, '');
            this.value = paste;
            e.preventDefault();
        });
    }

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
            element.style.color = '#4CAF50'; // Green
            element.style.display = 'block';
        } else if (type === 'error') {
            element.style.color = '#F44336'; // Red
            element.style.display = 'block';
        } else {
            element.style.display = 'none';
        }
    }

    /**
     * Starts a 60-second countdown for the resend OTP link.
     */
    function startCountdown() {
        let timeLeft = 60;
        resendOtpLink.style.pointerEvents = 'none'; // Disable the link
        resendOtpLink.style.color = '#c0c0c0';
        countdownTimerSpan.style.display = 'inline';

        const countdownInterval = setInterval(() => {
            timeLeft--;
            if (countdownTimerSpan) {
                countdownTimerSpan.textContent = `(${timeLeft}s)`;
            }

            if (timeLeft <= 0) {
                clearInterval(countdownInterval);
                resendOtpLink.style.pointerEvents = 'auto'; // Enable the link
                resendOtpLink.style.color = '#8BC34A';
                if (countdownTimerSpan) {
                    countdownTimerSpan.style.display = 'none';
                }
            }
        }, 1000);
    }

    // Password strength check
    if (passwordInput) {
        passwordInput.addEventListener('input', function() {
            const password = passwordInput.value;
            updateRuleStatus(ruleLength, password.length >= 8);
            updateRuleStatus(ruleUppercase, /[A-Z]/.test(password));
            updateRuleStatus(ruleLowercase, /[a-z]/.test(password));
            updateRuleStatus(ruleNumber, /[0-9]/.test(password));
            updateRuleStatus(ruleSpecial, /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?~`]/g.test(password));
        });
    }

    // Password toggle for signup form
    if (passwordToggle && passwordInput) {
        passwordToggle.addEventListener('click', function() {
            const icon = this.querySelector('i');
            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                passwordInput.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    }

    // Confirm password toggle
    if (confirmPasswordToggle && confirmPasswordInput) {
        confirmPasswordToggle.addEventListener('click', function() {
            const icon = this.querySelector('i');
            if (confirmPasswordInput.type === 'password') {
                confirmPasswordInput.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                confirmPasswordInput.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    }

    // Main signup form submission handler
    if (signupForm) {
        signupForm.addEventListener('submit', function(event) {
            event.preventDefault(); // Prevent default form submission

            // Clear previous messages
            showMessage(errorMessageDiv, '', null);
            showMessage(successMessageDiv, '', null);

            // Client-side password match validation
            if (passwordInput.value !== confirmPasswordInput.value) {
                showMessage(errorMessageDiv, 'Passwords do not match.', 'error');
                return;
            }

            const formData = new FormData(this);
            const data = Object.fromEntries(formData.entries());

            // Add the password confirmation to the data object
            data.confirm_password = confirmPasswordInput.value;

            fetch('assets/php/signup.php', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok ' + response.statusText);
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    // Store the user's email and switch to OTP verification
                    userEmailForVerification = data.email || formData.get('email');
                    showMessage(successMessageDiv, data.message, 'success');
                    
                    // Hide the signup form and show the OTP container
                    signupForm.style.display = 'none';
                    if (otpContainer) {
                        otpContainer.style.display = 'block';
                    }
                } else {
                    showMessage(errorMessageDiv, data.message, 'error');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showMessage(errorMessageDiv, 'An error occurred. Please try again.', 'error');
            });
        });
    }
    
    // OTP Verification Button Listener
    if (verifyOtpButton) {
        verifyOtpButton.addEventListener('click', function() {
            const otp = otpInput.value.trim();

            if (otp.length !== 6) {
                showMessage(otpErrorMessageDiv, 'Please enter a 6-digit OTP.', 'error');
                return;
            }

            // Clear previous messages
            showMessage(otpErrorMessageDiv, '', null);
            showMessage(otpSuccessMessageDiv, '', null);

            fetch('assets/php/verify_otp.php', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ email: userEmailForVerification, otp: otp })
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok ' + response.statusText);
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    showMessage(otpSuccessMessageDiv, data.message, 'success');
                    // Redirect to the login page after a short delay
                    setTimeout(() => {
                        window.location.href = 'login.html';
                    }, 2000);
                } else {
                    showMessage(otpErrorMessageDiv, data.message, 'error');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showMessage(otpErrorMessageDiv, 'An error occurred. Please try again.', 'error');
            });
        });
    }

    // Resend OTP Link Listener
    if (resendOtpLink) {
        resendOtpLink.addEventListener('click', function(event) {
            event.preventDefault();
            showMessage(otpErrorMessageDiv, '', null);
            showMessage(otpSuccessMessageDiv, 'Sending new OTP...', 'success');

            // Disable the resend link during the request
            resendOtpLink.style.pointerEvents = 'none';
            resendOtpLink.style.color = '#888';

            // This fetch call requires a `resend_otp.php` endpoint on your server
            // that will generate a new OTP for the user's email and resend it.
            fetch('assets/php/resend_otp.php', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ email: userEmailForVerification })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showMessage(otpSuccessMessageDiv, data.message, 'success');
                    // Start the countdown timer after successful resend
                    startCountdown(60);
                } else {
                    showMessage(otpErrorMessageDiv, data.message, 'error');
                    // Re-enable the resend link if there's an error
                    resendOtpLink.style.pointerEvents = 'auto';
                    resendOtpLink.style.color = '#8BC34A';
                }
            })
            .catch(error => {
                console.error('Error resending OTP:', error);
                showMessage(otpErrorMessageDiv, 'An error occurred while resending OTP.', 'error');
                // Re-enable the resend link if there's an error
                resendOtpLink.style.pointerEvents = 'auto';
                resendOtpLink.style.color = '#8BC34A';
            });
        });
    }

    // Get URL parameters to display server-side messages and repopulate fields
    const urlParams = new URLSearchParams(window.location.search);
    const previousInput = urlParams.get('previous_input');
    
    if (previousInput) {
        try {
            const parsedInput = JSON.parse(decodeURIComponent(previousInput));
            const nameInput = document.getElementById('name');
            const usernameInput = document.getElementById('username');
            const emailInput = document.getElementById('email');
            const phoneNumberInput = document.getElementById('phone_number');
            if (nameInput) nameInput.value = parsedInput.name || '';
            if (usernameInput) usernameInput.value = parsedInput.username || '';
            if (emailInput) emailInput.value = parsedInput.email || '';
            if (phoneNumberInput) phoneNumberInput.value = parsedInput.phone_number || '';
        } catch (e) {
            console.error("Failed to parse previous input from URL:", e);
        }
    }

    // Display error or success messages received from the server via URL parameters
    if (urlParams.has('error') && errorMessageDiv) {
        errorMessageDiv.textContent = urlParams.get('error');
        errorMessageDiv.style.color = 'red';
    } else if (urlParams.has('success') && successMessageDiv) {
        successMessageDiv.textContent = urlParams.get('success');
        successMessageDiv.style.color = 'green';
    }

    document.getElementById('resend-otp-link').addEventListener('click', function(e) {
    e.preventDefault();
    // Submit a form to the resend_otp endpoint
    const form = document.createElement('form');
    form.method = 'POST';
    form.action = '/myapp/resend_otp/';

    const csrf = document.querySelector('[name=csrfmiddlewaretoken]');
    const email = document.querySelector('[name=email]');

    form.appendChild(csrf.cloneNode(true));
    form.appendChild(email.cloneNode(true));

    document.body.appendChild(form);
    form.submit();

    // Add this to your existing signup.js file
document.addEventListener('DOMContentLoaded', function() {
    const resendOtpLink = document.getElementById('resend-otp-link');

    if (resendOtpLink) {
        resendOtpLink.addEventListener('click', function(e) {
            e.preventDefault();
            alert('Resend OTP functionality will be implemented soon.');
            // The main functionality is now in the HTML template
        });
    }

    document.addEventListener('DOMContentLoaded', function() {
    const resendOtpLink = document.getElementById('resend-otp-link');
    const countdownTimer = document.getElementById('countdown-timer');
    let canResend = true;

    function startCountdown(seconds) {
        let timeLeft = seconds;
        countdownTimer.style.display = 'inline';
        resendOtpLink.style.pointerEvents = 'none';
        resendOtpLink.style.color = 'gray';
        resendOtpLink.style.textDecoration = 'none';
        canResend = false;

        const countdownInterval = setInterval(function() {
            countdownTimer.textContent = `(${timeLeft}s)`;
            timeLeft--;

            if (timeLeft < 0) {
                clearInterval(countdownInterval);
                countdownTimer.style.display = 'none';
                resendOtpLink.style.pointerEvents = 'auto';
                resendOtpLink.style.color = '';
                resendOtpLink.style.textDecoration = 'underline';
                canResend = true;
            }
        }, 1000);
    }

    resendOtpLink.addEventListener('click', function(e) {
        e.preventDefault();

        if (!canResend) {
            return;
        }

        // Create a form dynamically
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = '/myapp/resend_otp/';

        // Add CSRF token
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        const csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrfmiddlewaretoken';
        csrfInput.value = csrfToken;
        form.appendChild(csrfInput);

        // Submit the form
        document.body.appendChild(form);
        form.submit();

        // Start countdown to prevent spam
        startCountdown(60);
    });

    // Start initial countdown
    startCountdown(60);
});
});
});

});
