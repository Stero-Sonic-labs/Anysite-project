"""
Prompts Blueprint for AnySite Hub
=================================
Handles AI prompts library: listing, creating, voting, bookmarking.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, Prompt, PromptBookmark, PromptVote, User
from validators import validate_prompt_input
from decorators import email_verified_required

prompts_bp = Blueprint('prompts', __name__, url_prefix='/prompts')


@prompts_bp.route('/')
def index():
    """Prompts library home page"""
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    
    query = Prompt.query
    
    if category:
        query = query.filter(Prompt.category == category)
    
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            db.or_(
                Prompt.title.ilike(search_term),
                Prompt.content.ilike(search_term)
            )
        )
    
    pagination = query.order_by(Prompt.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('prompts.html',
                          prompts=pagination.items,
                          pagination=pagination,
                          current_category=category,
                          current_search=search)


@prompts_bp.route('/<int:prompt_id>')
def detail(prompt_id):
    """Individual prompt detail page"""
    prompt = db.session.get(Prompt, prompt_id)
    
    if not prompt:
        flash('Prompt not found.', 'error')
        return redirect(url_for('prompts.index'))
    
    return render_template('prompt_detail.html', prompt=prompt)


@prompts_bp.route('/upload', methods=['GET', 'POST'])
@login_required
@email_verified_required
def upload():
    """Upload a new prompt"""
    if request.method == 'POST':
        data = {
            'title': request.form.get('title'),
            'content': request.form.get('content'),
            'category': request.form.get('category'),
            'tool': request.form.get('tool'),
            'tool_website': request.form.get('tool_website')
        }
        
        result = validate_prompt_input(data)
        
        if not result.valid:
            return render_template('prompt_upload.html', errors=result.errors)
        
        prompt = Prompt(
            title=result.data['title'],
            content=result.data['content'],
            category=result.data['category'],
            tool=result.data.get('tool', ''),
            tool_website=result.data.get('tool_website', ''),
            author_id=current_user.id,
            tags=result.data.get('tags', [])
        )
        
        db.session.add(prompt)
        db.session.commit()
        
        # Award points
        from app import record_activity
        record_activity(current_user.id, 'upload_prompt', 15, 'Uploaded a prompt')
        
        flash('Prompt uploaded successfully!', 'success')
        return redirect(url_for('prompts.detail', prompt_id=prompt.id))
    
    return render_template('prompt_upload.html')


@prompts_bp.route('/<int:prompt_id>/bookmark', methods=['POST'])
@login_required
def bookmark(prompt_id):
    """Bookmark/unbookmark a prompt"""
    existing = PromptBookmark.query.filter_by(
        user_id=current_user.id,
        prompt_id=prompt_id
    ).first()
    
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'success': True, 'bookmarked': False})
    else:
        bookmark = PromptBookmark(user_id=current_user.id, prompt_id=prompt_id)
        db.session.add(bookmark)
        db.session.commit()
        return jsonify({'success': True, 'bookmarked': True})


@prompts_bp.route('/<int:prompt_id>/vote', methods=['POST'])
@login_required
def vote(prompt_id):
    """Vote on a prompt"""
    vote_type = request.form.get('type', 'upvote')
    
    existing = PromptVote.query.filter_by(
        user_id=current_user.id,
        prompt_id=prompt_id
    ).first()
    
    if existing:
        if existing.vote_type == vote_type:
            db.session.delete(existing)
        else:
            existing.vote_type = vote_type
    else:
        vote = PromptVote(user_id=current_user.id, prompt_id=prompt_id, vote_type=vote_type)
        db.session.add(vote)
    
    db.session.commit()
    
    # Recalculate votes
    upvotes = PromptVote.query.filter_by(prompt_id=prompt_id, vote_type='upvote').count()
    downvotes = PromptVote.query.filter_by(prompt_id=prompt_id, vote_type='downvote').count()
    
    prompt = db.session.get(Prompt, prompt_id)
    if prompt:
        prompt.upvotes = upvotes
        prompt.downvotes = downvotes
        db.session.commit()
    
    return jsonify({'success': True, 'upvotes': upvotes, 'downvotes': downvotes})
