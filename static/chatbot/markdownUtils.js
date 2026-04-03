/**
 * =============================================================================
 * MARKDOWN TO HTML CONVERTER FOR CHATBOT
 * =============================================================================
 * Purpose: Converts markdown text from n8n responses into structured HTML
 * Use Case: Formats AI responses with proper styling for headings, lists, links, etc.
 * =============================================================================
 */

/**
 * Convert markdown text to structured HTML
 * 
 * SUPPORTED MARKDOWN:
 * - ## Headings (h2, h3, h4)
 * - **Bold text**
 * - *Italic text*
 * - [Link text](url)
 * - * Bullet lists
 * - 1. Numbered lists
 * - `Code inline`
 * - > Blockquotes
 * - --- Horizontal rules
 * 
 * @param {string} markdown - Raw markdown text
 * @returns {string} HTML string with proper formatting
 */
export function markdownToHtml(markdown) {
    if (!markdown) return '';

    let html = markdown;

    // STEP 1: Convert headings (##, ###, ####)
    html = html.replace(/^#### (.*$)/gim, '<h4 class="text-md font-bold mt-4 mb-2 text-gray-800 dark:text-gray-100">$1</h4>');
    html = html.replace(/^### (.*$)/gim, '<h3 class="text-lg font-bold mt-4 mb-2 text-gray-800 dark:text-gray-100">$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2 class="text-xl font-bold mt-4 mb-3 text-gray-900 dark:text-white flex items-center gap-2">$1</h2>');

    // STEP 2: Convert bold text (**text**)
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-gray-900 dark:text-white">$1</strong>');

    // STEP 3: Convert italic text (*text*)
    html = html.replace(/\*(.+?)\*/g, '<em class="italic">$1</em>');

    // STEP 4: Convert links [text](url)
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 underline font-medium transition-colors">$1</a>');

    // STEP 5: Convert inline code `code`
    html = html.replace(/`([^`]+)`/g, '<code class="bg-gray-100 dark:bg-gray-700 px-1.5 py-0.5 rounded text-sm font-mono text-pink-600 dark:text-pink-400">$1</code>');

    // STEP 6: Convert blockquotes (> text)
    html = html.replace(/^&gt; (.*$)/gim, '<blockquote class="border-l-4 border-blue-500 pl-4 italic text-gray-700 dark:text-gray-300 my-2">$1</blockquote>');
    html = html.replace(/^> (.*$)/gim, '<blockquote class="border-l-4 border-blue-500 pl-4 italic text-gray-700 dark:text-gray-300 my-2">$1</blockquote>');

    // STEP 7: Convert horizontal rules (---)
    html = html.replace(/^---$/gim, '<hr class="my-4 border-gray-300 dark:border-gray-600" />');

    // STEP 8: Convert unordered lists (* item)
    // Split by lines and process lists
    const lines = html.split('\n');
    let inList = false;
    let listType = null;
    const processedLines = [];

    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        const bulletMatch = line.match(/^\s*\* (.+)$/);
        const numberedMatch = line.match(/^\s*\d+\.\s(.+)$/);

        if (bulletMatch) {
            // Bullet list item
            if (!inList || listType !== 'ul') {
                if (inList) processedLines.push(`</${listType}>`);
                processedLines.push('<ul class="list-none space-y-2 my-3 ml-2">');
                inList = true;
                listType = 'ul';
            }
            processedLines.push(`<li class="flex items-start gap-2"><span class="text-blue-500 mt-1">•</span><span class="flex-1">${bulletMatch[1]}</span></li>`);
        } else if (numberedMatch) {
            // Numbered list item
            if (!inList || listType !== 'ol') {
                if (inList) processedLines.push(`</${listType}>`);
                processedLines.push('<ol class="list-decimal list-inside space-y-2 my-3 ml-2">');
                inList = true;
                listType = 'ol';
            }
            processedLines.push(`<li class="ml-2">${numberedMatch[1]}</li>`);
        } else {
            // Not a list item
            if (inList) {
                processedLines.push(`</${listType}>`);
                inList = false;
                listType = null;
            }
            processedLines.push(line);
        }
    }

    // Close any open list
    if (inList) {
        processedLines.push(`</${listType}>`);
    }

    html = processedLines.join('\n');

    // STEP 9: Convert line breaks to <br> (but not inside HTML tags)
    html = html.replace(/\n(?!<)/g, '<br />');

    // STEP 10: Wrap in container div
    html = `<div class="markdown-content">${html}</div>`;

    return html;
}

/**
 * Sanitize HTML to prevent XSS attacks
 * Basic sanitization - removes script tags and dangerous attributes
 * 
 * @param {string} html - HTML string to sanitize
 * @returns {string} Sanitized HTML
 */
export function sanitizeHtml(html) {
    if (!html) return '';

    // Remove script tags
    html = html.replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '');

    // Remove event handlers (onclick, onerror, etc.)
    html = html.replace(/\s*on\w+\s*=\s*["'][^"']*["']/gi, '');
    html = html.replace(/\s*on\w+\s*=\s*[^\s>]*/gi, '');

    // Remove javascript: protocol
    html = html.replace(/javascript:/gi, '');

    return html;
}

/**
 * Process message for display in chatbot
 * Converts markdown to HTML and sanitizes
 * 
 * @param {string} message - Raw message text
 * @returns {string} Processed HTML ready for display
 */
export function processMessage(message) {
    if (!message) return '';

    // Convert markdown to HTML
    let html = markdownToHtml(message);

    // Sanitize to prevent XSS
    html = sanitizeHtml(html);

    return html;
}
