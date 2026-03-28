document.addEventListener('DOMContentLoaded', function() {
    // Get URL parameters
    const urlParams = new URLSearchParams(window.location.search);

    // Get all the necessary elements
    const passwordInput = document.getElementById('password');
    const confirmPasswordInput = document.getElementById('confirm_password');
    const errorMessageDiv = document.getElementById('errorMessage');
    const successMessageDiv = document.getElementById('successMessage');
    const changepassForm = document.querySelector('.changepass-form');
    const passwordStrengthDiv = document.getElementById('password-strength');
    const passwordToggle = document.getElementById('password-toggle');
    const confirmPasswordToggle = document.getElementById('confirm-password-toggle');

    // OTP verification elements
    const otpContainer = document.getElementById('otp-verification-container');
    const verifyOtpButton = document.getElementById('verify-otp-button');
    const otpInput = document.getElementById('otp-input');
    const otpErrorMessageDiv = document.getElementById('otp-error-message');
    const otpSuccessMessageDiv = document.getElementById('otp-success-message');
    const resendOtpLink = document.getElementById('resend-otp-link');
    const countdownTimerSpan = document.getElementById('countdown-timer');

    // Get references to individual password rule elements
    const ruleLength = document.getElementById('rule-length');
    const ruleUppercase = document.getElementById('rule-uppercase');
    const ruleLowercase = document.getElementById('rule-lowercase');
    const ruleNumber = document.getElementById('rule-number');
    const ruleSpecial = document.getElementById('rule-special');

    // Profile dropdown elements
    const profileIndicator = document.getElementById('profile-indicator');
    const profileDropdownMenu = document.getElementById('profile-dropdown-content');
    const logoutButton = document.getElementById('logout-button');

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

    // Password toggle for new password field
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

    // Password match validation
    if (confirmPasswordInput) {
        confirmPasswordInput.addEventListener('input', function() {
            const password = passwordInput.value;
            const confirmPassword = confirmPasswordInput.value;

            if (confirmPassword.length > 0) {
                if (password === confirmPassword) {
                    confirmPasswordInput.style.borderColor = '#4CAF50'; // Green border
                    showMessage(errorMessageDiv, '', 'none');
                } else {
                    confirmPasswordInput.style.borderColor = '#F44336'; // Red border
                }
            } else {
                confirmPasswordInput.style.borderColor = 'rgba(255, 255, 255, 0.3)'; // Default border
            }
        });
    }

    // Validate password match function
    function validatePasswordMatch() {
        const password = passwordInput.value;
        const confirmPassword = confirmPasswordInput.value;

        if (password !== confirmPassword) {
            showMessage(errorMessageDiv, 'Passwords do not match!', 'error');
            return false;
        }
        return true;
    }

    // Validate password strength function
    function validatePasswordStrength() {
        const password = passwordInput.value;

        if (password.length < 8) {
            showMessage(errorMessageDiv, 'Password must be at least 8 characters long!', 'error');
            return false;
        }
        if (!/[A-Z]/.test(password)) {
            showMessage(errorMessageDiv, 'Password must contain at least one uppercase letter!', 'error');
            return false;
        }
        if (!/[a-z]/.test(password)) {
            showMessage(errorMessageDiv, 'Password must contain at least one lowercase letter!', 'error');
            return false;
        }
        if (!/[0-9]/.test(password)) {
            showMessage(errorMessageDiv, 'Password must contain at least one number!', 'error');
            return false;
        }
        if (!/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?~`]/.test(password)) {
            showMessage(errorMessageDiv, 'Password must contain at least one special character!', 'error');
            return false;
        }
        return true;
    }

    // Form submission handler
    if (changepassForm) {
        changepassForm.addEventListener('submit', function(e) {
            // Don't prevent default - let form submit normally
            // e.preventDefault();

            // Clear previous messages
            showMessage(errorMessageDiv, '', 'none');
            showMessage(successMessageDiv, '', 'none');

            // Validate password strength
            if (!validatePasswordStrength()) {
                e.preventDefault();
                return;
            }

            // Validate password match
            if (!validatePasswordMatch()) {
                e.preventDefault();
                return;
            }

            // If all validations pass, form will submit normally
            showMessage(successMessageDiv, 'Password validation passed! Submitting...', 'success');
        });
    }

    // Display error or success messages received from the server via URL parameters
    if (urlParams.has('error') && errorMessageDiv) {
        errorMessageDiv.textContent = urlParams.get('error');
        errorMessageDiv.style.color = 'red';
        errorMessageDiv.style.display = 'block';
    } else if (urlParams.has('success') && successMessageDiv) {
        successMessageDiv.textContent = urlParams.get('success');
        successMessageDiv.style.color = 'green';
        successMessageDiv.style.display = 'block';
    }

    // ==========================================
    // PROFILE DROPDOWN FUNCTIONALITY
    // ==========================================
    if (profileIndicator && profileDropdownMenu) {
        console.log('Profile dropdown initialized'); // Debug log
        
        // Toggle dropdown on profile click
        profileIndicator.addEventListener('click', function(e) {
            e.stopPropagation();
            console.log('Profile clicked'); // Debug log
            profileIndicator.classList.toggle('active');
            profileDropdownMenu.classList.toggle('show');
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function(e) {
            if (!profileIndicator.contains(e.target) && !profileDropdownMenu.contains(e.target)) {
                profileIndicator.classList.remove('active');
                profileDropdownMenu.classList.remove('show');
            }
        });
    } else {
        console.error('Profile dropdown elements not found:', {
            profileIndicator: !!profileIndicator,
            profileDropdownMenu: !!profileDropdownMenu
        });
    }

    // Logout button functionality - Calls logout endpoint then redirects
    if (logoutButton) {
        logoutButton.addEventListener('click', async function() {
            // Show loading state
            logoutButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i><span>Logging out...</span>';
            logoutButton.disabled = true;

            try {
                // Call your Django logout endpoint
                const response = await fetch('/myapp/logout/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    credentials: 'include'
                });

                // Redirect to login page regardless of response
                window.location.href = '/myapp/login/';

            } catch (error) {
                console.error('Logout error:', error);
                // Still redirect to login page even if there's an error
                window.location.href = '/myapp/login/';
            }
        });
    }

    // ==========================================
    // NAVBAR DROPDOWN FUNCTIONALITY
    // ==========================================
    const dropdownNavItem = document.querySelector('.dropdown-nav-item');
    const dropdownTrigger = document.querySelector('.dropdown-trigger');
    const dropdownNavMenu = document.querySelector('.dropdown-nav-menu');

    if (dropdownNavItem && dropdownTrigger && dropdownNavMenu) {
        console.log('Navbar dropdown initialized'); // Debug log
        
        dropdownTrigger.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            console.log('Dropdown trigger clicked'); // Debug log
            dropdownNavItem.classList.toggle('active');
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function(e) {
            if (!dropdownNavItem.contains(e.target)) {
                dropdownNavItem.classList.remove('active');
            }
        });
    }
});