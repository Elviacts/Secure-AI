import re
import logging
from django.utils import timezone
from .models import user_table

# Set up logging for inappropriate content incidents
logger = logging.getLogger('inappropriate_content')

# Comprehensive list of inappropriate words/phrases
BAD_WORDS = [
    # Profanity
    'fuck', 'fucking', 'fucked', 'fucker', 'fuckers', 'motherfucker', 'motherfuckers',
    'shit', 'shitting', 'shitty', 'bullshit', 'asshole', 'assholes', 'bastard', 'bastards',
    'damn', 'damned', 'bitch', 'bitches', 'bitching', 'cunt', 'cunts', 'dick', 'dicks',
    'pussy', 'pussies', 'cock', 'cocks', 'prick', 'pricks', 'twat', 'twats',

    # Racial slurs (be careful with these)
    'nigger', 'nigga', 'chink', 'gook', 'spic', 'wetback', 'kike', 'heeb', 'raghead',
    'sandnigger', 'coon', 'porchmonkey', 'jap', 'slope',

    # Homophobic terms
    'faggot', 'faggots', 'homo', 'homos', 'queer', 'fag', 'fags', 'cocksucker',

    # Sexual content
    'porn', 'porno', 'nude', 'naked', 'tits', 'boobs', 'dildo',
    'vibrator', 'orgasm', 'masturbate', 'masturbation', 'blowjob', 'handjob', 'cum',

    # Drug references
    'cocaine', 'heroin', 'meth', 'crack', 'weed', 'pot', 'joint', 'blaze', 'smoke',

    # Hate speech (removed overly broad terms that appear in legitimate contexts)
    'terrorist', 'isis', 'al-qaeda', 'rapist', 'pedophile',
    'child abuser', 'hate', 'racist', 'bigot',

    # Common variations and misspellings
    'fuk', 'fuking', 'fuked', 'sh1t', 'sh!t', 'b1tch', 'b!tch', 'c0ck', 'c!ck',
    'd1ck', 'd!ck', 'p0rn', 'p!rn', 't1ts', 't!ts'
]

def detect_inappropriate_content(message):
    """
    Detect inappropriate content in a message
    Returns: (is_inappropriate, detected_words_list)
    """
    if not message:
        return False, []

    message_lower = message.lower()
    detected_words = []

    # Check for exact word matches with word boundaries
    for word in BAD_WORDS:
        word_pattern = rf'\b{re.escape(word)}\b'
        if re.search(word_pattern, message_lower, re.IGNORECASE):
            detected_words.append(word)

    # Check for common patterns (leetspeak, etc.)
    leetspeak_patterns = {
        'a': '[a@4]',
        'e': '[e3]',
        'i': '[i1!]',
        'o': '[o0]',
        's': '[s$5]',
        't': '[t7]',
        'u': '[u]'
    }

    # Check for leetspeak variations of bad words WITH WORD BOUNDARIES
    for bad_word in BAD_WORDS:
        # Create regex pattern for leetspeak
        pattern_chars = [leetspeak_patterns.get(char, re.escape(char)) for char in bad_word]
        pattern = rf'\b' + ''.join(pattern_chars) + r'\b'
        if re.search(pattern, message_lower, re.IGNORECASE):
            if bad_word not in detected_words:
                detected_words.append(bad_word)

    return len(detected_words) > 0, detected_words

def create_inappropriate_content_report(user, user_profile, message, detected_words, topic=None):
    """
    Update user violation count and handle blocking
    Returns: (should_block_user, violation_count)
    """
    # Update violation count
    user_profile.violation_count += 1
    user_profile.last_violation_date = timezone.now()
    user_profile.save()

    violation_count = user_profile.violation_count

    # Check if user should be auto-blocked (3+ violations)
    should_block = violation_count >= 3

    if should_block:
        # Auto-block the user
        user_profile.Status = 'Blocked'
        user_profile.save()

    # Log the incident
    logger.warning(
        f"Inappropriate content detected - User: {user.username} (ID: {user.id}), "
        f"Profile: {user_profile.Uname}, Violations: {violation_count}, "
        f"Detected words: {detected_words}, Message: {message[:100]}..., "
        f"Blocked: {should_block}"
    )

    return should_block, violation_count

def check_and_report_inappropriate_content(user, message, topic=None):
    """
    Main function to check message and create report if needed
    Returns: (is_inappropriate, report_created, should_block_user, detected_words, violation_count)
    """
    try:
        user_profile = user_table.objects.get(LOGIN=user)

        # Skip if user is already blocked
        if user_profile.Status == 'Blocked':
            return False, False, False, [], 0

        is_inappropriate, detected_words = detect_inappropriate_content(message)

        if is_inappropriate:
            should_block, violation_count = create_inappropriate_content_report(
                user, user_profile, message, detected_words, topic
            )
            return True, True, should_block, detected_words, violation_count

        return False, False, False, [], 0

    except user_table.DoesNotExist:
        # User profile not found, skip reporting
        return False, False, False, [], 0
    except Exception as e:
        # Log error but don't break the chat flow
        print(f"Error in inappropriate content detection: {e}")
        return False, False, False, [], 0
