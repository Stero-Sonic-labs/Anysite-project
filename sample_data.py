from models import db, User, Tool, Prompt, Post, Category, ToolBookmark, PromptBookmark, ToolVote, PromptVote, PostVote, FollowedCategory, UserActivity, UserNotification
from werkzeug.security import generate_password_hash
import json
from datetime import datetime, timedelta

def create_sample_data():
    # Create categories
    categories_data = [
        {'name': 'Writing', 'icon': '✍️', 'description': 'Content creation and writing assistance', 'tool_count': 45},
        {'name': 'Design', 'icon': '🎨', 'description': 'Image generation and design tools', 'tool_count': 32},
        {'name': 'Coding', 'icon': '💻', 'description': 'Programming and development assistance', 'tool_count': 28},
        {'name': 'Marketing', 'icon': '📈', 'description': 'Marketing and sales optimization', 'tool_count': 38},
        {'name': 'Research', 'icon': '🔍', 'description': 'Information gathering and analysis', 'tool_count': 24},
        {'name': 'Productivity', 'icon': '⚡', 'description': 'Task management and efficiency', 'tool_count': 31},
        {'name': 'Business', 'icon': '💼', 'description': 'Business automation and processes', 'tool_count': 22},
        {'name': 'Education', 'icon': '🎓', 'description': 'Learning and educational tools', 'tool_count': 19}
    ]
    
    categories = []
    for cat_data in categories_data:
        category = Category(**cat_data)
        db.session.add(category)
        categories.append(category)
    
    # Create sample users
    users_data = [
        {
            'username': 'sarah_johnson',
            'email': 'sarah@example.com',
            'password_hash': generate_password_hash('password123'),
            'avatar': '👩‍💼',
            'points': 2847,
            'level': 15,
            'badges': json.dumps(['Top Contributor', 'Marketing Expert', 'Early Adopter'])
        },
        {
            'username': 'mike_chen',
            'email': 'mike@example.com',
            'password_hash': generate_password_hash('password123'),
            'avatar': '👨‍💻',
            'points': 2156,
            'level': 12,
            'badges': json.dumps(['Code Master', 'Helpful Member'])
        },
        {
            'username': 'alex_rivera',
            'email': 'alex@example.com',
            'password_hash': generate_password_hash('password123'),
            'avatar': '🎨',
            'points': 1923,
            'level': 11,
            'badges': json.dumps(['Creative Genius', 'Art Specialist'])
        }
    ]
    
    users = []
    for user_data in users_data:
        user = User(**user_data)
        db.session.add(user)
        users.append(user)
    
    # Create tools
    tools_data = [
        {
            'name': 'ChatGPT',
            'description': 'Advanced conversational AI that can help with writing, analysis, coding, and creative tasks.',
            'short_description': 'Advanced conversational AI for various tasks',
            'logo': '🤖',
            'category': 'Writing',
            'rating': 4.8,
            'review_count': 15420,
            'pricing': 'Freemium',
            'website': 'https://chat.openai.com',
            'features': json.dumps(['Natural language processing', 'Code generation', 'Creative writing', 'Data analysis']),
            'integrations': json.dumps(['API', 'Zapier', 'Slack']),
            'tags': json.dumps(['AI', 'Writing', 'Coding', 'Analysis'])
        },
        {
            'name': 'Midjourney',
            'description': 'AI-powered image generation tool that creates stunning artwork from text descriptions.',
            'short_description': 'AI image generation from text',
            'logo': '🎨',
            'category': 'Design',
            'rating': 4.7,
            'review_count': 8930,
            'pricing': 'Paid',
            'website': 'https://midjourney.com',
            'features': json.dumps(['Text-to-image', 'Style variations', 'High resolution', 'Commercial use']),
            'integrations': json.dumps(['Discord', 'API']),
            'tags': json.dumps(['AI', 'Design', 'Art', 'Creative'])
        },
        {
            'name': 'Notion AI',
            'description': 'Integrated AI assistant within Notion for writing, brainstorming, and organizing content.',
            'short_description': 'AI assistant integrated in Notion',
            'logo': '📝',
            'category': 'Productivity',
            'rating': 4.6,
            'review_count': 5670,
            'pricing': 'Freemium',
            'website': 'https://notion.so',
            'features': json.dumps(['Writing assistance', 'Content organization', 'Brainstorming', 'Task management']),
            'integrations': json.dumps(['Notion', 'API']),
            'tags': json.dumps(['AI', 'Productivity', 'Writing', 'Organization'])
        },
        {
            'name': 'GitHub Copilot',
            'description': 'AI pair programmer that helps write code faster with intelligent suggestions.',
            'short_description': 'AI coding assistant',
            'logo': '💻',
            'category': 'Coding',
            'rating': 4.5,
            'review_count': 12340,
            'pricing': 'Paid',
            'website': 'https://github.com/features/copilot',
            'features': json.dumps(['Code completion', 'Multiple languages', 'Context-aware', 'IDE integration']),
            'integrations': json.dumps(['VS Code', 'GitHub', 'JetBrains']),
            'tags': json.dumps(['AI', 'Coding', 'Development', 'Programming'])
        },
        {
            'name': 'Copy.ai',
            'description': 'AI copywriting tool for creating marketing content, emails, and social media posts.',
            'short_description': 'AI copywriting for marketing',
            'logo': '✍️',
            'category': 'Marketing',
            'rating': 4.4,
            'review_count': 3450,
            'pricing': 'Freemium',
            'website': 'https://copy.ai',
            'features': json.dumps(['Marketing copy', 'Email templates', 'Social media', 'Blog posts']),
            'integrations': json.dumps(['API', 'Chrome extension']),
            'tags': json.dumps(['AI', 'Marketing', 'Copywriting', 'Content'])
        },
        {
            'name': 'Perplexity AI',
            'description': 'AI-powered search engine that provides accurate answers with sources.',
            'short_description': 'AI search with sources',
            'logo': '🔍',
            'category': 'Research',
            'rating': 4.6,
            'review_count': 2890,
            'pricing': 'Freemium',
            'website': 'https://perplexity.ai',
            'features': json.dumps(['Source citations', 'Real-time search', 'Follow-up questions', 'Academic research']),
            'integrations': json.dumps(['API', 'Chrome extension']),
            'tags': json.dumps(['AI', 'Search', 'Research', 'Information'])
        }
    ]
    
    tools = []
    for tool_data in tools_data:
        tool = Tool(**tool_data)
        db.session.add(tool)
        tools.append(tool)
    
    # Create prompts
    prompts_data = [
        {
            'title': 'Marketing Email Template',
            'content': 'Write a compelling marketing email for [product/service] targeting [audience]. Include a subject line, personalized greeting, value proposition, social proof, and clear call-to-action.',
            'category': 'Marketing',
            'tool': 'ChatGPT',
            'author_id': 1,
            'upvotes': 245,
            'downvotes': 12,
            'tags': json.dumps(['email', 'marketing', 'conversion'])
        },
        {
            'title': 'Code Review Assistant',
            'content': 'Review this code for bugs, performance issues, and best practices. Provide specific suggestions for improvement: [paste code here]',
            'category': 'Coding',
            'tool': 'ChatGPT',
            'author_id': 2,
            'upvotes': 189,
            'downvotes': 8,
            'tags': json.dumps(['coding', 'review', 'debugging'])
        },
        {
            'title': 'Fantasy Art Style',
            'content': 'a mystical fantasy landscape with floating islands, ethereal lighting, ancient ruins covered in glowing moss, magical creatures in the distance --ar 16:9 --v 6',
            'category': 'Art',
            'tool': 'Midjourney',
            'author_id': 3,
            'upvotes': 312,
            'downvotes': 15,
            'tags': json.dumps(['fantasy', 'landscape', 'mystical'])
        }
    ]
    
    prompts = []
    for prompt_data in prompts_data:
        prompt = Prompt(**prompt_data)
        db.session.add(prompt)
        prompts.append(prompt)
    
    # Create posts
    posts_data = [
        {
            'title': 'How I Use ChatGPT to 10x My Content Creation',
            'content': 'Sharing my workflow for using ChatGPT to generate, refine, and optimize content across multiple platforms. The key is in the prompt engineering and iterative refinement process...',
            'author_id': 1,
            'upvotes': 187,
            'comments': 23,
            'tags': json.dumps(['ChatGPT', 'Content', 'Productivity'])
        },
        {
            'title': 'Midjourney vs DALL-E 3: Comprehensive Comparison',
            'content': 'After testing both tools extensively, here\'s my detailed comparison covering quality, pricing, and use cases. Both have their strengths, but here\'s what I found...',
            'author_id': 3,
            'upvotes': 234,
            'comments': 45,
            'tags': json.dumps(['Midjourney', 'DALL-E', 'Comparison'])
        },
        {
            'title': 'Building an AI-Powered Development Workflow',
            'content': 'How I integrated GitHub Copilot, ChatGPT, and other AI tools to streamline my development process. The combination has increased my productivity by 300%...',
            'author_id': 2,
            'upvotes': 156,
            'comments': 18,
            'tags': json.dumps(['Development', 'Workflow', 'Automation'])
        }
    ]
    
    posts = []
    for post_data in posts_data:
        post = Post(**post_data)
        db.session.add(post)
        posts.append(post)
    
    # Commit to get IDs
    db.session.commit()
    
    # Create sample user actions
    
    # Tool bookmarks
    tool_bookmarks_data = [
        {'user_id': 1, 'tool_id': 1},  # Sarah bookmarks ChatGPT
        {'user_id': 1, 'tool_id': 5},  # Sarah bookmarks Copy.ai
        {'user_id': 2, 'tool_id': 4},  # Mike bookmarks GitHub Copilot
        {'user_id': 2, 'tool_id': 1},  # Mike bookmarks ChatGPT
        {'user_id': 3, 'tool_id': 2},  # Alex bookmarks Midjourney
        {'user_id': 3, 'tool_id': 6},  # Alex bookmarks Perplexity AI
    ]
    
    for bookmark_data in tool_bookmarks_data:
        bookmark = ToolBookmark(**bookmark_data)
        db.session.add(bookmark)
    
    # Prompt bookmarks
    prompt_bookmarks_data = [
        {'user_id': 1, 'prompt_id': 1},  # Sarah bookmarks Marketing Email Template
        {'user_id': 2, 'prompt_id': 2},  # Mike bookmarks Code Review Assistant
        {'user_id': 3, 'prompt_id': 3},  # Alex bookmarks Fantasy Art Style
    ]
    
    for bookmark_data in prompt_bookmarks_data:
        bookmark = PromptBookmark(**bookmark_data)
        db.session.add(bookmark)
    
    # Followed categories
    followed_categories_data = [
        {'user_id': 1, 'category_id': 4},  # Sarah follows Marketing
        {'user_id': 1, 'category_id': 1},  # Sarah follows Writing
        {'user_id': 2, 'category_id': 3},  # Mike follows Coding
        {'user_id': 2, 'category_id': 6},  # Mike follows Productivity
        {'user_id': 3, 'category_id': 2},  # Alex follows Design
        {'user_id': 3, 'category_id': 5},  # Alex follows Research
    ]
    
    for follow_data in followed_categories_data:
        follow = FollowedCategory(**follow_data)
        db.session.add(follow)
    
    # Sample votes
    votes_data = [
        # Post votes
        {'user_id': 1, 'post_id': 1, 'vote_type': 'upvote'},
        {'user_id': 2, 'post_id': 1, 'vote_type': 'upvote'},
        {'user_id': 3, 'post_id': 1, 'vote_type': 'upvote'},
        {'user_id': 1, 'post_id': 2, 'vote_type': 'upvote'},
        {'user_id': 2, 'post_id': 2, 'vote_type': 'upvote'},
        {'user_id': 1, 'post_id': 3, 'vote_type': 'upvote'},
        
        # Prompt votes
        {'user_id': 2, 'prompt_id': 1, 'vote_type': 'upvote'},
        {'user_id': 3, 'prompt_id': 1, 'vote_type': 'upvote'},
        {'user_id': 1, 'prompt_id': 2, 'vote_type': 'upvote'},
        {'user_id': 3, 'prompt_id': 2, 'vote_type': 'upvote'},
        {'user_id': 1, 'prompt_id': 3, 'vote_type': 'upvote'},
        {'user_id': 2, 'prompt_id': 3, 'vote_type': 'upvote'},
    ]
    
    for vote_data in votes_data:
        if 'post_id' in vote_data:
            vote = PostVote(**vote_data)
        else:
            vote = PromptVote(**vote_data)
        db.session.add(vote)
    
    # Sample activities
    activities_data = [
        {'user_id': 1, 'activity_type': 'bookmark_tool', 'points_earned': 2, 'description': 'Bookmarked ChatGPT'},
        {'user_id': 1, 'activity_type': 'bookmark_tool', 'points_earned': 2, 'description': 'Bookmarked Copy.ai'},
        {'user_id': 1, 'activity_type': 'bookmark_prompt', 'points_earned': 2, 'description': 'Bookmarked Marketing Email Template'},
        {'user_id': 1, 'activity_type': 'follow_category', 'points_earned': 1, 'description': 'Started following Marketing'},
        {'user_id': 1, 'activity_type': 'vote_post', 'points_earned': 1, 'description': 'Voted on post: How I Use ChatGPT to 10x My Content Creation'},
        
        {'user_id': 2, 'activity_type': 'bookmark_tool', 'points_earned': 2, 'description': 'Bookmarked GitHub Copilot'},
        {'user_id': 2, 'activity_type': 'bookmark_tool', 'points_earned': 2, 'description': 'Bookmarked ChatGPT'},
        {'user_id': 2, 'activity_type': 'bookmark_prompt', 'points_earned': 2, 'description': 'Bookmarked Code Review Assistant'},
        {'user_id': 2, 'activity_type': 'follow_category', 'points_earned': 1, 'description': 'Started following Coding'},
        {'user_id': 2, 'activity_type': 'vote_post', 'points_earned': 1, 'description': 'Voted on post: How I Use ChatGPT to 10x My Content Creation'},
        
        {'user_id': 3, 'activity_type': 'bookmark_tool', 'points_earned': 2, 'description': 'Bookmarked Midjourney'},
        {'user_id': 3, 'activity_type': 'bookmark_tool', 'points_earned': 2, 'description': 'Bookmarked Perplexity AI'},
        {'user_id': 3, 'activity_type': 'bookmark_prompt', 'points_earned': 2, 'description': 'Bookmarked Fantasy Art Style'},
        {'user_id': 3, 'activity_type': 'follow_category', 'points_earned': 1, 'description': 'Started following Design'},
        {'user_id': 3, 'activity_type': 'vote_post', 'points_earned': 1, 'description': 'Voted on post: How I Use ChatGPT to 10x My Content Creation'},
    ]
    
    for activity_data in activities_data:
        activity = UserActivity(**activity_data)
        db.session.add(activity)
    
    # Sample notifications
    notifications_data = [
        {
            'user_id': 1,
            'notification_type': 'upvote',
            'title': 'Your post got an upvote',
            'message': '"How I Use ChatGPT to 10x My Content Creation" received an upvote from mike_chen',
            'read': False,
            'created_at': datetime.utcnow() - timedelta(hours=2)
        },
        {
            'user_id': 1,
            'notification_type': 'upvote',
            'title': 'Your post got an upvote',
            'message': '"How I Use ChatGPT to 10x My Content Creation" received an upvote from alex_rivera',
            'read': False,
            'created_at': datetime.utcnow() - timedelta(hours=4)
        },
        {
            'user_id': 2,
            'notification_type': 'upvote',
            'title': 'Your prompt got an upvote',
            'message': '"Code Review Assistant" received an upvote from sarah_johnson',
            'read': True,
            'created_at': datetime.utcnow() - timedelta(days=1)
        },
        {
            'user_id': 3,
            'notification_type': 'upvote',
            'title': 'Your prompt got an upvote',
            'message': '"Fantasy Art Style" received an upvote from sarah_johnson',
            'read': False,
            'created_at': datetime.utcnow() - timedelta(hours=6)
        },
    ]
    
    for notification_data in notifications_data:
        notification = UserNotification(**notification_data)
        db.session.add(notification)
    
    db.session.commit()
    print("Sample data created successfully!")
