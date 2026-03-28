// markdown-formatter.js - Smart Markdown Converter for AI Responses

/**
 * Converts plain text AI responses to properly formatted markdown HTML
 * Automatically detects patterns and applies appropriate formatting
 */

class MarkdownFormatter {
    constructor() {
        // Patterns for automatic detection
        this.patterns = {
            // Headers - lines that look like titles
            header1: /^([A-Z][^.!?\n]{10,60})$/gm,
            header2: /^([0-9]+\.\s+[A-Z][^.!?\n]{5,50})$/gm,
            
            // Bold patterns
            boldKeywords: /\*\*([^*]+)\*\*/g,
            boldCaps: /\b([A-Z][A-Z\s]{2,})\b/g, // ALL CAPS
            boldImportant: /\b(IMPORTANT|NOTE|WARNING|CRITICAL|MANDATORY|REQUIRED|MUST)\b/gi,
            
            // Lists
            bulletList: /^[•\-\*]\s+(.+)$/gm,
            numberedList: /^(\d+[\.\)])\s+(.+)$/gm,
            
            // Code blocks
            inlineCode: /`([^`]+)`/g,
            codeBlock: /```(\w+)?\n([\s\S]+?)```/g,
            
            // Links and URLs
            markdown_link: /\[([^\]]+)\]\(([^)]+)\)/g,
            bare_url: /(?<!href=["'])(https?:\/\/[^\s<>"]+)/gi,
            
            // Special formatting
            italic: /\*([^*]+)\*/g,
            strikethrough: /~~([^~]+)~~/g,
            
            // Questions (for follow-ups)
            questions: /^(.+\?)$/gm,
            
            // Emojis and icons
            emoji: /([\u{1F300}-\u{1F9FF}])/gu,
            
            // Blockquotes
            blockquote: /^>\s+(.+)$/gm,
        };
    }

    /**
     * Main conversion method
     */
    format(text) {
        if (!text || typeof text !== 'string') return '';
        
        let html = text;
        
        // Step 1: Protect code blocks first
        const codeBlocks = [];
        html = html.replace(this.patterns.codeBlock, (match, lang, code) => {
            const placeholder = `__CODE_BLOCK_${codeBlocks.length}__`;
            codeBlocks.push(this.formatCodeBlock(code.trim(), lang));
            return placeholder;
        });
        
        // Step 2: Protect inline code
        const inlineCodes = [];
        html = html.replace(this.patterns.inlineCode, (match, code) => {
            const placeholder = `__INLINE_CODE_${inlineCodes.length}__`;
            inlineCodes.push(`<code class="inline-code">${this.escapeHtml(code)}</code>`);
            return placeholder;
        });
        
        // Step 3: Auto-detect and format headers
        html = this.autoDetectHeaders(html);
        
        // Step 4: Format lists
        html = this.formatLists(html);
        
        // Step 5: Format bold patterns
        html = this.formatBold(html);
        
        // Step 6: Format italic
        html = html.replace(this.patterns.italic, '<em>$1</em>');
        
        // Step 7: Format strikethrough
        html = html.replace(this.patterns.strikethrough, '<del>$1</del>');
        
        // Step 8: Format blockquotes
        html = html.replace(this.patterns.blockquote, '<blockquote>$1</blockquote>');
        
        // Step 9: Format links
        html = this.formatLinks(html);
        
        // Step 10: Format questions with special styling
        html = this.formatQuestions(html);
        
        // Step 11: Convert line breaks to paragraphs
        html = this.formatParagraphs(html);
        
        // Step 12: Restore code blocks
        codeBlocks.forEach((block, i) => {
            html = html.replace(`__CODE_BLOCK_${i}__`, block);
        });
        
        // Step 13: Restore inline code
        inlineCodes.forEach((code, i) => {
            html = html.replace(`__INLINE_CODE_${i}__`, code);
        });
        
        return html;
    }

    /**
     * Auto-detect headers from text patterns
     */
    autoDetectHeaders(text) {
        const lines = text.split('\n');
        const formatted = [];
        
        for (let i = 0; i < lines.length; i++) {
            const line = lines[i].trim();
            const nextLine = i < lines.length - 1 ? lines[i + 1].trim() : '';
            
            // Skip if empty
            if (!line) {
                formatted.push(line);
                continue;
            }
            
            // Pattern 1: Line followed by empty line (likely a heading)
            if (line.length > 10 && line.length < 60 && !line.endsWith('.') && 
                !line.endsWith('!') && !line.endsWith('?') && nextLine === '') {
                formatted.push(`<h3 class="auto-header">${line}</h3>`);
                continue;
            }
            
            // Pattern 2: Numbered sections (1. Title, 2. Title)
            const numberedMatch = line.match(/^(\d+)\.\s+([A-Z][^.!?]{5,50})$/);
            if (numberedMatch) {
                formatted.push(`<h3 class="numbered-header"><span class="header-number">${numberedMatch[1]}.</span> ${numberedMatch[2]}</h3>`);
                continue;
            }
            
            // Pattern 3: ALL CAPS lines (but not too long)
            if (line === line.toUpperCase() && line.length > 5 && line.length < 50 && /[A-Z]/.test(line)) {
                formatted.push(`<h4 class="caps-header">${line}</h4>`);
                continue;
            }
            
            // Pattern 4: Lines with colons at the end (Key Points:)
            if (line.match(/^[A-Z][^:]{5,40}:$/)) {
                formatted.push(`<h4 class="colon-header">${line}</h4>`);
                continue;
            }
            
            formatted.push(line);
        }
        
        return formatted.join('\n');
    }

    /**
     * Format bold text patterns
     */
    formatBold(text) {
        // Markdown bold
        text = text.replace(this.patterns.boldKeywords, '<strong>$1</strong>');
        
        // Important keywords
        text = text.replace(this.patterns.boldImportant, '<strong class="important">$1</strong>');
        
        // ALL CAPS words (but not entire sentences)
        text = text.replace(/\b([A-Z]{3,})\b(?![A-Z])/g, '<strong class="caps">$1</strong>');
        
        return text;
    }

    /**
     * Format lists (bulleted and numbered)
     */
    formatLists(text) {
        const lines = text.split('\n');
        const result = [];
        let inList = false;
        let listType = null;
        let listItems = [];
        
        for (const line of lines) {
            const bulletMatch = line.match(/^[•\-\*]\s+(.+)$/);
            const numberedMatch = line.match(/^(\d+)[\.\)]\s+(.+)$/);
            
            if (bulletMatch) {
                if (!inList || listType !== 'ul') {
                    if (inList) {
                        result.push(this.wrapList(listItems, listType));
                        listItems = [];
                    }
                    inList = true;
                    listType = 'ul';
                }
                listItems.push(bulletMatch[1]);
            } else if (numberedMatch) {
                if (!inList || listType !== 'ol') {
                    if (inList) {
                        result.push(this.wrapList(listItems, listType));
                        listItems = [];
                    }
                    inList = true;
                    listType = 'ol';
                }
                listItems.push(numberedMatch[2]);
            } else {
                if (inList) {
                    result.push(this.wrapList(listItems, listType));
                    listItems = [];
                    inList = false;
                    listType = null;
                }
                result.push(line);
            }
        }
        
        if (inList) {
            result.push(this.wrapList(listItems, listType));
        }
        
        return result.join('\n');
    }

    wrapList(items, type) {
        const tag = type === 'ul' ? 'ul' : 'ol';
        const itemsHtml = items.map(item => `<li>${item}</li>`).join('');
        return `<${tag} class="formatted-list">${itemsHtml}</${tag}>`;
    }

    /**
     * Format code blocks with syntax highlighting
     */
    formatCodeBlock(code, language = '') {
        const escaped = this.escapeHtml(code);
        return `<pre class="code-block"><code class="language-${language}">${escaped}</code></pre>`;
    }

    /**
     * Format links
     */
    formatLinks(text) {
        // Markdown links
        text = text.replace(this.patterns.markdown_link, '<a href="$2" target="_blank" rel="noopener">$1 <i class="fas fa-external-link-alt"></i></a>');
        
        // Bare URLs
        text = text.replace(this.patterns.bare_url, '<a href="$1" target="_blank" rel="noopener">$1</a>');
        
        return text;
    }

    /**
     * Format questions with special styling
     */
    formatQuestions(text) {
        const lines = text.split('\n');
        const formatted = lines.map(line => {
            if (line.trim().endsWith('?') && line.trim().length > 10) {
                return `<p class="question-line">${line.trim()}</p>`;
            }
            return line;
        });
        return formatted.join('\n');
    }

    /**
     * Convert double line breaks to paragraphs
     */
    formatParagraphs(text) {
        // Split by double newlines
        const paragraphs = text.split(/\n\n+/);
        
        return paragraphs.map(para => {
            para = para.trim();
            
            // Skip if already wrapped in HTML
            if (para.startsWith('<')) {
                return para;
            }
            
            // Skip if empty
            if (!para) {
                return '';
            }
            
            // Convert single newlines to <br>
            para = para.replace(/\n/g, '<br>');
            
            return `<p>${para}</p>`;
        }).filter(p => p).join('\n');
    }

    /**
     * Escape HTML special characters
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Create global instance
const markdownFormatter = new MarkdownFormatter();

/**
 * Main function to format bot responses
 */
function formatBotResponse(text) {
    return markdownFormatter.format(text);
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { formatBotResponse, MarkdownFormatter };
}