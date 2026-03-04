# Product Requirement Document (PRD) - AnySite Hub (AI Tools Hub)

## 1. Project Overview
AnySite Hub (also known as AI Tools Hub) is a comprehensive web platform designed to help users discover, compare, and learn about AI tools, prompts, and workflows. The platform serves as a directory and community hub for AI enthusiasts and professionals.

## 2. Technology Stack
- **Backend**: Python (Flask Framework)
- **Database**: 
  - Primary: SQLite (Development) / PostgreSQL (Production ready) via SQLAlchemy
  - Vector Database: (Implied for RAG functionality)
- **Frontend**: HTML5, Jinja2 Templates, Vanilla CSS, TailwindCSS (via CDN)
- **Search/AI**: RAG (Retrieval-Augmented Generation) Agent

## 3. Features Implemented

### 3.1. User Authentication & Management
- **Registration & Login**: Secure user registration and login system using Flask-Login.
- **Password Management**: Forgot password and reset password functionality using email tokens.
- **User Profile**:
  - Dashboard to view saved tools and activities.
  - Gamification system (Points, Levels, Badges like "First Contribution", "Top Contributor").
  - Avatar support.

### 3.2. AI Tools Directory
- **Tool Listing**: 
  - Categorized display of AI tools (Writing, Design, Coding, etc.).
  - Search functionality (Basic and Advanced with filters).
  - Sorting (Popularity, Rating, Newest).
- **Tool Details**: 
  - Comprehensive view including Description, Pricing, Website link, Tags.
  - User Reviews and Ratings.
  - "Save/Bookmark" functionality.
- **Ingestion Pipeline**:
  - **CSV Ingestion**: Automated script (`import_csv.py`) to bulk import tools from `student_tools_curated.csv`.
  - **Deduplication**: Logic to prevent duplicate tool entries.
  - **Data Validation**: Checks for required fields (Name, Website).

### 3.3. Admin Capabilities
- **Admin Panel**: Dedicated route (`/admin/add-tool`) for internal use.
- **Manual Tool Addition**: 
  - Form to add new tools directly from the browser.
  - Fields: Name, Website, Short Description, Full Description, Category (Dropdown sourced from DB), Pricing (Free/Freemium/Paid), Tags.
  - Integration with the existing ingestion pipeline.

### 3.4. Community & Prompts
- **Prompts Library**: 
  - Discovery of AI prompts for various tools (ChatGPT, Midjourney, etc.).
  - Voting system (Upvotes/Downvotes).
- **Community Forum**: 
  - Users can create posts and discuss topics.
  - Commenting system on posts.
  - Voting on posts.

### 3.5. RAG AI Agent
- **Overview**: An intelligent conversational agent built into the platform (`/ai-agent`).
- **Functionality**:
  - **Data Source**: Ingests tool data directly from the verified CSV dataset.
  - **Vector Storage**: Stores processed tool data in a vector database for semantic search.
  - **Retrieval**: Uses Retrieval-Augmented Generation (RAG) to understand user queries (e.g., "I need a tool for video editing") and recommend specific tools from the database.
  - **UI**: Dedicated chat interface with typing indicators and formatted tool recommendations.

### 3.6. SEO & Performance
- **SEO Optimization**:
  - Dynamic `sitemap.xml` generation.
  - `robots.txt` configuration.
  - Meta tags (Title, Description, OpenGraph, Twitter Cards) for all pages.
  - Canonical URLs.
  - Structured Data (JSON-LD).
- **Performance**:
  - Google Analytics and Microsoft Clarity integration.

## 4. Data Models (Schema)
- **User**: ID, Username, Email, Password Hash, Points, Badges, Authentication Tokens.
- **Tool**: ID, Name, Description, Category, Pricing, Website, Ratings, Review Count.
- **Prompt**: ID, Title, Content, Tool Reference, Author, Votes.
- **Post/Comment**: Community interactions.
- **Votes/Bookmarks**: User engagement tracking.

## 5. Current Workflow Status
- **Data Ingestion**: A robust pipeline exists to move data from CSV -> Database -> Vector DB (for RAG).
- **Admin Workflow**: Admins can easily add missing tools via the web interface.
- **User Journey**: Users can Search -> Discover -> Review -> Save tools, or ask the AI Agent for recommendations.

## 6. Future Scope (Not yet implemented)
- Admin Edit/Delete tool functionality.
- Role-based access control (RBAC) optimization.
- Advanced Analytics Dashboard.
