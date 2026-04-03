/**
 * Markdown to HTML Converter for Chatbot
 * Converts markdown from n8n responses into formatted HTML
 */

export function markdownToHtml(markdown) {
    if (!markdown) return '';

    let html = markdown;

    // Convert headings
    html = html.replace(/^#### (.*$)/gim, '<h4 class="text-md font-bold mt-4 mb-2 text-gray-800 dark:text-gray-100">$1</h4>');
    html = html.replace(/^### (.*$)/gim, '<h3 class="text-lg font-bold mt-4 mb-2 text-gray-800 dark:text-gray-100">$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2 class="text-xl font-bold mt-4 mb-3 text-gray-900 dark:text-white flex items-center gap-2">$1</h2>');

    // Convert bold text (**text**)
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-gray-900 dark:text-white">$1</strong>');

    // Convert italic text (*text*) - but not bullet points
    html = html.replace(/(?<!\*)\*([^*\n]+)\*(?!\*)/g, '<em class="italic">$1</em>');

    // Convert links [text](url)
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 underline font-medium transition-colors">$1</a>');

    // Convert inline code `code`
    html = html.replace(/`([^`]+)`/g, '<code class="bg-gray-100 dark:bg-gray-700 px-1.5 py-0.5 rounded text-sm font-mono text-pink-600 dark:text-pink-400">$1</code>');

    // Convert blockquotes
    html = html.replace(/^> (.*$)/gim, '<blockquote class="border-l-4 border-blue-500 pl-4 italic text-gray-700 dark:text-gray-300 my-2">$1</blockquote>');

    // Convert horizontal rules
    html = html.replace(/^---$/gim, '<hr class="my-4 border-gray-300 dark:border-gray-600" />');

    // Process lists
    const lines = html.split('\n');
    let inList = false;
    let listType = null;
    const processedLines = [];

    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        const bulletMatch = line.match(/^\s*\* (.+)$/);
        const numberedMatch = line.match(/^\s*\d+\.\s(.+)$/);

        if (bulletMatch) {
            if (!inList || listType !== 'ul') {
                if (inList) processedLines.push('</' + listType + '>');
                processedLines.push('<ul class="list-none space-y-2 my-3 ml-2">');
                inList = true;
                listType = 'ul';
            }
            processedLines.push('<li class="flex items-start gap-2"><span class="text-blue-500 mt-1">•</span><span class="flex-1">' + bulletMatch[1] + '</span></li>');
        } else if (numberedMatch) {
            if (!inList || listType !== 'ol') {
                if (inList) processedLines.push('</' + listType + '>');
                processedLines.push('<ol class="list-decimal list-inside space-y-2 my-3 ml-2">');
                inList = true;
                listType = 'ol';
            }
            processedLines.push('<li class="ml-2">' + numberedMatch[1] + '</li>');
        } else {
            if (inList) {
                processedLines.push('</' + listType + '>');
                inList = false;
                listType = null;
            }
            processedLines.push(line);
        }
    }

    if (inList) {
        processedLines.push('</' + listType + '>');
    }

    html = processedLines.join('\n');

    // Convert remaining line breaks
    html = html.replace(/\n(?!<)/g, '<br />');

    return '<div class="markdown-content">' + html + '</div>';
}

export function sanitizeHtml(html) {
    if (!html) return '';
    html = html.replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '');
    html = html.replace(/\s*on\w+\s*=\s*["'][^"']*["']/gi, '');
    html = html.replace(/javascript:/gi, '');
    return html;
}

export function processMessage(message) {
    if (!message) return '';
    return sanitizeHtml(markdownToHtml(message));
}
