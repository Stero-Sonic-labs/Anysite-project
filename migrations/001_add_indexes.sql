-- =============================================================================
-- AnySite Hub - Database Indexes Migration
-- Purpose: Improve query performance on frequently accessed columns
-- Run: psql -d your_database -f 001_add_indexes.sql
-- =============================================================================

-- Tool indexes
CREATE INDEX IF NOT EXISTS idx_tool_category ON tool(category);
CREATE INDEX IF NOT EXISTS idx_tool_pricing ON tool(pricing);
CREATE INDEX IF NOT EXISTS idx_tool_rating ON tool(rating DESC);
CREATE INDEX IF NOT EXISTS idx_tool_review_count ON tool(review_count DESC);
CREATE INDEX IF NOT EXISTS idx_tool_name_search ON tool(name);
CREATE INDEX IF NOT EXISTS idx_tool_short_desc ON tool(short_description);

-- ToolCategory indexes
CREATE INDEX IF NOT EXISTS idx_tool_category_tool_id ON tool_category(tool_id);
CREATE INDEX IF NOT EXISTS idx_tool_category_name ON tool_category(category_name);

-- User indexes
CREATE INDEX IF NOT EXISTS idx_user_email ON "user"(email);
CREATE INDEX IF NOT EXISTS idx_user_username ON "user"(username);
CREATE INDEX IF NOT EXISTS idx_user_email_verified ON "user"(email_verified);

-- Prompt indexes
CREATE INDEX IF NOT EXISTS idx_prompt_author ON prompt(author_id);
CREATE INDEX IF NOT EXISTS idx_prompt_category ON prompt(category);
CREATE INDEX IF NOT EXISTS idx_prompt_created_at ON prompt(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_prompt_upvotes ON prompt(upvotes DESC);

-- Post indexes
CREATE INDEX IF NOT EXISTS idx_post_author ON post(author_id);
CREATE INDEX IF NOT EXISTS idx_post_created_at ON post(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_post_upvotes ON post(upvotes DESC);
CREATE INDEX IF NOT EXISTS idx_post_type ON post(type);

-- Bookmark indexes
CREATE INDEX IF NOT EXISTS idx_tool_bookmark_user ON tool_bookmark(user_id);
CREATE INDEX IF NOT EXISTS idx_tool_bookmark_tool ON tool_bookmark(tool_id);
CREATE INDEX IF NOT EXISTS idx_prompt_bookmark_user ON prompt_bookmark(user_id);
CREATE INDEX IF NOT EXISTS idx_prompt_bookmark_prompt ON prompt_bookmark(prompt_id);

-- Vote indexes
CREATE INDEX IF NOT EXISTS idx_tool_vote_user ON tool_vote(user_id);
CREATE INDEX IF NOT EXISTS idx_tool_vote_tool ON tool_vote(tool_id);
CREATE INDEX IF NOT EXISTS idx_prompt_vote_user ON prompt_vote(user_id);
CREATE INDEX IF NOT EXISTS idx_prompt_vote_prompt ON prompt_vote(prompt_id);
CREATE INDEX IF NOT EXISTS idx_post_vote_user ON post_vote(user_id);
CREATE INDEX IF NOT EXISTS idx_post_vote_post ON post_vote(post_id);

-- Review indexes
CREATE INDEX IF NOT EXISTS idx_tool_review_user ON tool_review(user_id);
CREATE INDEX IF NOT EXISTS idx_tool_review_tool ON tool_review(tool_id);
CREATE INDEX IF NOT EXISTS idx_tool_review_rating ON tool_review(rating);

-- Comment indexes
CREATE INDEX IF NOT EXISTS idx_post_comment_post ON post_comment(post_id);
CREATE INDEX IF NOT EXISTS idx_post_comment_user ON post_comment(user_id);
CREATE INDEX IF NOT EXISTS idx_post_comment_parent ON post_comment(parent_comment_id);

-- Notification indexes
CREATE INDEX IF NOT EXISTS idx_user_notification_user ON user_notification(user_id);
CREATE INDEX IF NOT EXISTS idx_user_notification_read ON user_notification(read);
CREATE INDEX IF NOT EXISTS idx_user_notification_created ON user_notification(created_at DESC);

-- Activity indexes
CREATE INDEX IF NOT EXISTS idx_user_activity_user ON user_activity(user_id);
CREATE INDEX IF NOT EXISTS idx_user_activity_type ON user_activity(activity_type);
CREATE INDEX IF NOT EXISTS idx_user_activity_created ON user_activity(created_at DESC);

-- Followed category indexes
CREATE INDEX IF NOT EXISTS idx_followed_category_user ON followed_category(user_id);
CREATE INDEX IF NOT EXISTS idx_followed_category_category ON followed_category(category_id);

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_tool_category_pricing ON tool(category, pricing);
CREATE INDEX IF NOT EXISTS idx_tool_rating_reviews ON tool(rating DESC, review_count DESC);
CREATE INDEX IF NOT EXISTS idx_prompt_category_created ON prompt(category, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_post_type_created ON post(type, created_at DESC);

-- Index analysis (run this to verify indexes were created)
-- SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'tool' ORDER BY indexname;
