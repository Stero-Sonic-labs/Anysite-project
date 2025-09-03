#!/usr/bin/env python3
"""
Script to clear all data from all database tables.
This will delete all records from all tables but keep the table structure intact.
"""

from app import app, db
from models import Tool, User, Prompt, Post, Category, ToolBookmark, PromptBookmark, ToolVote, PromptVote, PostVote, FollowedCategory, UserActivity, UserNotification, PromptLike, PostLike, ToolReview, PostComment, ToolCategory

# All model classes
ALL_MODELS = [
    ToolCategory,  # Clear this first due to foreign key relationships
    ToolBookmark, PromptBookmark, ToolVote, PromptVote, PostVote, 
    FollowedCategory, UserActivity, UserNotification, PromptLike, PostLike, 
    ToolReview, PostComment, Prompt, Post, Tool, User, Category
]

def clear_all_tables():
    """Clear all data from all tables"""
    try:
        with app.app_context():
            print("Starting cleanup for all tables...")
            print("=" * 50)
            
            total_deleted = 0
            
            for model_class in ALL_MODELS:
                try:
                    # Get the count of records before deletion
                    record_count = model_class.query.count()
                    if record_count > 0:
                        # Delete all records
                        model_class.query.delete()
                        print(f"✓ Cleared {record_count:3} records from {model_class.__name__}")
                        total_deleted += record_count
                    else:
                        print(f"  {model_class.__name__:20} | Already empty")
                except Exception as e:
                    print(f"✗ Error clearing {model_class.__name__}: {e}")
            
            # Commit all changes
            db.session.commit()
            
            print("=" * 50)
            print(f"Total records deleted: {total_deleted}")
            print("✅ All tables cleared successfully!")
            
    except Exception as e:
        print(f"Error occurred while clearing tables: {e}")
        db.session.rollback()

if __name__ == '__main__':
    clear_all_tables()
