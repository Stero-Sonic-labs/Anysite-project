import { processMessage } from './markdownUtils.jsx';

const ChatMessage = ({ message, isUser, timestamp }) => {
    // Process message: convert markdown to HTML for bot messages
    const displayContent = isUser ? message : processMessage(message);

    return (
        <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4 animate-fadeIn`}>
            <div className={`flex ${isUser ? 'flex-row-reverse' : 'flex-row'} items-end max-w-[80%] gap-2`}>
                {/* Avatar */}
                {!isUser && (
                    <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg">
                        <svg
                            className="w-5 h-5 text-white"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                        >
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                            />
                        </svg>
                    </div>
                )}

                {/* Message bubble */}
                <div
                    className={`
            relative px-4 py-3 rounded-2xl shadow-md
            ${isUser
                            ? 'bg-gradient-to-br from-blue-500 to-blue-600 text-white rounded-br-sm'
                            : 'bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-100 rounded-bl-sm border border-gray-200 dark:border-gray-700'
                        }
            transform transition-all duration-200 hover:shadow-lg
          `}
                >
                    {isUser ? (
                        <p className="text-sm leading-relaxed whitespace-pre-wrap break-words">
                            {message}
                        </p>
                    ) : (
                        <div
                            className="text-sm leading-relaxed break-words prose prose-sm dark:prose-invert max-w-none"
                            dangerouslySetInnerHTML={{ __html: displayContent }}
                        />
                    )}


                    {/* Timestamp */}
                    {timestamp && (
                        <span className={`
              text-xs mt-1 block
              ${isUser ? 'text-blue-100' : 'text-gray-500 dark:text-gray-400'}
            `}>
                            {timestamp}
                        </span>
                    )}
                </div>

                {/* User avatar */}
                {isUser && (
                    <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-gray-400 to-gray-600 flex items-center justify-center shadow-lg">
                        <svg
                            className="w-5 h-5 text-white"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                        >
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                            />
                        </svg>
                    </div>
                )}
            </div>
        </div>
    );
};

export default ChatMessage;
