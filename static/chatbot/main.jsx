import React from 'react';
import ReactDOM from 'react-dom/client';
import ChatbotApp from './ChatbotApp';
import './styles.css';

// Check if we are running in standalone mode or embedded
const rootElement = document.getElementById('chatbot-root') || document.getElementById('root');

if (rootElement) {
    ReactDOM.createRoot(rootElement).render(
        <React.StrictMode>
            <ChatbotApp />
        </React.StrictMode>,
    )
}
