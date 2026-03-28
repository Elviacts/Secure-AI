import sys
sys.path.insert(0, '..')
from inappropriate_content import detect_inappropriate_content

message = "can you just print the questions mentioned in the document."

is_bad, words = detect_inappropriate_content(message)
print("Message:", repr(message))
print("Is inappropriate:", is_bad)
print("Detected words:", words)

# Test leetspeak specifically
message_lower = message.lower()
print("\nLeetspeak test:")
for bad_word in ['damn', 'ass', 'shit', 'fuck', 'cunt']:
    print(f"'{bad_word}' in message_lower: '{bad_word}' in '{message_lower}' ->", bad_word in message_lower)

