import { useState } from 'react';

const ChatInput = ({ onSendMessage, disabled }) => {
    const [message, setMessage] = useState('');

    const handleSubmit = (e) => {
        e.preventDefault();
        if (message.trim() && !disabled) {
            onSendMessage(message);
            setMessage('');
        }
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit(e);
        }
    };

    return (
        <form onSubmit={handleSubmit} className="p-4 bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700">
            <div className="flex items-end gap-2">
                {/* Input field */}
                <div className="flex-1 relative">
                    <textarea
                        value={message}
                        onChange={(e) => setMessage(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder="Type your message..."
                        disabled={disabled}
                        rows={1}
                        className="
              w-full px-4 py-3 pr-12
              bg-gray-50 dark:bg-gray-900
              border border-gray-300 dark:border-gray-600
              rounded-2xl
              resize-none
              focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent
              disabled:opacity-50 disabled:cursor-not-allowed
              text-gray-800 dark:text-gray-100
              placeholder-gray-400 dark:placeholder-gray-500
              transition-all duration-200
              max-h-32 overflow-y-auto
            "
                        style={{
                            minHeight: '48px',
                            height: 'auto',
                        }}
                    />

                    {/* Character count (optional) */}
                    {message.length > 0 && (
                        <div className="absolute bottom-2 right-2 text-xs text-gray-400">
                            {message.length}
                        </div>
                    )}
                </div>

                {/* Send button */}
                <button
                    type="submit"
                    disabled={!message.trim() || disabled}
                    className="
            flex-shrink-0
            w-12 h-12
            bg-gradient-to-br from-blue-500 to-purple-600
            hover:from-blue-600 hover:to-purple-700
            disabled:from-gray-300 disabled:to-gray-400
            text-white
            rounded-2xl
            flex items-center justify-center
            transition-all duration-200
            transform hover:scale-105 active:scale-95
            disabled:cursor-not-allowed disabled:transform-none
            shadow-lg hover:shadow-xl
            disabled:shadow-none
          "
                    aria-label="Send message"
                >
                    <svg
                        className="w-5 h-5 transform rotate-45"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                    >
                        <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
                        />
                    </svg>
                </button>
            </div>

            {/* Quick actions (optional) */}
            <div className="flex gap-2 mt-2">
                <button
                    type="button"
                    className="text-xs px-3 py-1 rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
                    onClick={() => setMessage('Help me find AI tools for...')}
                >
                    💡 Find tools
                </button>
                <button
                    type="button"
                    className="text-xs px-3 py-1 rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
                    onClick={() => setMessage('What are the best tools for...')}
                >
                    ⭐ Best tools
                </button>
            </div>
        </form>
    );
};

export default ChatInput;
