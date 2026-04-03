
const FloatingChatButton = ({ onClick, isOpen }) => {
    return (
        <button
            onClick={onClick}
            className={`
        fixed bottom-6 right-6 z-50
        w-16 h-16 rounded-full
        bg-gradient-to-br from-blue-500 via-purple-500 to-pink-500
        shadow-2xl hover:shadow-blue-500/50
        transform transition-all duration-300 ease-out
        hover:scale-110 active:scale-95
        ${isOpen ? 'rotate-90 opacity-0 pointer-events-none' : 'rotate-0 opacity-100'}
        animate-pulse-slow
        backdrop-blur-sm
        group
      `}
            aria-label="Open AI Assistant"
        >
            {/* Glow effect */}
            <div className="absolute inset-0 rounded-full bg-gradient-to-br from-blue-400 to-purple-600 opacity-0 group-hover:opacity-30 blur-xl transition-opacity duration-300" />

            {/* Icon */}
            <div className="relative flex items-center justify-center w-full h-full">
                <svg
                    className="w-8 h-8 text-white transform transition-transform duration-300 group-hover:rotate-12"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                    xmlns="http://www.w3.org/2000/svg"
                >
                    <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
                    />
                </svg>
            </div>

            {/* Notification badge (optional) */}
            <div className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 rounded-full border-2 border-white flex items-center justify-center">
                <span className="text-white text-xs font-bold">1</span>
            </div>
        </button>
    );
};

export default FloatingChatButton;
