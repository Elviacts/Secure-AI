// ========================================
// CYBERSECURITY RESPONSE HIGHLIGHTER
// Complete working solution for your chatbot
// ========================================

const cyberPatterns = [
  // TERMINAL COMMANDS (lines starting with $, #, >, PS>, C:\>)
  {
    pattern: /(^|\n)(\s*)(\$|#|>|PS>|C:\\>)([^\n]*)/g,
    replacement: '$1$2<span class="terminal-command"><span class="command-prompt">$3</span>$4</span>',
    name: 'terminal-command'
  },
  
  // CODE BLOCKS (```code```)
  {
    pattern: /```(\w+)?\n?([\s\S]*?)```/g,
    replacement: '<div class="code-block">$2</div>',
    name: 'code-block'
  },
  
  // CVE IDs (CVE-YYYY-NNNN)
  {
    pattern: /(CVE-\d{4}-\d+)/gi,
    replacement: '<span class="cve-badge">$1</span>',
    name: 'cve-badge'
  },
  
  // CWE IDs (CWE-NNN)
  {
    pattern: /(CWE-\d+)/gi,
    replacement: '<span class="cwe-badge">$1</span>',
    name: 'cwe-badge'
  },
  
  // CVSS SCORES (CVSS: X.X or CVSS X.X)
  {
    pattern: /(CVSS[: ]?\d\.\d)/gi,
    replacement: '<span class="cvss-badge">$1</span>',
    name: 'cvss-badge'
  },
  
  // IP ADDRESSES IPv4
  {
    pattern: /\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b/g,
    replacement: '<span class="ip-address">$1</span>',
    name: 'ip-address'
  },
  
  // PORTS with protocol (443/tcp, 80/udp)
  {
    pattern: /\b(\d{1,5})\/(tcp|udp|TCP|UDP)\b/gi,
    replacement: '<span class="port-info">$1/$2</span>',
    name: 'port-info'
  },
  
  // MAC ADDRESSES (00:1A:2B:3C:4D:5E)
  {
    pattern: /\b([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})\b/g,
    replacement: '<span class="mac-address">$&</span>',
    name: 'mac-address'
  },
  
  // HASH VALUES (MD5, SHA-1, SHA-256)
  {
    pattern: /\b([a-fA-F0-9]{32}|[a-fA-F0-9]{40}|[a-fA-F0-9]{64})\b/g,
    replacement: '<span class="hash-value">$1</span>',
    name: 'hash-value'
  },
  
  // IMPORTANT ALERTS
  {
    pattern: /(IMPORTANT:|WARNING:|NOTE:|TIP:|CAUTION:|🚨|⚠️|❗|‼️)/gi,
    replacement: '<span class="alert-note">$1</span>',
    name: 'alert-note'
  },
  
  // SECURITY REFERENCES
  {
    pattern: /\b(RFC[-\s]?\d+|NIST[-\s]\w+|OWASP\s*(Top\s*10)?|PCI[-\s]?DSS|GDPR|HIPAA|ISO[-\s]\d+)/gi,
    replacement: '<span class="security-ref">$1</span>',
    name: 'security-ref'
  },
  
  // SECURITY TOOLS (highlight tool names)
  {
    pattern: /\b(nmap|metasploit|wireshark|burpsuite|nessus|openvas|snort|metasploit-framework|john|hashcat|aircrack-ng|sqlmap)\b/gi,
    replacement: '<strong>$1</strong>',
    name: 'security-tool'
  },
  
  // SECURITY LEVELS (High, Medium, Low, Critical)
  {
    pattern: /\b(Critical|High|CRITICAL|HIGH)\b/gi,
    replacement: '<span class="security-level-high">$1</span>',
    name: 'security-level-high'
  },
  {
    pattern: /\b(Medium|MEDIUM)\b/gi,
    replacement: '<span class="security-level-medium">$1</span>',
    name: 'security-level-medium'
  },
  {
    pattern: /\b(Low|LOW)\b/gi,
    replacement: '<span class="security-level-low">$1</span>',
    name: 'security-level-low'
  },
  {
    pattern: /\b(Info|INFO|Informational)\b/gi,
    replacement: '<span class="security-level-info">$1</span>',
    name: 'security-level-info'
  }
];

// Escape HTML to prevent XSS
function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// Main function to format bot responses with cybersecurity highlighting
function formatBotResponse(text) {
  if (!text || typeof text !== 'string') return '';
  
  let formatted = escapeHtml(text);
  
  // Step 1: Process multi-line patterns first (code blocks, terminal commands)
  formatted = formatted
    // Code blocks (handle first)
    .replace(/```(\w+)?\n?([\s\S]*?)```/g, function(match, lang, code) {
      return `<div class="code-block">${escapeHtml(code.trim())}</div>`;
    })
    
    // Terminal commands (whole lines)
    .replace(/(^|\n)(\s*)(\$|#|>|PS>|C:\\>)([^\n]*)/g, function(match, p1, p2, prompt, cmd) {
      return `${p1 || ''}${p2 || ''}<span class="terminal-command"><span class="command-prompt">${prompt}</span>${cmd}</span>`;
    });
  
  // Step 2: Apply all other cybersecurity patterns
  cyberPatterns.forEach(pattern => {
    if (pattern.name !== 'terminal-command' && pattern.name !== 'code-block') {
      formatted = formatted.replace(pattern.pattern, pattern.replacement);
    }
  });
  
  // Step 3: Apply standard markdown formatting
  formatted = formatted
    // Bold (**bold** or __bold__)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/__(.*?)__/g, '<strong>$1</strong>')
    
    // Italic (*italic* or _italic_)
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/_(.*?)_/g, '<em>$1</em>')
    
    // Inline code (`code`)
    .replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>')
    
    // Links [text](url)
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    
    // Email addresses
    .replace(/([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/g, '<a href="mailto:$1">$1</a>')
    
    // URLs (http://, https://, ftp://)
    .replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>')
    
    // Lists (unordered: -, *, +)
    .replace(/^\s*[-*+]\s+(.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>\n?)+/g, function(match) {
      return `<ul>${match}</ul>`;
    })
    
    // Lists (ordered: 1., 2., 3.)
    .replace(/^\s*\d+\.\s+(.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>\n?)+/g, function(match) {
      return `<ol>${match}</ol>`;
    })
    
    // Blockquotes (> text)
    .replace(/^>\s*(.+)$/gm, '<blockquote>$1</blockquote>')
    
    // Horizontal rule (---)
    .replace(/^---\s*$/gm, '<hr>')
    
    // Headers (# Header, ## Header)
    .replace(/^###\s+(.+)$/gm, '<h3>$1</h3>')
    .replace(/^##\s+(.+)$/gm, '<h2>$1</h2>')
    .replace(/^#\s+(.+)$/gm, '<h1>$1</h1>');
  
  // Step 4: Clean up line breaks and whitespace
  formatted = formatted
    .replace(/\n/g, '<br>')
    .replace(/<br><br>/g, '<br>')
    .trim();
  
  // Step 5: Check for emergency keywords (add emergency wrapper if found)
  const emergencyKeywords = [
    /emergency/i, /urgent/i, /critical/i, /important notice/i,
    /alert/i, /warning/i, /immediate action/i, /security breach/i,
    /attack in progress/i, /data leak/i, /hack/i, /exploit/i
  ];
  
  const isEmergency = emergencyKeywords.some(pattern => pattern.test(text));
  if (isEmergency) {
    formatted = `<div class="emergency-message">${formatted}</div>`;
  }
  
  return formatted;
}

// Enhanced version for animated streaming responses
function formatBotResponseForStream(text) {
  const formatted = formatBotResponse(text);
  
  // Add typing animation effect
  return formatted
    .replace(/<span class="terminal-command">/g, '<span class="terminal-command" style="animation: fadeIn 0.5s ease;">')
    .replace(/<span class="cve-badge">/g, '<span class="cve-badge" style="animation: bounceIn 0.3s ease;">')
    .replace(/<span class="alert-note">/g, '<span class="alert-note" style="animation: slideInLeft 0.4s ease;">');
}

// Quick test function
function testHighlighter() {
  const testCases = [
    `Run this command to scan your network:
$ sudo nmap -sS 192.168.1.0/24 -p 22,80,443,8080

**Results:**
- 192.168.1.1:443/tcp (HTTPS) - OPEN
- 192.168.1.10:22/tcp (SSH) - OPEN
- 192.168.1.25:8080/tcp (HTTP Proxy) - OPEN

⚠️ IMPORTANT: Found CVE-2021-44228 on port 8080!
CVSS: 9.8 - Critical severity

Check CWE-89 for SQL injection vulnerabilities.

MAC address of attacker: 00:1A:2B:3C:4D:5E
MD5 hash of suspicious file: 5d41402abc4b2a76b9719d911017c592

Follow OWASP Top 10 and NIST-800-53 guidelines.

\`\`\`python
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(('192.168.1.25', 8080))
\`\`\`

> Always validate user input to prevent injection attacks.`,

    `Simple example: Use \`nmap\` to check open ports. CVE-2022-12345 is patched.`
  ];
  
  testCases.forEach((test, i) => {
    console.log(`\n=== Test Case ${i + 1} ===`);
    console.log('Input:', test.substring(0, 100) + '...');
    console.log('Output:', formatBotResponse(test));
  });
}

// Make functions globally available
if (typeof window !== 'undefined') {
  window.formatBotResponse = formatBotResponse;
  window.formatBotResponseForStream = formatBotResponseForStream;
  window.testHighlighter = testHighlighter;
  window.cyberPatterns = cyberPatterns;
}

console.log('✅ Cybersecurity Highlighter loaded successfully!');
console.log('Call testHighlighter() to see examples.');