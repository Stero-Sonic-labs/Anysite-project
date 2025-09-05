# Database Guide (SQLite + SQLAlchemy)

This project uses Flask with SQLAlchemy and SQLite. The ORM models live in `models.py`. The app bootstraps the database on startup and seeds sample data when empty.

## Models Overview

- User
  - Core: `username`, `email`, `password_hash`, `avatar`, `points`, `level`, `badges`, `joined_at`
  - Rels: `posts`, `prompts`, bookmarks, votes, likes, activities, notifications
- Tool
  - Core: `name`, `description`, `short_description`, `logo`, `category`, `pricing`, `website`
  - Meta: `rating`, `review_count`, `features`, `integrations`, `tags`
  - Helpers: `get_all_categories()`, `get_merged_category_string()`, `add_category()`
- Prompt
  - Core: `title`, `content`, `category`, `tool`, `tool_id`, `tool_website`, `author_id`
  - Meta: `upvotes`, `downvotes`, `likes`, `tags`, `created_at`
- Post
  - Core: `title`, `content`, `author_id`, `type`
  - Meta: `upvotes`, `comments`, `likes`, `tags`, `created_at`
  - `type`: `post` | `review` | `tutorial` | `question` | `discussion`
- Category
  - Core: `name`, `icon`, `description`, `tool_count`
- Linking/Actions
  - `ToolCategory` (tool↔category_name), `ToolBookmark`, `PromptBookmark`
  - `ToolVote`, `PromptVote`, `PostVote` (up/down)
  - `PromptLike`, `PostLike`, `CommentLike`
  - `UserActivity`, `UserNotification`
  - `PostComment` (threaded via `parent_comment_id`)

## Initialization Flow

Happens in `app.py` under `if __name__ == '__main__':`

1. `db.create_all()` creates tables if missing.
2. Lightweight migration for `post.type` column (SQLite):
   - Checks `PRAGMA table_info(post)`; if `type` is missing, runs
     `ALTER TABLE post ADD COLUMN type VARCHAR(20) NOT NULL DEFAULT 'post'`.
3. Seeds sample data with `sample_data.create_sample_data()` if no tools exist.

SQLite DB file lives in `instance/ai_tools_hub.db`.

## First-Time Setup

- Create venv and install deps
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

- Run the app (auto-creates DB and seeds when empty)
```bash
python app.py
```
Open `http://localhost:5000`.

## Resetting the Database

- Stop the app, delete `instance/ai_tools_hub.db`, then `python app.py` to recreate.
- Or use provided utility scripts (review them first): `clear_all_tables.py`, `clear_table_data.py`.

## Common Programmatic Ops (via API)

- Create post
```http
POST /api/upload/post
{ "title": "...", "content": "...", "tags": ["a","b"], "type": "discussion" }
```
- Comment on post
```http
POST /api/comment/post/<post_id>
{ "content": "..." }
```
- Vote / like endpoints exist for posts, prompts, and comments (see `app.py`).

## Evolving the Schema

For small additions on SQLite, prefer `ALTER TABLE ... ADD COLUMN` with a default, guarded by a startup check (see `post.type`). For complex changes (rename/drop), consider Alembic migrations or table-recreate-copy patterns.

## Troubleshooting

- Error: `no such column: post.type`
  - Restart the app after updating code; the startup migration will add the column.
- Windows: database locked
  - Ensure the server is stopped and DB viewers are closed before deleting/recreating the file.

---
This document summarizes the current schema and init flow. For production, adopt a full migration tool like Alembic.
