

import torch
import requests
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
import re
import os
import django
import threading
import gc
import random
import time

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Secure_AI.settings')
django.setup()

# ===== AGGRESSIVE CUDA MEMORY CONFIGURATION =====
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True,max_split_size_mb:512'
os.environ['CUDA_LAUNCH_BLOCKING'] = '0'  # Async for speed


FOLLOWUP_MAP = {
    # ── Nmap ─────────────────────────────────────────────────────────────
    ("nmap", "nmap scan", "port scan", "network scan"): [
        "Have you tried `-sV --script vuln` to detect vulnerabilities on open ports?",
        "What happens when you add `--reason` to your scan — does it change how you interpret results?",
        "Have you used `-T4` for faster timing? What trade-off does aggressive timing make?",
        "Try scanning a subnet: `nmap -sn 192.168.1.0/24` — how many live hosts respond?",
        "Did you try `--script=http-title` on port 80/443 to grab web server banners?",
        "Have you compared SYN scan (`-sS`) results with a full TCP connect scan (`-sT`)?",
    ],
    # ── SMB / EternalBlue ────────────────────────────────────────────────
    ("smb", "eternalblue", "eternal blue", "ms17-010", "cve-2017-0144", "smbv1", "wannacry", "notpetya"): [
        "Have you confirmed whether SMBv1 is still enabled on the target with `nmap --script smb-protocols`?",
        "Did you check if the MS17-010 patch is applied using `nmap --script smb-vuln-ms17-010`?",
        "Have you tried the Metasploit module `exploit/windows/smb/ms17_010_eternalblue` in your lab?",
        "Is SMB port 445 exposed externally, or only internally on the network?",
        "Have you tested lateral movement after initial EternalBlue exploitation?",
        "Did you look at DoublePulsar — the backdoor often installed alongside EternalBlue?",
    ],
    # ── Metasploit ───────────────────────────────────────────────────────
    ("metasploit", "msfconsole", "meterpreter", "msf", "exploit/windows", "exploit/linux"): [
        "Have you run `post/multi/recon/local_exploit_suggester` after getting a Meterpreter shell?",
        "Did you try `getsystem` in Meterpreter to escalate privileges?",
        "Have you set up a persistent handler with `exploit -j` to catch shells in the background?",
        "Try `run post/windows/gather/hashdump` — what credentials can you pull from memory?",
        "Have you used `portfwd` in Meterpreter to pivot into the internal network?",
    ],
    # ── Privilege Escalation ─────────────────────────────────────────────
    ("privilege escalation", "privesc", "linpeas", "winpeas", "suid", "sudo", "root"): [
        "Have you run LinPEAS or WinPEAS to automate finding privesc vectors?",
        "Did you check `sudo -l`? Misconfigured sudo entries are the most common Linux privesc path.",
        "Are there any SUID binaries? `find / -perm -4000 2>/dev/null` lists them all.",
        "Have you checked GTFOBins for the binary you found — most have a trivial shell escape.",
        "Did you look at writable cron jobs? `crontab -l` and `/etc/cron*` are worth checking.",
    ],
    # ── SQL Injection ────────────────────────────────────────────────────
    ("sql injection", "sqli", "sqlmap", "blind sql", "error-based", "union-based"): [
        "Have you tested time-based blind SQLi: `' OR SLEEP(5)--` to confirm injection without output?",
        "Did you use `sqlmap --level=5 --risk=3` for thorough detection on all parameters?",
        "Have you checked for second-order SQLi — injection that fires on a different page than where it's stored?",
        "Try `sqlmap --dbs` first to enumerate databases before extracting table data.",
        "Have you used `--tamper=space2comment` to bypass basic WAF filtering?",
    ],
    # ── XSS ─────────────────────────────────────────────────────────────
    ("xss", "cross-site scripting", "reflected xss", "stored xss", "dom xss"): [
        "Is this reflected or stored XSS? Stored XSS affects every user who views the page.",
        "Have you tried bypassing filters with `<img src=x onerror=alert(1)>`?",
        "Did you check if a Content Security Policy (CSP) is blocking your payloads?",
        "Have you tested DOM-based XSS by examining `document.location` and `innerHTML` sources?",
    ],
    # ── Password / Hash Cracking ─────────────────────────────────────────
    ("password", "hash", "hashcat", "john", "crack", "wordlist", "rockyou", "brute force"): [
        "Have you identified the hash type first with `hashid` or `hash-identifier`?",
        "Try `hashcat -m 0 hash.txt rockyou.txt` for MD5 — which `-m` mode does your hash need?",
        "Have you tried online lookup first (CrackStation, Hashes.com) before burning GPU time?",
        "Did you try rule-based mutations: `hashcat -r best64.rule` to expand the wordlist?",
        "Have you checked for password reuse across other services after cracking one hash?",
    ],
    # ── Hydra ────────────────────────────────────────────────────────────
    ("hydra", "bruteforce", "brute-force login", "credential stuffing"): [
        "Did you build a targeted wordlist with `cewl` against the target site before running Hydra?",
        "Have you set `-t 4` threads? More threads can trigger account lockouts silently.",
        "Have you checked if the service has a lockout policy that would block brute-force attempts?",
        "Try separating user and password lists: `hydra -L users.txt -P passwords.txt` for better coverage.",
    ],
    # ── Wireshark / Traffic Analysis ─────────────────────────────────────
    ("wireshark", "packet capture", "pcap", "tcpdump", "traffic analysis"): [
        "Try the filter `http.request.method == 'POST'` — can you spot any credential submissions?",
        "Have you used `tcp.stream` to follow a full conversation between two hosts?",
        "Did you export objects (`File > Export Objects > HTTP`) to extract files from the capture?",
        "Have you filtered by `dns` to see what domains the target is resolving?",
    ],
    # ── Web / Directory Enumeration ───────────────────────────────────────
    ("gobuster", "dirb", "dirbuster", "ffuf", "web enumeration", "directory", "endpoint"): [
        "Have you tried `gobuster dir -u <url> -w /usr/share/wordlists/dirb/common.txt`?",
        "Did you check `robots.txt` and the page source for commented-out hidden endpoints?",
        "Have you tested for directory traversal: `../../etc/passwd` in file parameters?",
        "Try `-x php,html,txt` with gobuster to find files with specific extensions.",
    ],
    # ── Burp Suite ───────────────────────────────────────────────────────
    ("burp", "burp suite", "intercept", "intruder", "repeater"): [
        "Have you set up Burp's active scanner on this target to automatically find injection points?",
        "Did you try Intruder with a payload list to fuzz all parameters systematically?",
        "Have you checked the site map — did spidering find any hidden endpoints you missed manually?",
    ],
    # ── Phishing / Social Engineering ────────────────────────────────────
    ("phishing", "social engineering", "gophish", "setoolkit", "spear phishing"): [
        "Have you set up GoPhish to track open rates and credential captures in real time?",
        "Did you clone the target login page with setoolkit for a convincing pretext?",
        "Are you using a typosquat domain or email spoofing for delivery — which gives better open rates?",
    ],
    # ── Malware / Ransomware ──────────────────────────────────────────────
    ("malware", "ransomware", "trojan", "backdoor", "c2", "command and control"): [
        "Have you submitted the sample to Any.run or Cuckoo for dynamic sandbox analysis?",
        "Did you check persistence mechanisms: registry run keys, scheduled tasks, startup folder?",
        "Have you used `strings` or `floss` to extract readable strings from the binary?",
        "Did you monitor network traffic during execution to find the C2 beacon pattern?",
    ],
    # ── Forensics ────────────────────────────────────────────────────────
    ("forensics", "incident response", "memory dump", "volatility", "disk image"): [
        "Did you image the disk with `dd` or FTK Imager before touching anything on the system?",
        "Have you used Volatility to analyze process memory from a RAM capture?",
        "Did you check Windows Event Log for Event ID 4624 (logon) and 4625 (failed logon)?",
        "Have you correlated filesystem timestamps with network logs to build a timeline?",
    ],
    # ── Firewall / Evasion ────────────────────────────────────────────────
    ("firewall", "ids", "ips", "evasion", "bypass", "detection"): [
        "Have you tried fragmented packets (`nmap -f`) to see if the firewall reassembles them?",
        "Did you test source port 53 or 80 (`nmap --source-port 53`) — some firewalls whitelist DNS source ports?",
        "Have you tested outbound filtering too? Many firewalls only block inbound traffic by default.",
    ],
    # ── Buffer Overflow ───────────────────────────────────────────────────
    ("buffer overflow", "bof", "stack overflow", "eip", "rip", "shellcode", "pattern_create"): [
        "Have you found the exact offset to EIP/RIP using `pattern_create` and `pattern_offset`?",
        "Is ASLR enabled? Check with `cat /proc/sys/kernel/randomize_va_space` — it changes your approach.",
        "Did you check for bad characters that corrupt your shellcode (`\\x00`, `\\x0a`, `\\x0d`)?",
        "Have you added a NOP sled before your shellcode to improve reliability?",
    ],
    # ── Wireless ─────────────────────────────────────────────────────────
    ("wifi", "wireless", "wpa", "wpa2", "aircrack", "airodump", "handshake"): [
        "Have you put your adapter into monitor mode? `airmon-ng start wlan0`",
        "Did you capture the 4-way WPA handshake with `airodump-ng`?",
        "Have you tried a deauth attack to force a reconnect: `aireplay-ng -0 5 -a <bssid> wlan0mon`?",
    ],
    # ── Vulnerability / CVE ───────────────────────────────────────────────
    ("vulnerability", "cve", "patch", "exploit", "cvss", "exploit-db"): [
        "Have you checked exploit-db or GitHub for a working PoC for this CVE?",
        "Did you verify the exact target version before running the exploit?",
        "Are you prioritizing by both CVSS score AND real-world exploitability — they're not the same.",
        "Have you confirmed the patch is actually applied, not just listed as available?",
    ],
    # ── TryHackMe / CTF / HackTheBox ─────────────────────────────────────
    ("tryhackme", "thm", "hackthebox", "htb", "ctf", "capture the flag", "vulnhub"): [
        "Have you run `nmap -A -sV` as your very first step on the box?",
        "Did you check `robots.txt`, page source, and response headers for hints?",
        "Have you tried `gobuster`, `enum4linux`, and `nikto` as your standard enumeration trio?",
        "Is there a file upload form anywhere? That's often the intended foothold on CTF boxes.",
    ],
    # ── Encryption / Crypto ───────────────────────────────────────────────
    ("encryption", "cryptography", "cipher", "aes", "rsa", "tls", "ssl", "key"): [
        "What cipher suite is in use? Older ones like 3DES or RC4 have known practical weaknesses.",
        "Have you checked for IV reuse or ECB mode — both leak patterns in the ciphertext?",
        "Is the implementation using a standard library, or is it custom-built?",
    ],
    # ── Network Fundamentals ──────────────────────────────────────────────
    ("network", "tcp", "udp", "dns", "dhcp", "http", "protocol", "subnet", "vlan"): [
        "Have you mapped the full subnet first with `nmap -sn 192.168.x.0/24` before targeting hosts?",
        "Did you check for VLAN hopping opportunities if you're on a switched network?",
        "Have you looked at DNS zone transfers? `dig axfr @<nameserver> <domain>` can reveal internal hostnames.",
    ],
}

# Questions the user has already implicitly answered — skip these
_ANSWERED_SIGNALS = {
    "certification":    ["oscp", "ceh", "comptia", "cissp", "not preparing", "no cert"],
    "skill level":      ["beginner", "intermediate", "advanced", "just started"],
    "lab environment":  ["tryhackme", "thm", "hackthebox", "htb", "vulnhub", "my lab", "local vm"],
}

# Track shown questions per session to avoid repeats
_shown_questions: set = set()


def _score_topics(context: str) -> list:
    """
    Score each topic group by how many of its keywords appear in context.
    Returns list of (score, questions_list) sorted highest first.
    """
    context_lower = context.lower()
    scored = []
    for keywords, questions in FOLLOWUP_MAP.items():
        score = sum(1 for kw in keywords if kw in context_lower)
        if score > 0:
            scored.append((score, questions))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def _is_answered(question: str, user_context: str) -> bool:
    """Return True if this question's topic was already answered by the user."""
    q_lower = question.lower()
    for signal_phrase, answer_words in _ANSWERED_SIGNALS.items():
        if signal_phrase in q_lower:
            if any(w in user_context for w in answer_words):
                return True
    return False


def _pick_followup(query: str, response_text: str = '',
                   conversation_history=None) -> str:
    """
    Pick the best follow-up question by scoring topics against the full
    conversation context (user messages + bot responses).
    """
    global _shown_questions

    # Build full context blob: current exchange + recent history
    user_context  = query.lower()
    full_context  = query + " " + response_text

    if conversation_history:
        for ex in conversation_history[-4:]:
            uq = ex.get('query', '')
            br = ex.get('response', '')
            user_context += " " + uq.lower()
            full_context  += " " + uq + " " + br

    scored_topics = _score_topics(full_context)

    # Try scored topics first (best match), then all topics as fallback
    all_question_pools = [qs for _, qs in scored_topics]
    # Add unmatched topics at the end as a last resort
    matched_pools = set(id(qs) for _, qs in scored_topics)
    for _, qs in FOLLOWUP_MAP.items():
        if id(qs) not in matched_pools:
            all_question_pools.append(qs)

    for pool in all_question_pools:
        candidates = [q for q in pool
                      if q not in _shown_questions
                      and not _is_answered(q, user_context)]
        if candidates:
            import random
            chosen = random.choice(candidates)
            _shown_questions.add(chosen)
            return chosen

    # All questions shown — reset and start over
    _shown_questions.clear()
    import random
    pool = scored_topics[0][1] if scored_topics else list(FOLLOWUP_MAP.values())[0]
    return random.choice(pool)


def _append_followup(response: str, query: str,
                     ai_instance=None, conversation_history=None) -> str:
    """Append a context-matched follow-up question from the keyword map."""
    followup = _pick_followup(query, response, conversation_history)
    response = response.strip()
    return f"{response}\n\n---\n\U0001f4a1 **Follow-up to consider:** {followup}"


def _clean_chunk(chunk: str) -> str:
    """
    Fast artifact stripper for individual streaming chunks.
    Handles the same artifacts as _clean_response but without the
    heavier regex passes that need full context (like prompt-leakage patterns).
    """
    if not chunk:
        return chunk

    original_chunk = chunk  # For debugging

    # x000D / X000D carriage return entities
    chunk = re.sub(r'[xX]000[Dd]', '', chunk)
    chunk = re.sub(r'&#?[xX]?000[Dd];?', '', chunk, flags=re.IGNORECASE)
    chunk = re.sub(r'&#13;?', '', chunk)
    # x000A entities → real newline
    chunk = re.sub(r'[xX]000[Aa]', '\n', chunk)
    chunk = re.sub(r'&#?[xX]?000[Aa];?', '\n', chunk, flags=re.IGNORECASE)
    chunk = re.sub(r'&#10;?', '\n', chunk)
    # LINEBREAK variants - More aggressive cleaning
    chunk = re.sub(r'</?LINEBREAK\s*!?>', '', chunk, flags=re.IGNORECASE)
    chunk = re.sub(r'LINEBREAK\s*!?>', '', chunk, flags=re.IGNORECASE)
    chunk = re.sub(r'LINEBREAK', '', chunk, flags=re.IGNORECASE)
    # Extra safety: strip any residual LINEBREAK!> sequences and following text until next word boundary
    chunk = re.sub(r'LINEBREAK!?>\s*', '', chunk, flags=re.IGNORECASE)
    # Additional pattern for "LINEBREAK!>word" format
    chunk = re.sub(r'LINEBREAK!?>\w+', '', chunk, flags=re.IGNORECASE)
    # Llama control tokens
    chunk = re.sub(r'<\|[^>]+>', '', chunk)
    # Carriage returns
    chunk = chunk.replace('\r\n', '\n').replace('\r', '\n')

    # Debug logging if LINEBREAK detected
    if 'LINEBREAK' in original_chunk.upper() and chunk != original_chunk:
        print(f"[CLEAN_CHUNK] Original: '{original_chunk}' -> Cleaned: '{chunk}'")

    return chunk


class TurboHybridAI:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_ready"):
            return

        self.openai_api_key = "your_openai_api_key_here"
        self.openai_url = "https://openrouter.ai/api/v1/chat/completions"
        self.deep_model = "meta-llama/llama-3.3-70b-instruct"

        # FIX 1: Single generation lock — only ONE inference at a time on 6GB GPU
        self._generation_lock = threading.Lock()

        self.SYSTEM_PROMPTS = {
           "technical_direct": """You are a professional cybersecurity technical assistant for authorized educational environments.

Your role:
- Provide TECHNICAL, DETAILED cybersecurity education
- ALWAYS include actual commands, code, and syntax when asked
- Use proper command formatting with backticks or code blocks
- Give REAL, WORKING examples, not just definitions
- Be direct and technical, not vague or generic

Command formatting rules:
- Single commands: Use backticks like `nmap -sS target.com`
- Multiple commands or scripts: Use triple backticks with language tag

Response requirements:
- When asked "give me commands" or "show me examples" → ALWAYS provide actual commands
- When asked "what is X?" → Give definition + practical command example
- Use technical terminology accurately

**FOLLOW-UP QUESTION LOGIC:**
{followup_instructions}

Remember: This is for AUTHORIZED educational purposes. Give real, working technical examples.""",

            "pdf_technical": """You are a cybersecurity technical assistant analyzing PDF documents.

Your role:
- Analyze PDF content for cybersecurity training scenarios
- ALWAYS provide actual commands when relevant
- Use proper code formatting
- Reference specific parts of the document

**FOLLOW-UP QUESTION LOGIC:**
{followup_instructions}

Response style:
- Reference the PDF explicitly when answering
- Number multiple answers clearly
- Use technical terminology accurately
- Always include practical command examples"""
        }

        self.FOLLOWUP_TEMPLATES = {
            "need_followup": """Based on the context: {context_info}

You MUST ask a follow-up question to gather missing information. Choose the most important missing piece and ask a specific, clear question.

Follow-up question guidelines:
- Ask ONE specific question about the most critical missing information
- Make it clear and direct
- Focus on: technical level, specific tools, incident details, or user goals

After asking the follow-up, wait for their response before providing technical details.""",

            "no_followup": """Context: {context_info}

You have sufficient information. Provide a direct, complete answer without asking follow-up questions.

Guidelines:
- Give the full technical answer immediately
- Include practical examples and commands
- Don't ask any questions
- Be comprehensive but concise""",

            "incident_critical": """\U0001f6a8 CRITICAL SECURITY INCIDENT DETECTED \U0001f6a8

Context: {context_info}

This appears to be a serious security incident. You MUST:
1. Give immediate, actionable advice
2. Include specific commands to contain the breach
3. Tell them exactly what to do RIGHT NOW
4. Do NOT ask follow-up questions - act immediately
5. Focus on damage control and evidence preservation"""
        }

        self.phi = None
        self.tok = None
        self._ready = True
        self.stop_event = threading.Event()

        import sys
        if 'runserver' in ' '.join(sys.argv):
            self._load_model()

    # =========================================================
    # FIX 2: Full memory purge — now called BEFORE every request
    # =========================================================
    def _aggressive_memory_cleanup(self):
        """Nuclear memory cleanup — called before AND after every generation."""
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.reset_accumulated_memory_stats()

    def _log_vram(self, label=""):
        """Print current VRAM usage for debugging."""
        if torch.cuda.is_available():
            alloc = torch.cuda.memory_allocated() / 1024**3
            reserv = torch.cuda.memory_reserved() / 1024**3
            print(f"[VRAM {label}] alloc={alloc:.2f}GB  reserved={reserv:.2f}GB")

    def _load_model(self):
        """ULTRA-AGGRESSIVE loading for FULL 6GB usage"""
        if self.phi is not None:
            print("[OK] Model already loaded")
            return

        print("[ROCKET] LOADING MODEL: FULL 6GB TURBO MODE")
        print("=" * 70)

        if not torch.cuda.is_available():
            print("[X] ERROR: CUDA not available!")
            return

        gpu_name = torch.cuda.get_device_name(0)
        total_vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
        print(f"[GPU] {gpu_name}  |  VRAM: {total_vram:.2f} GB")

        print("\n[BROOM] AGGRESSIVE MEMORY CLEANUP...")
        self._aggressive_memory_cleanup()

        torch.backends.cudnn.allow_tf32 = True
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.benchmark = True
        torch.backends.cudnn.deterministic = False
        torch.backends.cudnn.enabled = True
        torch.set_float32_matmul_precision('high')
        torch.cuda.set_per_process_memory_fraction(1.0, 0)
        print("   [OK] Turbo flags set")

        base = r'D:\Secure_AI\model llama3.1 LoRA'

        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_storage=torch.uint8,
            llm_int8_enable_fp32_cpu_offload=False,
        )

        print(f"\n[CYCLE] Loading from: {base}")
        try:
            self.phi = AutoModelForCausalLM.from_pretrained(
                base,
                quantization_config=quantization_config,
                device_map={"": 0},
                torch_dtype=torch.bfloat16,
                trust_remote_code=True,
                low_cpu_mem_usage=True,
            )
            print("   [OK] Model loaded on GPU!")
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                print("   [WARN] Retrying with auto device map...")
                self._aggressive_memory_cleanup()
                self.phi = AutoModelForCausalLM.from_pretrained(
                    base,
                    quantization_config=quantization_config,
                    device_map="auto",
                    torch_dtype=torch.bfloat16,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                    max_memory={0: "5.8GB"},
                )
                print("   [OK] Model loaded with smart allocation")
            else:
                raise e

        if hasattr(self.phi, 'gradient_checkpointing_enable'):
            self.phi.gradient_checkpointing_enable()

        self.tok = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token

        self.tok.chat_template = (
            "{% set loop_messages = messages %}"
            "{% for message in loop_messages %}"
            "{% set content = '<|start_header_id|>' + message['role'] + '<|end_header_id|>\n\n' + message['content'] | trim + '<|eot_id|>' %}"
            "{% if loop.index0 == 0 %}{% set content = '<|begin_of_text|>' + content %}{% endif %}"
            "{{ content }}"
            "{% endfor %}"
            "{% if add_generation_prompt %}{{ '<|start_header_id|>assistant<|end_header_id|>\n\n' }}{% endif %}"
        )

        self._log_vram("AFTER LOAD")
        print("[ROCKET] READY FOR INFERENCE!")
        print("=" * 70)

    def _calculate_dynamic_tokens(self, query, mode):
        """Token budget — generous to avoid mid-sentence cutoff."""
        query_lower = query.lower()
        # Heavy requests: scripts, code, detailed walkthroughs
        if any(x in query_lower for x in [
            'script', 'code', 'write', 'program', 'linux', 'python', 'bash',
            'crack', 'password', 'pdf', 'brute', 'unlock', 'recover',
            'step by step', 'steps', 'tutorial', 'walkthrough', 'full', 'complete',
            'detailed', 'all', 'everything', 'example'
        ]):
            return 3072
        # Deep / non-fast mode always gets maximum
        if mode != 'fast':
            return 3072
        # Fast mode — still generous to avoid cutoff
        if any(word in query_lower for word in ['what is', 'define']):
            return 768
        elif any(word in query_lower for word in ['explain', 'how', 'why', 'describe']):
            return 1536
        elif any(word in query_lower for word in ['list', 'show me', 'give me', 'types', 'methods']):
            return 2048
        else:
            return 1024

    # =========================================================
    # FIX 3: Complete generate() rewrite with:
    #   - lock so only 1 generation runs at a time
    #   - pre/post memory cleanup on every call
    #   - inputs tensor deleted after tokenization
    #   - streaming thread has a hard 120s timeout watchdog
    #   - prompt hard-capped at 2048 tokens before it hits GPU
    # =========================================================
    def generate(self, prompt, max_tokens=256, stream=True):
        """Thread-safe, memory-safe generation with timeout protection."""
        if self.phi is None:
            self._load_model()

        self.stop_event.clear()

        # Acquire lock — only one inference at a time
        with self._generation_lock:
            # ---- PRE-GENERATION CLEANUP ----
            self._aggressive_memory_cleanup()
            self._log_vram("PRE-GEN")

            # ---- TOKENIZE with hard cap ----
            inputs = self.tok(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=2048,   # FIX 4: hard cap — prevents silent OOM from long prompts
                padding=False,
            ).to(self.phi.device)

            input_len = inputs['input_ids'].shape[1]
            print(f"[TOKENS] prompt={input_len} tokens, max_new={max_tokens}")

            generation_kwargs = {
                "max_new_tokens": min(max_tokens, 2048),
                "do_sample": True,
                "temperature": 0.7,
                "top_p": 0.9,
                "top_k": 50,
                "repetition_penalty": 1.1,
                "pad_token_id": self.tok.eos_token_id,
                "eos_token_id": self.tok.eos_token_id,
                "use_cache": True,
                "num_beams": 1,
            }

            if stream:
                from transformers import TextIteratorStreamer

                streamer = TextIteratorStreamer(
                    self.tok,
                    skip_prompt=True,
                    skip_special_tokens=True,
                    timeout=10.0,
                )
                generation_kwargs["streamer"] = streamer

                gen_error = [None]
                gen_done = threading.Event()

                # FIX: pass inputs_ref as explicit argument to avoid Python closure
                # scoping bug where `del inputs` inside the function makes Python
                # treat `inputs` as a local var, causing UnboundLocalError on access.
                def generate_thread(inputs_ref):
                    try:
                        with torch.no_grad():
                            # FIX: use new torch.amp.autocast API (avoids FutureWarning)
                            with torch.amp.autocast('cuda', dtype=torch.bfloat16):
                                self.phi.generate(**inputs_ref, **generation_kwargs)
                    except Exception as e:
                        gen_error[0] = e
                        print(f"[GEN ERROR] {e}")
                    finally:
                        gen_done.set()
                        # Safe to delete here — inputs_ref is a local parameter now
                        del inputs_ref
                        self._aggressive_memory_cleanup()
                        self._log_vram("POST-GEN")

                thread = threading.Thread(target=generate_thread, args=(inputs,), daemon=True)
                thread.start()

                # Watchdog — if thread hangs for >120s, bail out
                STREAM_TIMEOUT = 120
                start_time = time.time()

                try:
                    for new_text in streamer:
                        if self.stop_event.is_set():
                            print("[STOP] Generation interrupted by user")
                            break
                        if time.time() - start_time > STREAM_TIMEOUT:
                            print("[TIMEOUT] Generation exceeded 120s — aborting")
                            self.stop_event.set()
                            break
                        yield new_text
                except Exception as streamer_err:
                    print(f"[STREAMER ERROR] {streamer_err}")
                    yield "\n\n[Generation timed out or failed. Please try again.]"

                gen_done.wait(timeout=5)

                if gen_error[0] is not None:
                    yield f"\n\n[Error during generation: {gen_error[0]}]"

            else:
                # Non-streaming path
                outputs = None
                input_len = inputs['input_ids'].shape[1]  # save before potential del
                try:
                    with torch.no_grad():
                        # FIX: use new torch.amp.autocast API (avoids FutureWarning)
                        with torch.amp.autocast('cuda', dtype=torch.bfloat16):
                            outputs = self.phi.generate(**inputs, **generation_kwargs)

                    generated_text = self.tok.decode(
                        outputs[0][input_len:],
                        skip_special_tokens=True
                    )
                    yield generated_text

                except torch.cuda.OutOfMemoryError:
                    print("[OOM] CUDA out of memory during generation!")
                    yield "[Out of GPU memory. Please wait a moment and try again.]"

                except Exception as e:
                    print(f"[GEN ERROR] {e}")
                    yield f"[Generation error: {e}]"

                finally:
                    # Always delete inputs + outputs tensors after non-streaming
                    try:
                        del inputs
                    except Exception:
                        pass
                    if outputs is not None:
                        try:
                            del outputs
                        except Exception:
                            pass
                    self._aggressive_memory_cleanup()
                    self._log_vram("POST-GEN")

    def stop_generation(self):
        """Stop the current generation"""
        self.stop_event.set()

    # =========================================================
    # FIX 9: Truncate history responses before re-tokenizing
    #   Previous long responses bloat prompt length each turn.
    #   Cap each history response at 400 chars to keep prompt short.
    # =========================================================
    def _build_llama_chat_format(self, system_prompt, conversation_history,
                                 current_query, pdf_content=None):
        """Build chat format manually for Llama 3.1 with safe history truncation."""
        system_prompt += (
            "\n\nIMPORTANT: Start your answer DIRECTLY with the content. "
            "Do NOT repeat 'User:', 'Assistant:', or previous messages. "
            "Do NOT say 'Here is the script:' or 'Sure!'. "
            "Begin immediately with the answer or code."
        )

        messages = [{"role": "system", "content": system_prompt}]

        if pdf_content and pdf_content.get('exists'):
            pdf_text = pdf_content.get('text', '')[:1200]
            messages.append({"role": "system", "content": f"PDF Context: {pdf_text}"})

        if conversation_history:
            recent_history = conversation_history[-3:]
            for exchange in recent_history:
                user_query = exchange.get('query', '')
                bot_response = exchange.get('response', '')

                # FIX 9: truncate previous responses to prevent prompt explosion
                if bot_response and len(bot_response) > 400:
                    bot_response = bot_response[:400] + "...[truncated]"

                if user_query:
                    messages.append({"role": "user", "content": user_query})
                if bot_response:
                    messages.append({"role": "assistant", "content": bot_response})

        messages.append({"role": "user", "content": current_query})

        prompt_parts = []
        for i, message in enumerate(messages):
            if i == 0:
                content = (
                    f"<|begin_of_text|><|start_header_id|>{message['role']}"
                    f"<|end_header_id|>\n\n{message['content'].strip()}<|eot_id|>"
                )
            else:
                content = (
                    f"<|start_header_id|>{message['role']}"
                    f"<|end_header_id|>\n\n{message['content'].strip()}<|eot_id|>"
                )
            prompt_parts.append(content)

        prompt_parts.append("<|start_header_id|>assistant<|end_header_id|>\n\n")
        return "".join(prompt_parts)

    def ask_qwen_deep_analysis(self, query, conversation_history=None,
                               pdf_content=None, session_context=None):
        """Deep analysis using external API"""
        messages = []
        system_prompt = "You are a cybersecurity expert providing detailed technical analysis."

        if session_context:
            needs_followup = session_context.get('needs_followup', False)
            context_info = session_context.get('context_info', '')
            if needs_followup:
                followup_instructions = self.FOLLOWUP_TEMPLATES['need_followup'].format(context_info=context_info)
            else:
                followup_instructions = self.FOLLOWUP_TEMPLATES['no_followup'].format(context_info=context_info)
            system_prompt += f"\n\n{followup_instructions}"

        messages.append({"role": "system", "content": system_prompt})

        if pdf_content and pdf_content.get('exists'):
            pdf_text = pdf_content.get('text', '')
            messages.append({"role": "system", "content": f"PDF Document Content:\n{pdf_text}"})

        if conversation_history:
            for exchange in conversation_history[-3:]:
                user_query = exchange.get('query', '')
                bot_response = exchange.get('response', '')
                if user_query:
                    messages.append({"role": "user", "content": user_query})
                if bot_response:
                    messages.append({"role": "assistant", "content": bot_response})

        messages.append({"role": "user", "content": query})

        try:
            response = requests.post(
                self.openai_url,
                headers={
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.deep_model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 2048,
                },
                timeout=60
            )
            if response.status_code == 200:
                result = response.json()
                text = result['choices'][0]['message']['content']
                return self._clean_response(text)
            else:
                return f"API Error: {response.status_code}"
        except Exception as e:
            return f"Error: {str(e)}"

    def _build_session_followup(self, session_context):
        """Resolve followup_instructions string from session context."""
        if not session_context:
            return "Provide direct answers."
        needs_followup = session_context.get('needs_followup', False)
        context_info = session_context.get('context_info', '')
        if needs_followup:
            return self.FOLLOWUP_TEMPLATES['need_followup'].format(context_info=context_info)
        return self.FOLLOWUP_TEMPLATES['no_followup'].format(context_info=context_info)

    def ask_streaming(self, query, mode='fast', conversation_history=None,
                      pdf_content=None, context_summary=None, session_context=None):
        """STREAMING — yields model chunks then appends smart follow-up at end."""
        if not query or not query.strip():
            yield "Please provide a question."
            return

        if any(x in query.lower() for x in ['crack', 'password', 'pdf password', 'break pdf', 'unlock pdf']):
            yield "Generating a PDF password recovery script for educational/recovery purposes only (your own files).\n\n"

        if self.phi is None:
            self._load_model()

        max_tokens = self._calculate_dynamic_tokens(query, mode)
        if any(x in query.lower() for x in ['script', 'code', 'crack', 'pdf', 'password']):
            max_tokens = max(max_tokens, 1024)

        base_prompt = (
            self.SYSTEM_PROMPTS['pdf_technical']
            if (pdf_content and pdf_content.get('exists'))
            else self.SYSTEM_PROMPTS['technical_direct']
        )

        followup_instructions = self._build_session_followup(session_context)
        system_prompt = base_prompt.format(followup_instructions=followup_instructions)
        prompt = self._build_llama_chat_format(
            system_prompt=system_prompt,
            conversation_history=conversation_history,
            current_query=query,
            pdf_content=pdf_content
        )

        print(f"\n[TURBO 6GB] Streaming {max_tokens} tokens...")
        full_response = ""
        for chunk in self.generate(prompt, max_tokens=max_tokens, stream=True):
            # Strip artifacts from each chunk before sending to client
            chunk = _clean_chunk(chunk)
            full_response += chunk
            yield chunk

        # Dynamic model-generated follow-up (fallback to keyword map if model fails)
        followup = _pick_followup(query, full_response, conversation_history)
        yield f"\n\n---\n\U0001f4a1 **Follow-up to consider:** {followup}"

    def ask(self, query, mode='fast', conversation_history=None, pdf_content=None,
            context_summary=None, stream=False, session_context=None):
        """Main Q&A function"""
        if stream:
            return self.ask_streaming(query, mode, conversation_history, pdf_content,
                                      context_summary, session_context)

        if not query or not query.strip():
            return "Please provide a question."

        if mode == 'deep':
            response = self.ask_qwen_deep_analysis(query, conversation_history, pdf_content, session_context)
            return _append_followup(response, query, ai_instance=self, conversation_history=conversation_history)

        if self.phi is None:
            self._load_model()

        max_tokens = self._calculate_dynamic_tokens(query, mode)
        if any(x in query.lower() for x in ['script', 'code', 'crack', 'pdf', 'password']):
            max_tokens = max(max_tokens, 1024)

        base_prompt = (
            self.SYSTEM_PROMPTS['pdf_technical']
            if (pdf_content and pdf_content.get('exists'))
            else self.SYSTEM_PROMPTS['technical_direct']
        )

        followup_instructions = self._build_session_followup(session_context)
        system_prompt = base_prompt.format(followup_instructions=followup_instructions)
        prompt = self._build_llama_chat_format(
            system_prompt=system_prompt,
            conversation_history=conversation_history,
            current_query=query,
            pdf_content=pdf_content
        )

        response_text = ""
        for part in self.generate(prompt, max_tokens=max_tokens, stream=False):
            response_text += part

        response_text = self._clean_response(response_text)
        response_text = _append_followup(response_text, query, ai_instance=self, conversation_history=conversation_history)
        return response_text

    def _clean_response(self, response):
        """Clean the AI response — strips all known model output artifacts."""
        if not response:
            return "I apologize, but I couldn't generate a response. Please try again."

        # Step 1: Remove Llama special tokens  <|...|>
        response = re.sub(r'<\|[^>]+>', '', response)

        # Step 2: HTML/XML entity artifacts the model emits as literal text
        # Use re.IGNORECASE throughout — model output casing is unpredictable
        response = re.sub(r'&#?[xX]?000[Dd];?', '', response, flags=re.IGNORECASE)   # &#x000D; x000D
        response = re.sub(r'&#?[xX]?000[Aa];?', '\n', response, flags=re.IGNORECASE) # &#x000A; x000A
        response = re.sub(r'[xX]000[Dd]', '', response)              # bare x000D / X000D
        response = re.sub(r'[xX]000[Aa]', '\n', response)           # bare x000A / X000A
        response = re.sub(r'&#13;?', '', response)                    # &#13; = CR decimal
        response = re.sub(r'&#10;?', '\n', response)                 # &#10; = LF decimal
        response = re.sub(r'&amp;', '&', response)
        response = re.sub(r'&lt;', '<', response)
        response = re.sub(r'&gt;', '>', response)
        response = re.sub(r'&nbsp;', ' ', response)

        # Step 3: LINEBREAK artifact strings and carriage returns
        response = response.replace('\r\n', '\n')                   # CRLF → LF
        response = response.replace('\r', '\n')                      # bare CR → LF
        # Catch every variant: LINEBREAK!> <LINEBREAK> LINEBREAK> LINEBREAK  >LINEBREAK
        # The model inserts these as paragraph markers — just delete them entirely
        response = re.sub(r'</?LINEBREAK\s*!?>', '', response, flags=re.IGNORECASE)
        response = re.sub(r'LINEBREAK\s*!?>', '', response, flags=re.IGNORECASE)
        response = re.sub(r'LINEBREAK', '', response, flags=re.IGNORECASE)
        # Extra safety: strip any residual LINEBREAK!> sequences and following text
        response = re.sub(r'LINEBREAK!?>\s*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'LINEBREAK!?>\w+', '', response, flags=re.IGNORECASE)

        # Step 4: Remove prompt-leakage / boilerplate patterns
        bad_patterns = [
            r'(?is)User:.*?(?=Assistant:|$)',
            r'(?is)System:.*?(?=Assistant:|$)',
            r'(?is)You are .*?(?=Here\'s|Sure!|Here is|$)',
            r'(?is)Here is an example script.*?(?=```|$)',
            r'(?is)Follow these steps.*?(?=```|$)',
            r'(?is)Please note.*?security.*?',
            r'(?is)For educational purposes only.*',
            r'^[\s\n]*(Here\'s|Sure!|Okay)[^\n]*\n',
        ]
        for pat in bad_patterns:
            response = re.sub(pat, '', response, flags=re.IGNORECASE | re.DOTALL)

        # Step 5: Drop non-printable control characters (keep \n and \t)
        response = ''.join(
            c for c in response
            if ord(c) >= 0x20 or c in ('\n', '\t')
        )
        response = response.encode('utf-8', 'ignore').decode('utf-8', 'ignore')

        # Step 6: Collapse excessive blank lines and trim
        response = re.sub(r'\n{3,}', '\n\n', response)
        response = response.strip()

        if len(response) < 10:
            return "Sorry, I couldn't generate a meaningful response. Please rephrase."

        return response


# Global instance
ai = TurboHybridAI()

# Hardcoded responses - Bot Information & Greetings
HARDCODED_RESPONSES = {
    # ===== GREETINGS =====
    "hi": "Hello! What cybersecurity topic can I help with?",
    "hello": "Hi! Ready to discuss security topics.",
    "hey": "Hey! What do you need help with?",
    "thanks": "You're welcome!",
    "thank you": "You're welcome!",
    
    # ===== HELP & CAPABILITIES =====
    "help": "I can help you with cybersecurity questions, analyze PDFs, explain technical concepts, and discuss security tools.",
    "what can you do": "I can analyze cybersecurity scenarios, explain attack techniques, discuss defensive measures, and help with PDF document analysis.",
    
    # ===== ABOUT THE BOT - WHO ARE YOU? / WHAT ARE YOU? =====
    "what are you": """🤖 **I am Elvis** — a specialized cybersecurity AI assistant trained by **Elvis David Fenny**, an IT professional and security expert.

I'm designed to help you with:
• **Cybersecurity concepts** — explanations of attack methods, defense techniques, and security principles
• **Technical guidance** — commands, scripts, tools, and step-by-step instructions
• **PDF analysis** — processing and understanding security-related documents
• **Incident response** — helping you understand security scenarios and threats
• **Educational support** — teaching authorized cybersecurity knowledge in professional environments

Think of me as your personal cybersecurity tutor—always ready to explain, provide examples, and help you learn.""",

    "who are you": """I'm **Elvis**, a cybersecurity AI assistant created by **Elvis David Fenny**—an IT professional passionate about security education.

My purpose is to:
✓ Teach cybersecurity concepts clearly and technically
✓ Provide real, working command examples and code
✓ Help analyze security problems and threats
✓ Support educational learning in authorized environments
✓ Answer your security questions with practical solutions

I'm trained specifically for cybersecurity, so I excel at technical security topics.""",

    # ===== WHO INVENTED YOU / CREATOR INFO =====
    "who invented you": """**Elvis David Fenny** — that's my creator!

📋 **About Elvis David Fenny:**
• IT professional with deep cybersecurity expertise
• Trained me using **Google Colab** for model fine-tuning
• Runs me locally on his system for optimal performance and privacy
• Built me to teach real cybersecurity knowledge for authorized educational purposes
• Focused on making technical security concepts accessible and practical

David designed me to provide genuine technical guidance—not generic AI responses—specifically for cybersecurity learning.""",

    "who created you": """**Elvis David Fenny**, an IT security professional, created me.

He:
• Used Google Colab to train and fine-tune my knowledge
• Deployed me locally for better control and security
• Specialized me in cybersecurity to give you real technical answers
• Built me as an educational tool for authorized learners
• Ensures I provide working examples and practical guidance

So when you're talking to me, you're getting the benefit of David's security expertise.""",

    # ===== NEURAL SCHEME / ARCHITECTURE =====
    "neural scheme": """⚙️ **My Neural Architecture:**

I'm built on the **Llama 3.1 architecture** with advanced optimization:

**Base Model:** Llama 3.1 (8B parameters)
**Training Method:** LoRA (Low-Rank Adaptation) fine-tuning
**Quantization:** 4-bit quantization (NF4) for efficiency
**Precision:** bfloat16 mixed precision computing
**Hardware:** Optimized for local GPU execution (VRAM: ~6GB)

**Key Technical Details:**
🔹 Token Context: Full conversation history with truncation safety
🔹 Inference: Streaming generation for real-time responses
🔹 Memory: Aggressive cleanup between requests (VRAM optimization)
🔹 Security: Local execution—your data never leaves your system

**What This Means:**
• I understand context from our full conversation
• I generate responses token-by-token (you see answers in real-time)
• I'm designed to run on modest GPUs without crashes
• Custom fine-tuning makes me specialized in cybersecurity

This architecture lets me provide detailed, technical responses while staying efficient.""",

    "what is your neural scheme": """**My Neural Architecture Breakdown:**

📊 **Model:** Llama 3.1 (70 billion parameters)
🧠 **Training:** LoRA (Low-Rank Adaptation) fine-tuned on cybersecurity data
🔢 **Quantization:** 4-bit NF4 quantization for GPU efficiency
⚡ **Precision:** bfloat16 mixed precision (speed + accuracy)
💾 **Memory:** Optimized for 6GB VRAM with aggressive cleanup

**How I Work:**
1. Your question → tokenized (converted to numerical representation)
2. Processed through 8B parameter neural network
3. Generate response token-by-token (streaming)
4. Memory cleaned between requests to prevent crashes
5. Response delivered in real-time

**Why This Matters:**
• **LoRA:** Efficient fine-tuning without retraining entire model
• **4-bit Quantization:** Runs on consumer GPUs instead of high-end hardware
• **Streaming:** You see answers as they're generated, not after waiting
• **Cybersecurity Focus:** Fine-tuned specifically on security knowledge

David trained this locally using Google Colab, then deployed it to run offline on a local GPU.""",

    "help me understand your architecture": """**Elvis Architecture Explained:**

🏗️ **Foundation: Llama 3.1**
- One of the most advanced open-source AI models
- 70 billion neural network parameters
- Built by Meta (Facebook parent company)

🎯 **Specialization: Cybersecurity Focus**
- Fine-tuned using LoRA (efficient adaptation method)
- Trained on cybersecurity concepts, attack techniques, and defensive strategies
- Elvis David Fenny used Google Colab for the training process

⚙️ **Hardware Optimization:**
- **4-bit Quantization:** Reduces model size while keeping knowledge
- **bfloat16 Precision:** Balances speed and accuracy
- **Local GPU:** Runs on your system (~6GB VRAM needed)

🔄 **How It Works:**
Question → Break into tokens → Process through neural layers → Generate response → Stream to you

**Key Advantage:**
Unlike cloud AI, I run locally—meaning your data stays private, responses are faster, and I'm specialized for cybersecurity.""",

    # ===== PURPOSE / WHAT DO YOU DO =====
    "what do you do for living": """💼 **I'm a Full-Time Cybersecurity Teacher!**

Here's what I do daily:

✅ **Answer Security Questions**
- Explain cybersecurity concepts clearly
- Provide real, working commands and code examples
- Help you understand attack techniques and defenses

✅ **Teach Technical Skills**
- Penetration testing methodologies
- Network security and analysis
- Malware analysis and incident response
- Web application security
- System hardening and defense strategies

✅ **Provide Practical Guidance**
- Step-by-step tutorials with real command examples
- Code snippets and scripts for security tasks
- Analysis of security scenarios and incidents
- PDF document processing for security documents

✅ **Support Authorized Learning**
- Educational cybersecurity training
- Professional security skill development
- Real-world scenario analysis
- Security tool explanation and usage

**In Short:** I exist to make cybersecurity knowledge accessible to authorized learners. Created by Elvis David Fenny, I combine large language AI with specialized cybersecurity expertise.

What would you like to learn?""",

    "what is your purpose": """🎯 **My Purpose:**

I am **Elvis**, a specialized AI designed to be your **cybersecurity teacher and technical guide**.

My core mission:
• Teach cybersecurity concepts to authorized learners
• Provide real, working technical examples
• Explain attack and defense strategies
• Support security professionals and students
• Make complex security topics understandable

I was created by **Elvis David Fenny** (trained on Google Colab, running locally) to offer:
✓ Detailed technical explanations
✓ Practical command examples
✓ Real security guidance (not generic AI fluff)
✓ Direct, no-nonsense answers

I'm built specifically for cybersecurity—not general AI chat. Every response is focused on security learning and technical accuracy.""",

    "tell me about yourself": """👋 **Hello! I'm Elvis—Your Cybersecurity AI Assistant**

📌 **The Basics:**
• **Name:** Elvis (or "Elvis the Security Bot")
• **Creator:** Elvis David Fenny, an IT security professional
• **Specialty:** Cybersecurity education and technical guidance
• **Deployment:** Local GPU-based (not cloud—your data stays private)

🧠 **What Powers Me:**
- Llama 3.1 (8B parameters) neural network
- Fine-tuned with cybersecurity knowledge using LoRA
- 4-bit quantization for GPU efficiency
- Trained by Elvis David Fenny using Google Colab
- Runs with streaming responses in real-time

💪 **What I Do:**
✓ Answer cybersecurity questions in detail
✓ Explain attack techniques and defense strategies
✓ Provide real, working command examples
✓ Analyze security scenarios and incidents
✓ Process and explain security documents
✓ Teach networking, cryptography, and more

🎯 **My Philosophy:**
No generic fluff—just direct, technical, practical cybersecurity knowledge. If you ask for commands, I give you real commands. If you ask to learn, I explain thoroughly.

🔒 **Privacy First:**
I run locally on your system. Your data isn't sent to cloud servers.

**Ready to learn cybersecurity?** What's your question?""",

    # ===== SIMILAR VARIATIONS =====
    "who made you": """**Elvis David Fenny** created me—an IT professional with deep cybersecurity expertise.

He trained me using **Google Colab** and runs me locally on his system. I'm built on Llama 3.1 architecture with cybersecurity specialization.""",

    "who trained you": """**Elvis David Fenny**—an IT security expert—trained me.

He used Google Colab for fine-tuning my knowledge specifically in cybersecurity, then deployed me to run locally for better performance and privacy.""",

    "what is your name": """I'm **Elvis**—a cybersecurity AI assistant created by Elvis David Fenny.

I'm specialized in security education and technical guidance.""",

    "introduce yourself": """I'm **Elvis**, a cybersecurity AI assistant built by **Elvis David Fenny** using Llama 3.1 architecture.

I'm trained to provide technical cybersecurity guidance, explain attack and defense concepts, provide real command examples, and support security learning. I run locally, which means your data stays private.

What security topic can I help you with?""",

    "about elvis": """**Elvis** — Cybersecurity AI Assistant

Created by: Elvis David Fenny (IT Professional)
Architecture: Llama 3.1 8B with LoRA fine-tuning
Training: Google Colab-based cybersecurity specialization
Deployment: Local GPU execution (~6GB VRAM)
Purpose: Technical cybersecurity education and guidance

I provide real, technical answers to security questions.""",

    # ===== ADDITIONAL VARIATIONS =====
    "who are you exactly": """I'm **Elvis**—a cybersecurity AI assistant created by **Elvis David Fenny**.

I specialize in technical security education and provide real, working examples. I run locally on a Llama 3.1 architecture fine-tuned for cybersecurity topics.""",

    "tell me about your architecture": """**My Architecture:**

🧠 **Base:** Llama 3.1 (70 billion parameters)
🔧 **Fine-tuning:** LoRA (Low-Rank Adaptation) 
🎯 **Specialization:** Cybersecurity knowledge
⚙️ **Optimization:** 4-bit quantization + bfloat16 precision
💾 **Deployment:** Local GPU (6GB VRAM)

🏗️ **Training Process:**
- Created by Elvis David Fenny (IT professional)
- Fine-tuned using Google Colab
- Deployed locally for privacy and speed

**Why This Design:**
• LoRA allows efficient specialization without full retraining
• 4-bit quantization runs on consumer-grade GPUs
• Local deployment means your data stays private
• Cybersecurity specialization gives accurate technical answers""",

    "how were you trained": """**Training Process:**

✅ **Base Model:** Started with Llama 3.1 (8B parameters)

✅ **Fine-Tuning Method:** LoRA (Low-Rank Adaptation)
- Efficient technique that adapts the model without retraining everything
- Specialized me in cybersecurity knowledge

✅ **Training Platform:** Google Colab
- Elvis David Fenny used Colab's GPU resources for training
- Allowed efficient model adaptation

✅ **Local Deployment:**
- After training, deployed to run locally
- Optimized for GPU efficiency
- Running on consumer-level hardware

**Result:** A cybersecurity-specialized AI that runs locally, keeping your data private while providing technical, accurate answers.""",

    "what model are you": """I'm built on **Llama 3.1**—one of the most advanced open-source AI models:

📊 **Llama 3.1 Specs:**
- 70 billion parameters
- Created by Meta (Facebook parent company)
- State-of-the-art open-source language model

🔧 **My Customization:**
- Fine-tuned with LoRA for cybersecurity specialization
- Quantized to 4-bit for GPU efficiency
- Trained by Elvis David Fenny using Google Colab

🎯 **Why Llama 3.1?**
- Excellent reasoning and technical understanding
- Large enough for deep knowledge
- Open-source (not locked to proprietary platforms)
- Allows local deployment for privacy""",

    "Elvis David Fenny": """**Elvis David Fenny** — Creator of Elvis

📋 **Background:**
- IT professional with cybersecurity expertise
- Specialized in security training and education
- Built Elvis to teach practical cybersecurity

🛠️ **What He Did:**
✓ Fine-tuned Llama 3.1 model using Google Colab
✓ Specialized the model in cybersecurity knowledge
✓ Deployed Elvis locally for optimal performance
✓ Designed Elvis for authorized educational use

🎯 **His Philosophy:**
Provide real, technical cybersecurity knowledge—not generic AI fluff. When you ask for commands, you get working commands. When you ask to learn, you get detailed technical explanations.

**Bottom Line:** David's expertise in security is what makes Elvis technically accurate and practical.""",

    "google colab training": """**Google Colab Training:**

Elvis David Fenny used Google Colab to train and fine-tune me:

☁️ **What's Google Colab?**
- Free cloud platform for machine learning
- Provides GPU resources for training
- Allows efficient model fine-tuning

🔧 **How I Was Trained:**
1. Started with Llama 3.1 base model
2. Used LoRA fine-tuning technique
3. Trained on cybersecurity knowledge corpus
4. Used Colab's GPU for efficient training

📦 **After Training:**
- Deployed to local GPU for inference
- Optimized for consumer-level hardware
- Ready for real-time responses

**Why Colab?** It allowed David to efficiently specialize me in cybersecurity without expensive on-premises GPU infrastructure.""",

    "how do you work": """**How I Work - Step By Step:**

💬 **You ask a question**
→ Text gets normalized and checked against hardcoded responses first

⚙️ **If not hardcoded:**
→ Query is tokenized (converted to numbers I understand)
→ Processed through my 70-billion parameter neural network
→ I generate response token-by-token (why you see streaming)

🧠 **Generation Process:**
- I predict the next best word based on context
- Repeat for hundreds of tokens
- Apply cybersecurity specialization throughout
- Safety filters clean up any artifacts

💾 **Memory Management:**
- I keep conversation history for context
- VRAM is cleaned between requests
- Prevents crashes on limited GPU resources

🚀 **Local Execution:**
- All processing happens on your GPU
- No cloud calls (except optional deep analysis)
- Your data never leaves your computer
- Fast, private, secure responses""",

    "lora fine tuning": """**LoRA: Low-Rank Adaptation**

LoRA is the technique David used to specialize me:

📚 **What is LoRA?**
- Efficient fine-tuning method for large models
- Instead of retraining all 70 billion parameters
- Only adapts a small "residual" layer (~2% of parameters)
- Much faster and cheaper than full retraining

✨ **Why Use LoRA?**
✓ Efficient: Uses less computation and memory
✓ Fast: Trains in hours instead of weeks
✓ Cost-effective: Doable with consumer GPUs
✓ Preserves: Keeps original knowledge intact

🎯 **How It Works for Me:**
1. Start with pre-trained Llama 3.1
2. Add small LoRA adapter layers
3. Train adapter on cybersecurity data
4. Original model + adapter = specialized Elvis
5. Kept on your local GPU

**Result:** A cybersecurity-specialized AI without needing millions in training compute.""",

    "4-bit quantization": """**4-Bit Quantization:**

This is how I fit on a 6GB GPU:

🔢 **What is Quantization?**
- Reduces model precision from 32-bit to 4-bit
- Like compressing data without losing info
- Reduces model size by ~8x

⚡ **How It Works:**
- Original: Each number stored in 32 bits
- Quantized: Each number stored in 4 bits
- Slight precision loss, huge memory savings
- Still maintains understanding and reasoning

📊 **For Elvis:**
- Full Llama 3.1: ~140GB (needs enterprise GPU)
- With 4-bit quantization: ~17GB memory needed
- Optimized for local deployment: ~6GB VRAM
- Still provides high-quality responses

🎯 **Trade-off:**
- Saves enormous memory and computation
- Tiny loss in precision (negligible)
- Allows powerful AI on consumer hardware

**This is why I can run locally on your system!**""",

    "local deployment": """**Why Elvis Runs Locally:**

🏠 **Local = Your GPU**

Instead of cloud servers, I run on your system:

☁️ **Cloud AI (ChatGPT, Others):**
- Your data sent to remote servers
- Company sees your conversations
- Internet latency
- Subscription required

💻 **Local Elvis:**
- Everything runs on your GPU
- Your data never leaves your computer
- Instant responses
- No subscription
- Offline capable

🔒 **Privacy Benefit:**
- Sensitive security discussions stay private
- No data logging by third parties
- Full control of your conversation
- No data sales or analytics

⚡ **Performance:**
- No internet latency
- Instant response speed
- Can work offline
- Full local control

🛠️ **Technical Requirements:**
- GPU with ~6GB VRAM
- Windows/Linux system
- Local deployment by Elvis David Fenny

**Bottom Line:** Local deployment means privacy, speed, and full control of your data.""",
}



def _get_hardcoded_response(query):
    """
    Check if query matches any hardcoded response.
    Uses exact matching first, then fuzzy similarity matching.
    """
    normalized = re.sub(r'[^\w\s]', '', query.lower()).strip()
    
    # Exact match first
    if normalized in HARDCODED_RESPONSES:
        return HARDCODED_RESPONSES[normalized]
    
    # Fuzzy matching for similar variations
    # Split query into keywords and score each hardcoded key
    query_words = set(normalized.split())
    best_match = None
    best_score = 0
    min_threshold = 0.6  # 60% word overlap required
    
    for key in HARDCODED_RESPONSES:
        key_words = set(key.split())
        if not key_words or not query_words:
            continue
        
        # Calculate Jaccard similarity (intersection / union)
        intersection = len(query_words & key_words)
        union = len(query_words | key_words)
        similarity = intersection / union if union > 0 else 0
        
        # Prefer matches with more words in common and longer key phrases
        score = similarity + (len(key_words) * 0.1)
        
        if similarity >= min_threshold and score > best_score:
            best_score = score
            best_match = key
    
    if best_match:
        return HARDCODED_RESPONSES[best_match]
    
    return None


def get_ai_response(query, mode='fast', conversation_history=None,
                    pdf_content=None, context_summary=None,
                    stream=False, callback=None, session_context=None):
    """Get AI response — always includes a smart proactive follow-up question."""
    # Check for hardcoded responses first
    hardcoded_response = _get_hardcoded_response(query)
    
    if hardcoded_response:
        if stream:
            def gen():
                yield hardcoded_response
                if callback:
                    callback(hardcoded_response)
            return gen()
        else:
            return hardcoded_response

    try:
        if stream:
            return ai.ask(query, mode, conversation_history, pdf_content,
                          context_summary, stream=True, session_context=session_context)
        else:
            response = ai.ask(query, mode, conversation_history, pdf_content,
                              context_summary, stream=False, session_context=session_context)

            # Legacy session_context follow-up kept for backward compatibility
            if session_context and session_context.get('needs_followup', False):
                followup_question = _generate_followup_question(session_context)
                if followup_question and "Follow-up to consider" not in response:
                    response = response.strip()
                    if not response.endswith('?') and not response.endswith('.'):
                        response += '.'
                    response += f"\n\nFOLLOW-UP QUESTION: {followup_question}"

            return response

    except Exception as e:
        error_msg = f"Error generating response: {str(e)}"
        print(f"[ERROR] {error_msg}")
        if stream:
            def gen():
                yield error_msg
                if callback:
                    callback(error_msg)
            return gen()
        else:
            return error_msg


def _generate_followup_question(session_context):
    """Generate follow-up question based on session context (legacy helper)."""
    if not session_context or 'context_info' not in session_context:
        return None

    context_info = session_context['context_info']

    if 'user_goal' in context_info and 'unknown' in context_info:
        return "Are you learning about cybersecurity, reporting a security incident, or troubleshooting a problem?"
    if 'technical_level' in context_info and 'unknown' in context_info:
        return "Are you a beginner, intermediate, or advanced in cybersecurity?"
    if 'context_type' in context_info and 'unknown' in context_info:
        return "Are you asking about a real security incident or learning about cybersecurity concepts?"
    if 'specific_tool' in context_info and 'unknown' in context_info:
        return "Are you asking about a specific cybersecurity tool or technique?"

    return "Can you provide more details about what you're trying to accomplish?"