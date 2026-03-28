// Function to update the profile indicator in the UI
function updateProfileIndicator(loggedIn, username = 'Guest') {
    const profileIndicator = document.getElementById('profile-indicator');
    const profileUsernameSpan = document.getElementById('profile-username');
    const profileIcon = profileIndicator ? profileIndicator.querySelector('i') : null;

    // Check if essential profile elements exist on the page
    if (!profileIndicator || !profileUsernameSpan || !profileIcon) {
        return;
    }

    if (loggedIn) {
        profileUsernameSpan.textContent = username;
        profileIndicator.style.display = 'flex'; // Ensure the indicator is visible
        profileIndicator.title = `Logged in as ${username}`; // Add a tooltip for user information
        profileIcon.style.color = '#8BC34A'; // Set icon color to green for logged in state
    } else {
        profileUsernameSpan.textContent = 'Guest';
        profileIndicator.title = 'Not logged in'; // Add a tooltip for guest state
        profileIcon.style.color = '#FFC107'; // Set icon color to yellow for guest state
    }
}

// Function to handle password reset
function handlePasswordReset() {
    const resetLink = document.getElementById('reset-password-link');
    if (resetLink) {
        resetLink.addEventListener('click', function(event) {
            event.preventDefault(); // Prevent default link behavior
            
            // Prompt user for email or username
            const userIdentifier = prompt("Please enter your email or username to reset your password:");
            
            if (userIdentifier) {
                // Send request to server to initiate password reset
                fetch('assets/php/reset_password.php', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ user_identifier: userIdentifier })
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! Status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    if (data.success) {
                        // Redirect to reset password page
                        window.location.href = 'reset_password.html';
                    } else {
                        alert("Error: " + data.message);
                    }
                })
                .catch(error => {
                    console.error('Error during password reset request:', error);
                    alert("An error occurred while processing your request. Please try again.");
                });
            }
        });
    }
}

// --- OTP Countdown Timer Functions ---
function startLoginCountdown(seconds = 60) {
    const resendLink = document.getElementById('resend-login-otp-link');
    const countdownSpan = document.getElementById('login-countdown-timer');
    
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

// --- On Page Load: Check Login Status and Update UI ---
document.addEventListener('DOMContentLoaded', function() {
    // Existing password toggle logic
    const passwordField = document.getElementById('password');
    const passwordToggle = document.getElementById('password-toggle');

    if (passwordToggle && passwordField) {
        passwordToggle.addEventListener('click', function() {
            const type = passwordField.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordField.setAttribute('type', type);
            // Toggle eye icons for password visibility
            this.querySelector('i').classList.toggle('fa-eye');
            this.querySelector('i').classList.toggle('fa-eye-slash');
        });
    }

    // OTP Elements
    const loginForm = document.getElementById('loginForm');
    const loginOtpContainer = document.getElementById('login-otp-container');
    const loginErrorMessage = document.getElementById('login-error-message');
    const loginSuccessMessage = document.getElementById('login-success-message');
    const loginOtpErrorMessage = document.getElementById('login-otp-error-message');
    const loginOtpSuccessMessage = document.getElementById('login-otp-success-message');
    const verifyLoginOtpButton = document.getElementById('verify-login-otp-button');
    const resendLoginOtpLink = document.getElementById('resend-login-otp-link');
    const loginOtpInput = document.getElementById('login-otp-input');

    let loginUserIdentifier = '';

    // Function to show messages
    function showMessage(element, message, type) {
        if (!element) return;
        element.textContent = message;
        element.style.display = 'block';
        if (type === 'success') {
            element.style.color = '#7aff7a';
        } else {
            element.style.color = '#ff6b6b';
        }
    }


});
