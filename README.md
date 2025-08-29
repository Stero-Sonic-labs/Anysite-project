# AI Tools Hub

A comprehensive platform for discovering, comparing, and using AI tools. Built with Flask and modern web technologies.

## Features

- **Tool Directory**: Browse thousands of AI tools across various categories
- **AI Agent**: Get personalized tool recommendations based on your needs
- **Community**: Share prompts, posts, and engage with other users
- **User Dashboard**: Track your saved tools, prompts, and activities
- **Search & Filter**: Find tools by category, pricing, rating, and more
- **Tool Details**: Comprehensive tool information with features, integrations, and reviews

## Recent Fixes

### Tool Detail Page Functionality ✅

**Issue**: "View Details" buttons on the home page and "Explore Tool" buttons on the categories page were not working properly.

**Solution**: 
- Fixed the `tool_detail.html` template to display actual tool information instead of home page content
- Implemented proper tool detail layout with:
  - Tool header with logo, name, description, rating, and pricing
  - Action buttons for visiting website and bookmarking
  - Tool stats sidebar
  - Detailed sections for description, features, and integrations
  - Similar tools and related prompts sections
  - Reviews section (placeholder)
  - Working bookmark functionality with JavaScript

**Files Modified**:
- `templates/tool_detail.html` - Complete rewrite with proper tool detail layout
- `test_tool_detail.py` - Test script to verify functionality

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application**:
   ```bash
   python app.py
   ```

3. **Access the application**:
   - Home page: http://localhost:5000
   - Categories: http://localhost:5000/categories
   - Tool details: http://localhost:5000/tool/{tool_id}

## Testing

Run the test script to verify tool detail functionality:
```bash
python test_tool_detail.py
```

## Project Structure

```
anysite_hub/
├── app.py                 # Main Flask application
├── models.py              # Database models
├── sample_data.py         # Sample data generation
├── requirements.txt       # Python dependencies
├── templates/             # HTML templates
│   ├── base.html         # Base template
│   ├── home.html         # Home page
│   ├── categories.html   # Tool categories page
│   ├── tool_detail.html  # Tool detail page (FIXED)
│   ├── prompts.html      # Prompts page
│   ├── community.html    # Community page
│   ├── dashboard.html    # User dashboard
│   ├── login.html        # Login page
│   └── register.html     # Registration page
└── instance/             # Database files
```

## Key Features

### Tool Discovery
- Browse tools by category
- Search and filter functionality
- Sort by popularity, rating, or name
- View detailed tool information

### Tool Detail Pages
- Comprehensive tool information
- Features and integrations lists
- Rating and review system
- Bookmark functionality
- Similar tools recommendations

### User Features
- User registration and authentication
- Save favorite tools and prompts
- Track activity and earn points
- Badge system for achievements
- Community engagement

### AI Agent
- Get personalized tool recommendations
- Natural language queries
- Smart matching based on needs

## Technologies Used

- **Backend**: Flask, SQLAlchemy
- **Frontend**: HTML5, CSS3 (Tailwind CSS), JavaScript
- **Database**: SQLite
- **Authentication**: Flask-Login
- **Icons**: Font Awesome, Heroicons

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.
