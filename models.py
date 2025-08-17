from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    avatar = db.Column(db.String(20), default='👤')
    points = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    badges = db.Column(db.Text, default='[]')  # JSON string
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_badges(self):
        return json.loads(self.badges)
    
    def add_badge(self, badge):
        badges = self.get_badges()
        if badge not in badges:
            badges.append(badge)
            self.badges = json.dumps(badges)
    
    def add_points(self, points):
        """Add points and recalculate level"""
        self.points += points
        self.level = self.calculate_level()
    
    def calculate_level(self):
        """Calculate level based on points (every 100 points = 1 level)"""
        return max(1, (self.points // 100) + 1)
    
    def get_saved_tools(self):
        """Get all tools bookmarked by this user"""
        return [bookmark.tool for bookmark in self.tool_bookmarks]
    
    def get_saved_prompts(self):
        """Get all prompts bookmarked by this user"""
        return [bookmark.prompt for bookmark in self.prompt_bookmarks]
    
    def get_followed_categories(self):
        """Get all categories followed by this user"""
        return [follow.category for follow in self.followed_categories]

class Tool(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    short_description = db.Column(db.String(200), nullable=False)
    logo = db.Column(db.String(10), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    rating = db.Column(db.Float, default=0.0)
    review_count = db.Column(db.Integer, default=0)
    pricing = db.Column(db.String(20), nullable=False)
    website = db.Column(db.String(200), nullable=False)
    features = db.Column(db.Text, default='[]')  # JSON string
    integrations = db.Column(db.Text, default='[]')  # JSON string
    tags = db.Column(db.Text, default='[]')  # JSON string

class Prompt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    tool = db.Column(db.String(100), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    author = db.relationship('User', backref='prompts')
    upvotes = db.Column(db.Integer, default=0)
    downvotes = db.Column(db.Integer, default=0)
    likes = db.Column(db.Integer, default=0)
    tags = db.Column(db.Text, default='[]')  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    author = db.relationship('User', backref='posts')
    upvotes = db.Column(db.Integer, default=0)
    comments = db.Column(db.Integer, default=0)
    likes = db.Column(db.Integer, default=0)
    tags = db.Column(db.Text, default='[]')  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    icon = db.Column(db.String(10), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    tool_count = db.Column(db.Integer, default=0)

# New models for user actions

class ToolBookmark(db.Model):
    """User bookmarks for tools"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    tool_id = db.Column(db.Integer, db.ForeignKey('tool.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='tool_bookmarks')
    tool = db.relationship('Tool', backref='bookmarks')

class PromptBookmark(db.Model):
    """User bookmarks for prompts"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt_id = db.Column(db.Integer, db.ForeignKey('prompt.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='prompt_bookmarks')
    prompt = db.relationship('Prompt', backref='bookmarks')

class ToolVote(db.Model):
    """User votes on tools"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    tool_id = db.Column(db.Integer, db.ForeignKey('tool.id'), nullable=False)
    vote_type = db.Column(db.String(10), nullable=False)  # 'upvote' or 'downvote'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='tool_votes')
    tool = db.relationship('Tool', backref='votes')

class PromptVote(db.Model):
    """User votes on prompts"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt_id = db.Column(db.Integer, db.ForeignKey('prompt.id'), nullable=False)
    vote_type = db.Column(db.String(10), nullable=False)  # 'upvote' or 'downvote'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='prompt_votes')
    prompt = db.relationship('Prompt', backref='votes')

class PostVote(db.Model):
    """User votes on posts"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    vote_type = db.Column(db.String(10), nullable=False)  # 'upvote' or 'downvote'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='post_votes')
    post = db.relationship('Post', backref='votes')

class FollowedCategory(db.Model):
    """Categories that users follow"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='followed_categories')
    category = db.relationship('Category', backref='followers')

class UserActivity(db.Model):
    """Track user activities for points and badges"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    activity_type = db.Column(db.String(50), nullable=False)  # 'bookmark_tool', 'vote_prompt', etc.
    points_earned = db.Column(db.Integer, default=0)
    description = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='activities')

class UserNotification(db.Model):
    """User notifications"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    notification_type = db.Column(db.String(50), nullable=False)  # 'upvote', 'badge', 'new_tool', etc.
    title = db.Column(db.String(100), nullable=False)
    message = db.Column(db.String(200), nullable=False)
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='notifications')

class PromptLike(db.Model):
    """User likes for prompts"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt_id = db.Column(db.Integer, db.ForeignKey('prompt.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='prompt_likes')
    prompt = db.relationship('Prompt', backref='likes_relationship')
    
    # Ensure a user can only like a prompt once
    __table_args__ = (db.UniqueConstraint('user_id', 'prompt_id', name='unique_prompt_like'),)

class PostLike(db.Model):
    """User likes for posts"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='post_likes')
    post = db.relationship('Post', backref='likes_relationship')
    
    # Ensure a user can only like a post once
    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='unique_post_like'),)
