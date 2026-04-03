# AI Assistant Chatbot UI

A modern, beautiful AI assistant chatbot interface built with React and Tailwind CSS.

## 🎨 Features

- **Modern Design**: Clean, gradient-based UI inspired by ChatGPT and modern AI tools
- **Smooth Animations**: Subtle animations and transitions for premium feel
- **Floating Chat Button**: Eye-catching button with pulse animation and hover effects
- **Chat Panel**: Full-featured chat interface with:
  - User/Assistant message differentiation
  - Typing indicators
  - Timestamps
  - Smooth scrolling
  - Quick action buttons
- **Dark Mode Support**: Fully styled for both light and dark themes
- **Mobile Responsive**: Works perfectly on all screen sizes
- **Component-Based**: Modular React components for easy customization

## 📦 Components

1. **FloatingChatButton.jsx** - Animated floating button in bottom-right corner
2. **AssistantChatPanel.jsx** - Main chat panel with header and messages
3. **ChatMessage.jsx** - Individual message component with avatars
4. **ChatInput.jsx** - Input field with send button and quick actions
5. **ChatbotApp.jsx** - Main app component combining all pieces

## 🚀 Getting Started

### Installation

```bash
cd static/chatbot
npm install
```

### Development

```bash
npm run dev
```

This will start the Vite dev server at `http://localhost:3000`

### Build for Production

```bash
npm run build
```

The built files will be in the `dist` folder.

## 🎯 Usage

The chatbot is currently in demo mode. To connect to your backend:

1. Update the `handleSendMessage` function in `AssistantChatPanel.jsx`
2. Add your API endpoint
3. Handle the response and update messages state

Example:
```javascript
const handleSendMessage = async (text) => {
  // Add user message
  const userMessage = { /* ... */ };
  setMessages(prev => [...prev, userMessage]);

  // Call your API
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: text })
  });
  
  const data = await response.json();
  
  // Add assistant response
  const assistantMessage = {
    id: Date.now(),
    text: data.response,
    isUser: false,
    timestamp: new Date().toLocaleTimeString()
  };
  setMessages(prev => [...prev, assistantMessage]);
};
```

## 🎨 Customization

### Colors
Edit `tailwind.config.js` to change the color scheme:
```javascript
colors: {
  primary: {
    500: '#3b82f6', // Change this
  }
}
```

### Animations
Modify animations in `styles.css` or `tailwind.config.js`

### Assistant Name
Change "AnyWebsite Assistant" in `AssistantChatPanel.jsx`

## 📱 Responsive Design

The chatbot automatically adjusts for:
- Desktop: 400px width panel
- Tablet: Optimized spacing
- Mobile: Full-width panel (can be customized)

## 🌙 Dark Mode

Dark mode is supported via Tailwind's `dark:` classes. Toggle by adding/removing the `dark` class on the `<html>` element.

## 🔧 Tech Stack

- **React 18** - UI framework
- **Tailwind CSS 3** - Styling
- **Vite** - Build tool
- **PostCSS** - CSS processing

## 📄 License

Part of the AnyWebsite Hub project.
