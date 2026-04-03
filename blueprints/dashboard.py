"""
Dashboard Blueprint for AnySite Hub
===================================
Handles user dashboard: profile, saved items, activities, notifications.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, User, ToolBookmark, PromptBookmark, UserActivity, UserNotification, FollowedCategory
from sqlalchemy import desc

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/')
@login_required
def index():
    """User dashboard home"""
    # Get user's saved items
    saved_tools = [b.tool for b in current_user.tool_bookmarks[:12]]
    saved_prompts = [b.prompt for b in current_user.prompt_bookmarks[:12]]
    
    # Get recent activities
    recent_activities = UserActivity.query.filter_by(user_id=current_user.id)\
        .order_by(desc(UserActivity.created_at)).limit(10).all()
    
    # Get followed categories
    followed_cats = [fc.category for fc in current_user.followed_categories]
    
    # Get unread notifications
    unread_notifications = UserNotification.query.filter_by(
        user_id=current_user.id,
        read=False
    ).order_by(desc(UserNotification.created_at)).limit(5).all()
    
    return render_template('dashboard.html',
                          active_tab='overview',
                          saved_tools=saved_tools,
                          saved_prompts=saved_prompts,
                          recent_activities=recent_activities,
                          followed_categories=followed_cats,
                          unread_notifications=unread_notifications)


@dashboard_bp.route('/saved-tools')
@login_required
def saved_tools():
    """User's saved/bookmarked tools"""
    page = request.args.get('page', 1, type=int)
    
    query = ToolBookmark.query.filter_by(user_id=current_user.id)
    pagination = query.order_by(desc(ToolBookmark.created_at)).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('dashboard_saved.html',
                          active_tab='saved_tools',
                          bookmarks=pagination.items,
                          pagination=pagination)


@dashboard_bp.route('/saved-prompts')
@login_required
def saved_prompts():
    """User's saved/bookmarked prompts"""
    page = request.args.get('page', 1, type=int)
    
    query = PromptBookmark.query.filter_by(user_id=current_user.id)
    pagination = query.order_by(desc(PromptBookmark.created_at)).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('dashboard_saved.html',
                          active_tab='saved_prompts',
                          bookmarks=pagination.items,
                          pagination=pagination)


@dashboard_bp.route('/activities')
@login_required
def activities():
    """User's activity history"""
    page = request.args.get('page', 1, type=int)
    
    pagination = UserActivity.query.filter_by(user_id=current_user.id)\
        .order_by(desc(UserActivity.created_at))\
        .paginate(page=page, per_page=30, error_out=False)
    
    return render_template('dashboard_activities.html',
                          active_tab='activities',
                          activities=pagination.items,
                          pagination=pagination)


@dashboard_bp.route('/notifications')
@login_required
def notifications():
    """User's notifications"""
    # Mark all as read when viewing
    UserNotification.query.filter_by(
        user_id=current_user.id,
        read=False
    ).update({'read': True})
    db.session.commit()
    
    page = request.args.get('page', 1, type=int)
    
    pagination = UserNotification.query.filter_by(user_id=current_user.id)\
        .order_by(desc(UserNotification.created_at))\
        .paginate(page=page, per_page=30, error_out=False)
    
    return render_template('dashboard_notifications.html',
                          active_tab='notifications',
                          notifications=pagination.items,
                          pagination=pagination)


@dashboard_bp.route('/follow-category/<int:category_id>', methods=['POST'])
@login_required
def follow_category(category_id):
    """Follow/unfollow a category"""
    existing = FollowedCategory.query.filter_by(
        user_id=current_user.id,
        category_id=category_id
    ).first()
    
    if existing:
        db.session.delete(existing)
        flash('Category unfollowed.', 'info')
    else:
        follow = FollowedCategory(user_id=current_user.id, category_id=category_id)
        db.session.add(follow)
        flash('Category followed!', 'success')
    
    db.session.commit()
    
    next_page = request.args.get('next')
    return redirect(next_page or url_for('dashboard.index'))


@dashboard_bp.route('/profile')
@login_required
def profile():
    """User profile page"""
    return render_template('dashboard_profile.html',
                          active_tab='profile',
                          user=current_user)
