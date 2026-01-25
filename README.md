# AnySite Hub

A feature-rich Flask web application for sharing, reviewing, and discovering AI tools, prompts, and posts.

## 🚀 Features

*   **User Authentication**: Secure signup/login with email verification and password reset.
*   **OAuth Integration**: Sign in with Google.
*   **Community Features**: 
    *   Voting system (Upvotes/Downvotes) for tools, prompts, and posts.
    *   Comments and replies.
    *   User profiles with levels, badges, and activity tracking.
*   **Content Management**:
    *   AI Tools directory with categories, ratings, and reviews.
    *   Prompt library with tagging.
    *   Community posts.
*   **Performance**:
    *   Rate limiting (Flask-Limiter).
    *   Response compression (Flask-Compress).
    *   Database connection pooling.
*   **SEO Optimized**: Dynamic sitemap, meta tags, and robots.txt generation.

## 🛠️ Tech Stack

*   **Backend**: Python, Flask
*   **Database**: SQLAlchemy (SQLite for dev, PostgreSQL supported for prod)
*   **Templates**: Jinja2 (Serverside Rendering)
*   **Styling**: HTML/CSS (Static assets)
*   **Other**: Redis (optional, for rate limiting)

## 📋 Prerequisites

*   Python 3.10+
*   pip
*   (Optional) Redis server

## ⚡ Installation

1.  **Clone the repository**
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```

2.  **Create and activate a virtual environment**
    ```bash
    # Windows
    python -m venv venv
    venv\Scripts\activate

    # macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install dependencies**
    ```bash
    pip install -r requirements.txt
    ```

## ⚙️ Configuration

Create a `.env` file in the root directory and configure the following variables:

```ini
# Core Secrets
SECRET_KEY=change-this-to-a-secure-random-string

# Database (Defaults to SQLite if not set)
# DATABASE_URL=postgresql://user:password@localhost/dbname

# OAuth (Google)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret

# Email / SMTP (For verification & resets)
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your-email@example.com
SMTP_PASSWORD=your-email-password
MAIL_SENDER=no-reply@yourdomain.com
EMAIL_VERIFY_SALT=unique-salt-string

# Rate Limiting (Optional - defaults to memory)
# RATELIMIT_STORAGE_URI=redis://localhost:6379/0
```

## 🏃‍♂️ Running the App

**Development Mode:**

```bash
flask run --debug
```

The application will be available at `http://localhost:5000`.

**Production:**

It is recommended to use Gunicorn (included in requirements):

```bash
gunicorn -w 4 -k gevent app:app
```

## 🐳 Docker

A `Dockerfile` is included for containerized deployment.

```bash
# Build the image
docker build -t anysite-hub .

# Run the container
docker run -p 5000:5000 --env-file .env anysite-hub
```
