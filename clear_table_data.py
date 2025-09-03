#!/usr/bin/env python3
"""
Script to clear all data from a specified database table.
This will delete all records from the specified table but keep the table structure intact.
"""

import sys
from app import app, db
from models import Tool, User, Prompt, Post, Category, ToolBookmark, PromptBookmark, ToolVote, PromptVote, PostVote, FollowedCategory, UserActivity, UserNotification, PromptLike, PostLike, ToolReview, PostComment

# Map table names to their model classes
TABLE_MODELS = {
    'tool': Tool,
    'user': User,
    'prompt': Prompt,
    'post': Post,
    'category': Category,
    'tool_bookmark': ToolBookmark,
    'prompt_bookmark': PromptBookmark,
    'tool_vote': ToolVote,
    'prompt_vote': PromptVote,
    'post_vote': PostVote,
    'followed_category': FollowedCategory,
    'user_activity': UserActivity,
    'user_notification': UserNotification,
    'prompt_like': PromptLike,
    'post_like': PostLike,
    'tool_review': ToolReview,
    'post_comment': PostComment
}

def clear_table_data(table_name: str) -> bool:
    """Clear all data from the specified table"""
    try:
        with app.app_context():
            # Check if table name exists
            if table_name.lower() not in TABLE_MODELS:
                print(f"Error: Table '{table_name}' not found.")
                print(f"Available tables: {', '.join(TABLE_MODELS.keys())}")
                return False
            
            model_class = TABLE_MODELS[table_name.lower()]
            
            # Get the count of records before deletion
            record_count = model_class.query.count()
            print(f"Found {record_count} records in the '{table_name}' table")
            
            if record_count == 0:
                print(f"Table '{table_name}' is already empty.")
                return True
            
            # Delete all records
            model_class.query.delete()
            db.session.commit()
            
            print(f"Successfully deleted {record_count} records from the '{table_name}' table")
            print(f"Table '{table_name}' is now empty")
            return True
            
    except Exception as e:
        print(f"Error occurred while clearing table '{table_name}': {e}")
        db.session.rollback()
        return False

def show_table_info():
    """Show information about all available tables"""
    print("Available database tables:")
    print("-" * 50)
    
    with app.app_context():
        for table_name, model_class in TABLE_MODELS.items():
            try:
                count = model_class.query.count()
                print(f"{table_name:20} | Records: {count:4}")
            except Exception as e:
                print(f"{table_name:20} | Error: {e}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python clear_table_data.py <table_name>")
        print("\nExamples:")
        print("  python clear_table_data.py tool")
        print("  python clear_table_data.py user")
        print("  python clear_table_data.py prompt")
        print("\nTo see all available tables:")
        print("  python clear_table_data.py --list")
        sys.exit(1)
    
    table_name = sys.argv[1]
    
    if table_name == "--list":
        show_table_info()
        return
    
    print(f"Starting cleanup for table: {table_name}")
    print("=" * 50)
    
    success = clear_table_data(table_name)
    
    if success:
        print("\n✅ Table cleanup completed successfully!")
    else:
        print("\n❌ Table cleanup failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()

