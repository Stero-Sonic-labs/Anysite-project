"""
Tools Blueprint for AnySite Hub
===============================
Handles AI tools directory: listing, searching, categories, reviews, bookmarks.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_, and_
from models import db, Tool, ToolCategory, ToolBookmark, ToolVote, ToolReview, Category, User
from validators import validate_tool_input, ValidationResult
from decorators import admin_required, email_verified_required
from datetime import datetime

tools_bp = Blueprint('tools', __name__, url_prefix='/tools')


@tools_bp.route('/')
def index():
    """Tools directory home page with filtering and sorting"""
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    category = request.args.get('category', '')
    pricing = request.args.get('pricing', '')
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'rating')  # rating, newest, popular
    
    # Build query
    query = Tool.query
    
    # Filter by category
    if category:
        query = query.filter(
            or_(
                Tool.category.ilike(f'%{category}%'),
                ToolCategory.category_name == category
            )
        )
    
    # Filter by pricing
    if pricing:
        query = query.filter(Tool.pricing == pricing)
    
    # Search
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            or_(
                Tool.name.ilike(search_term),
                Tool.description.ilike(search_term),
                Tool.short_description.ilike(search_term)
            )
        )
    
    # Sorting
    if sort == 'newest':
        query = query.order_by(Tool.id.desc())
    elif sort == 'popular':
        query = query.order_by(Tool.review_count.desc(), Tool.rating.desc())
    else:  # rating (default)
        query = query.order_by(Tool.rating.desc(), Tool.review_count.desc())
    
    # Paginate
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    tools = pagination.items
    
    # Get all categories for filter dropdown
    all_categories = db.session.query(ToolCategory.category_name).distinct().all()
    category_list = [cat[0] for cat in all_categories]
    
    # Add hardcoded categories
    hardcoded_cats = ['Chatbots', 'Writing', 'Image Generation', 'Video', 'Audio', 
                      'Coding', 'Productivity', 'Design', 'Search']
    for cat in hardcoded_cats:
        if cat not in category_list:
            category_list.append(cat)
    
    return render_template('categories.html',
                          tools=tools,
                          pagination=pagination,
                          categories=category_list,
                          current_category=category,
                          current_pricing=pricing,
                          current_search=search,
                          current_sort=sort)


@tools_bp.route('/<int:tool_id>')
def detail(tool_id):
    """Individual tool detail page"""
    tool = db.session.get(Tool, tool_id)
    
    if not tool:
        flash('Tool not found.', 'error')
        return redirect(url_for('tools.index'))
    
    # Get reviews
    reviews = ToolReview.query.filter_by(tool_id=tool_id)\
        .order_by(ToolReview.created_at.desc())\
        .limit(10).all()
    
    # Get similar tools (same category)
    similar_tools = Tool.query.filter(
        and_(
            Tool.id != tool_id,
            or_(
                Tool.category.ilike(f'%{tool.category}%'),
                ToolCategory.category_name.in_(
                    db.session.query(ToolCategory.category_name)
                    .filter_by(tool_id=tool_id)
                )
            )
        )
    ).limit(6).all()
    
    # Check if user bookmarked
    user_bookmarked = False
    user_review = None
    if current_user.is_authenticated:
        user_bookmarked = ToolBookmark.query.filter_by(
            user_id=current_user.id,
            tool_id=tool_id
        ).first() is not None
        
        user_review = ToolReview.query.filter_by(
            user_id=current_user.id,
            tool_id=tool_id
        ).first()
    
    return render_template('tool_detail.html',
                          tool=tool,
                          reviews=reviews,
                          similar_tools=similar_tools,
                          user_bookmarked=user_bookmarked,
                          user_review=user_review)


@tools_bp.route('/<int:tool_id>/bookmark', methods=['POST'])
@login_required
@email_verified_required
def bookmark(tool_id):
    """Bookmark/unbookmark a tool"""
    tool = db.session.get(Tool, tool_id)
    if not tool:
        return jsonify({'success': False, 'error': 'Tool not found'}), 404
    
    # Check if already bookmarked
    existing = ToolBookmark.query.filter_by(
        user_id=current_user.id,
        tool_id=tool_id
    ).first()
    
    if existing:
        # Remove bookmark
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'success': True, 'bookmarked': False})
    else:
        # Add bookmark
        bookmark = ToolBookmark(
            user_id=current_user.id,
            tool_id=tool_id
        )
        db.session.add(bookmark)
        db.session.commit()
        
        # Award points
        from app import record_activity
        record_activity(current_user.id, 'bookmark_tool', 5, 'Bookmarked a tool')
        
        return jsonify({'success': True, 'bookmarked': True})


@tools_bp.route('/<int:tool_id>/review', methods=['POST'])
@login_required
@email_verified_required
def add_review(tool_id):
    """Add or update a review for a tool"""
    tool = db.session.get(Tool, tool_id)
    if not tool:
        return jsonify({'success': False, 'error': 'Tool not found'}), 404
    
    rating = request.form.get('rating', type=int)
    content = request.form.get('content', '').strip()
    
    if not rating or rating < 1 or rating > 5:
        flash('Rating must be between 1 and 5 stars.', 'error')
        return redirect(url_for('tools.detail', tool_id=tool_id))
    
    # Check for existing review
    existing = ToolReview.query.filter_by(
        user_id=current_user.id,
        tool_id=tool_id
    ).first()
    
    if existing:
        # Update existing review
        existing.rating = rating
        existing.content = content
        existing.updated_at = datetime.utcnow()
    else:
        # Create new review
        review = ToolReview(
            user_id=current_user.id,
            tool_id=tool_id,
            rating=rating,
            content=content
        )
        db.session.add(review)
        
        # Award points
        from app import record_activity
        record_activity(current_user.id, 'review_tool', 10, 'Reviewed a tool')
    
    # Recalculate tool rating
    reviews = ToolReview.query.filter_by(tool_id=tool_id).all()
    avg_rating = sum(r.rating for r in reviews) / len(reviews) if reviews else 0
    
    tool.rating = round(avg_rating, 2)
    tool.review_count = len(reviews)
    
    db.session.commit()
    
    flash('Review submitted successfully!', 'success')
    return redirect(url_for('tools.detail', tool_id=tool_id))


@tools_bp.route('/<int:tool_id>/vote', methods=['POST'])
@login_required
@email_verified_required
def vote(tool_id):
    """Vote on a tool (upvote/downvote)"""
    tool = db.session.get(Tool, tool_id)
    if not tool:
        return jsonify({'success': False, 'error': 'Tool not found'}), 404
    
    vote_type = request.form.get('type', 'upvote')
    if vote_type not in ['upvote', 'downvote']:
        return jsonify({'success': False, 'error': 'Invalid vote type'}), 400
    
    # Check for existing vote
    existing = ToolVote.query.filter_by(
        user_id=current_user.id,
        tool_id=tool_id
    ).first()
    
    if existing:
        if existing.vote_type == vote_type:
            # Remove vote (toggle off)
            db.session.delete(existing)
            db.session.commit()
            return jsonify({'success': True, 'voted': False, 'vote_type': None})
        else:
            # Change vote
            existing.vote_type = vote_type
    else:
        # New vote
        vote = ToolVote(
            user_id=current_user.id,
            tool_id=tool_id,
            vote_type=vote_type
        )
        db.session.add(vote)
        
        # Award points for upvote
        if vote_type == 'upvote':
            from app import record_activity
            record_activity(current_user.id, 'vote_tool', 2, 'Upvoted a tool')
    
    db.session.commit()
    
    # Recalculate rating
    upvotes = ToolVote.query.filter_by(tool_id=tool_id, vote_type='upvote').count()
    downvotes = ToolVote.query.filter_by(tool_id=tool_id, vote_type='downvote').count()
    
    return jsonify({
        'success': True,
        'voted': True,
        'vote_type': vote_type,
        'upvotes': upvotes,
        'downvotes': downvotes
    })
