"""
Community Blueprint for AnySite Hub
===================================
Handles community features: posts, comments, discussions, voting.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, Post, PostVote, PostComment, CommentLike, User
from decorators import email_verified_required

community_bp = Blueprint('community', __name__, url_prefix='/community')


@community_bp.route('/')
def index():
    """Community home page with posts and discussions"""
    page = request.args.get('page', 1, type=int)
    post_type = request.args.get('type', 'all')  # all, post, question, discussion
    
    query = Post.query
    
    if post_type and post_type != 'all':
        query = query.filter(Post.type == post_type)
    
    pagination = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('community.html',
                          posts=pagination.items,
                          pagination=pagination,
                          current_type=post_type)


@community_bp.route('/create', methods=['GET', 'POST'])
@login_required
@email_verified_required
def create_post():
    """Create a new community post"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        post_type = request.form.get('type', 'post')
        
        if not title or len(title) < 5:
            return render_template('community_create.html',
                                 error='Title must be at least 5 characters')
        
        if not content or len(content) < 10:
            return render_template('community_create.html',
                                 error='Content must be at least 10 characters')
        
        post = Post(
            title=title,
            content=content,
            author_id=current_user.id,
            type=post_type
        )
        
        db.session.add(post)
        db.session.commit()
        
        # Award points
        from app import record_activity
        record_activity(current_user.id, 'create_post', 10, 'Created a community post')
        
        flash('Post created successfully!', 'success')
        return redirect(url_for('community.detail', post_id=post.id))
    
    return render_template('community_create.html')


@community_bp.route('/<int:post_id>')
def detail(post_id):
    """Individual post detail page"""
    post = db.session.get(Post, post_id)
    
    if not post:
        flash('Post not found.', 'error')
        return redirect(url_for('community.index'))
    
    # Get comments
    comments = PostComment.query.filter_by(post_id=post_id, parent_comment_id=None)\
        .order_by(PostComment.created_at.asc()).all()
    
    return render_template('post_detail.html', post=post, comments=comments)


@community_bp.route('/<int:post_id>/comment', methods=['POST'])
@login_required
@email_verified_required
def add_comment(post_id):
    """Add a comment to a post"""
    post = db.session.get(Post, post_id)
    if not post:
        return jsonify({'success': False, 'error': 'Post not found'}), 404
    
    content = request.form.get('content', '').strip()
    if not content:
        return jsonify({'success': False, 'error': 'Comment cannot be empty'}), 400
    
    parent_id = request.form.get('parent_id', type=int)
    
    comment = PostComment(
        post_id=post_id,
        user_id=current_user.id,
        content=content,
        parent_comment_id=parent_id
    )
    
    db.session.add(comment)
    db.session.commit()
    
    # Update comment count
    post.comments = PostComment.query.filter_by(post_id=post_id).count()
    db.session.commit()
    
    # Award points
    from app import record_activity
    record_activity(current_user.id, 'comment', 3, 'Added a comment')
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True, 'comment_id': comment.id})
    
    flash('Comment added!', 'success')
    return redirect(url_for('community.detail', post_id=post_id, _anchor=f'comment-{comment.id}'))


@community_bp.route('/<int:post_id>/vote', methods=['POST'])
@login_required
def vote(post_id):
    """Vote on a post"""
    post = db.session.get(Post, post_id)
    if not post:
        return jsonify({'success': False, 'error': 'Post not found'}), 404
    
    vote_type = request.form.get('type', 'upvote')
    
    existing = PostVote.query.filter_by(
        user_id=current_user.id,
        post_id=post_id
    ).first()
    
    if existing:
        if existing.vote_type == vote_type:
            db.session.delete(existing)
        else:
            existing.vote_type = vote_type
    else:
        vote = PostVote(user_id=current_user.id, post_id=post_id, vote_type=vote_type)
        db.session.add(vote)
    
    db.session.commit()
    
    # Recalculate votes
    upvotes = PostVote.query.filter_by(post_id=post_id, vote_type='upvote').count()
    downvotes = PostVote.query.filter_by(post_id=post_id, vote_type='downvote').count()
    
    post.upvotes = upvotes
    post.downvotes = downvotes
    db.session.commit()
    
    return jsonify({'success': True, 'upvotes': upvotes, 'downvotes': downvotes})


@community_bp.route('/comment/<int:comment_id>/like', methods=['POST'])
@login_required
def like_comment(comment_id):
    """Like/unlike a comment"""
    existing = CommentLike.query.filter_by(
        user_id=current_user.id,
        comment_id=comment_id
    ).first()
    
    comment = db.session.get(PostComment, comment_id)
    if not comment:
        return jsonify({'success': False, 'error': 'Comment not found'}), 404
    
    if existing:
        db.session.delete(existing)
        comment.likes -= 1
    else:
        like = CommentLike(user_id=current_user.id, comment_id=comment_id)
        db.session.add(like)
        comment.likes += 1
    
    db.session.commit()
    return jsonify({'success': True, 'likes': comment.likes})
