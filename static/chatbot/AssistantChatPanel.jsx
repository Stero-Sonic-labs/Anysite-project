import { useEffect, useRef, useState } from 'react';
import ChatInput from './ChatInput';
import ChatMessage from './ChatMessage';

const TypingIndicator = () => (
    <div className="flex justify-start mb-4">
        <div className="flex items-end gap-2 max-w-[80%]">
            <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg">
                <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
            </div>
            <div className="px-4 py-3 rounded-2xl rounded-bl-sm bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 shadow-md">
                <div className="flex gap-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
            </div>
        </div>
    </div>
);

const AssistantChatPanel = ({ isOpen, onClose }) => {
    const [messages, setMessages] = useState([
        {
            id: 1,
            text: "👋 Hi! I'm Zesika_AI. I can help you discover AI tools, answer questions, and guide you through our platform. How can I assist you today?",
            isUser: false,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
    ]);
    const [isTyping, setIsTyping] = useState(false);
    const [sessionId, setSessionId] = useState(() => {
        // Generate or retrieve session ID
        let sid = localStorage.getItem('chatbot_session_id');
        if (!sid) {
            sid = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('chatbot_session_id', sid);
        }
        return sid;
    });
    const messagesEndRef = useRef(null);
    const chatContainerRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, isTyping]);

    const handleSendMessage = async (text) => {
        // Add user message
        const userMessage = {
            id: Date.now(),
            text,
            isUser: true,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        setMessages(prev => [...prev, userMessage]);

        // Show typing indicator
        setIsTyping(true);

        try {
            // Call Flask API endpoint
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: text,
                    sessionId: sessionId
                })
            });

            const data = await response.json();

            // Hide typing indicator
            setIsTyping(false);

            // Get the full response text
            const fullText = data.message || "Sorry, I couldn't process that request.";

            // Create assistant message with empty text initially
            const assistantMessageId = Date.now() + 1;
            const assistantMessage = {
                id: assistantMessageId,
                text: '',
                isUser: false,
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                isStreaming: true
            };
            setMessages(prev => [...prev, assistantMessage]);

            // Streaming text animation (ChatGPT-like)
            let currentIndex = 0;
            const streamInterval = setInterval(() => {
                if (currentIndex < fullText.length) {
                    const char = fullText[currentIndex];
                    setMessages(prev => prev.map(msg =>
                        msg.id === assistantMessageId
                            ? { ...msg, text: msg.text + char }
                            : msg
                    ));
                    currentIndex++;
                } else {
                    // Streaming complete
                    setMessages(prev => prev.map(msg =>
                        msg.id === assistantMessageId
                            ? { ...msg, isStreaming: false }
                            : msg
                    ));
                    clearInterval(streamInterval);
                }
            }, 30); // 30ms per character = ChatGPT-like speed

            // Update session ID if provided
            if (data.sessionId) {
                setSessionId(data.sessionId);
                localStorage.setItem('chatbot_session_id', data.sessionId);
            }

        } catch (error) {
            console.error('Chat API error:', error);
            setIsTyping(false);

            // Show error message
            const errorMessage = {
                id: Date.now() + 1,
                text: "Sorry, I'm having trouble connecting right now. Please try again later.",
                isUser: false,
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            };
            setMessages(prev => [...prev, errorMessage]);
        }
    };

    return (
        <div
            className={`
        fixed bottom-6 right-6 z-40
        w-[400px] h-[600px]
        bg-white dark:bg-gray-900
        rounded-2xl shadow-2xl
        flex flex-col
        transform transition-all duration-300 ease-out
        ${isOpen ? 'scale-100 opacity-100' : 'scale-95 opacity-0 pointer-events-none'}
        border border-gray-200 dark:border-gray-700
        overflow-hidden
      `}
        >
            {/* Header */}
            <div className="flex items-center justify-between p-4 bg-gradient-to-r from-blue-500 via-purple-500 to-pink-500 text-white">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center">
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                        </svg>
                    </div>
                    <div>
                        <h3 className="font-semibold text-lg">Zesika_AI</h3>
                        <div className="flex items-center gap-1 text-sm opacity-90">
                            <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
                            <span>Online</span>
                        </div>
                    </div>
                </div>

                {/* Close button */}
                <button
                    onClick={onClose}
                    className="w-8 h-8 rounded-full hover:bg-white/20 flex items-center justify-center transition-colors"
                    aria-label="Close chat"
                >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                </button>
            </div>

            {/* Messages area */}
            <div
                ref={chatContainerRef}
                className="flex-1 overflow-y-auto p-4 bg-gray-50 dark:bg-gray-800 space-y-4"
                style={{
                    backgroundImage: 'radial-gradient(circle at 1px 1px, rgb(209 213 219 / 0.3) 1px, transparent 0)',
                    backgroundSize: '20px 20px'
                }}
            >
                {messages.map((message) => (
                    <ChatMessage
                        key={message.id}
                        message={message.text}
                        isUser={message.isUser}
                        timestamp={message.timestamp}
                    />
                ))}

                {isTyping && <TypingIndicator />}

                <div ref={messagesEndRef} />
            </div>

            {/* Input area */}
            <ChatInput onSendMessage={handleSendMessage} disabled={isTyping} />
        </div>
    );
};

export default AssistantChatPanel;
