import { useState } from 'react';
import AssistantChatPanel from './AssistantChatPanel';
import FloatingChatButton from './FloatingChatButton';

const ChatbotApp = () => {
    const [isChatOpen, setIsChatOpen] = useState(false);

    const toggleChat = () => {
        setIsChatOpen(!isChatOpen);
    };

    return (
        <>
            <FloatingChatButton onClick={toggleChat} isOpen={isChatOpen} />
            <AssistantChatPanel isOpen={isChatOpen} onClose={() => setIsChatOpen(false)} />
        </>
    );
};

export default ChatbotApp;
