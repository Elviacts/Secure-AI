document.getElementById('feedbackForm').addEventListener('submit', async function(event) {
            event.preventDefault(); // Prevent the default form submission (stops page reload)

            const form = event.target;
            const feedbackMessageDiv = document.getElementById('feedbackMessage');
            const submitButton = form.querySelector('button[type="submit"]');

            // Disable button and show loading state
            submitButton.disabled = true;
            submitButton.textContent = 'Submitting...';
            feedbackMessageDiv.style.display = 'none'; // Hide previous messages

            // --- NEW JAVASCRIPT VALIDATION FOR 'info_found' RADIO GROUP ---
            const infoFoundRadios = document.querySelectorAll('input[name="info_found"]');
            let isInfoFoundSelected = false;
            for (const radio of infoFoundRadios) {
                if (radio.checked) {
                    isInfoFoundSelected = true;
                    break;
                }
            }

            if (!isInfoFoundSelected) {
                feedbackMessageDiv.style.display = 'block';
                feedbackMessageDiv.classList.remove('success');
                feedbackMessageDiv.classList.add('error');
                feedbackMessageDiv.textContent = 'Please indicate if you found the information you were looking for.';
                submitButton.disabled = false;
                submitButton.textContent = 'Submit Feedback';
                return; // Stop form submission
            }
            // --- END NEW JAVASCRIPT VALIDATION ---

            const formData = new FormData(form); // Get all form data (placed AFTER validation)

            try {
                const response = await fetch(form.action, {
                    method: 'POST',
                    body: formData // Send form data
                });

                const result = await response.json(); // Parse JSON response from PHP

                feedbackMessageDiv.style.display = 'block'; // Show the message div

                if (result.success) {
                    feedbackMessageDiv.classList.remove('error');
                    feedbackMessageDiv.classList.add('success');
                    feedbackMessageDiv.textContent = result.message;

                    // Clear the form after successful submission
                    form.reset();

                    // Optional: Redirect after a delay
                    setTimeout(() => {
                        window.location.href = '/dashboard/ITAct Advisor/chatbot.html'; // Adjust this to your main chatting page URL
                    }, 3000); // Redirect after 3 seconds

                } else {
                    feedbackMessageDiv.classList.remove('success');
                    feedbackMessageDiv.classList.add('error');
                    feedbackMessageDiv.textContent = result.message;
                }

            } catch (error) {
                console.error('Error submitting feedback:', error);
                feedbackMessageDiv.style.display = 'block';
                feedbackMessageDiv.classList.remove('success');
                feedbackMessageDiv.classList.add('error');
                feedbackMessageDiv.textContent = 'An error occurred. Please try again later.';
            } finally {
                submitButton.disabled = false;
                submitButton.textContent = 'Submit Feedback';
            }
        });