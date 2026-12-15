"""
Admin Blueprint for AnySite Hub
===============================
Admin panel for tool management, user moderation, and site settings.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify
from flask_login import login_required, current_user
from models import db, Tool, ToolCategory, Category, User, Prompt, Post
from validators import validate_tool_input
from decorators import admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/')
@login_required
@admin_required
def index():
    """Admin dashboard"""
    # Get stats
    tool_count = Tool.query.count()
    user_count = User.query.count()
    prompt_count = db.session.query(db.func.count(Prompt.id)).scalar() if 'Prompt' in globals() else 0
    post_count = db.session.query(db.func.count(Post.id)).scalar() if 'Post' in globals() else 0
    
    return render_template('admin_dashboard.html',
                          tool_count=tool_count,
                          user_count=user_count,
                          prompt_count=prompt_count,
                          post_count=post_count)


@admin_bp.route('/add-tool', methods=['GET', 'POST'])
@login_required
@admin_required
def add_tool():
    """Add a new tool (admin only)"""
    if request.method == 'POST':
        data = {
            'name': request.form.get('name'),
            'website': request.form.get('website'),
            'short_description': request.form.get('short_description'),
            'description': request.form.get('description'),
            'category': request.form.get('category'),
            'pricing': request.form.get('pricing'),
            'logo': request.form.get('logo', '🔧'),
            'tags': request.form.get('tags', '')
        }
        
        result = validate_tool_input(data)
        
        if not result.valid:
            # Get categories for form
            categories = Category.query.all()
            return render_template('admin_add_tool.html',
                                 errors=result.errors,
                                 categories=categories)
        
        # Create tool
        tool = Tool(
            name=result.data['name'],
            short_description=result.data['short_description'],
            description=result.data['description'],
            category=result.data['category'],
            pricing=result.data['pricing'],
            website=result.data['website'],
            logo=result.data['logo'],
            tags=str(result.data.get('tags', []))
        )
        
        db.session.add(tool)
        db.session.commit()
        
        # Add categories if multiple
        if ' & ' in result.data['category']:
            cats = [c.strip() for c in result.data['category'].split(' & ')]
            for cat_name in cats:
                tool_cat = ToolCategory(tool_id=tool.id, category_name=cat_name)
                db.session.add(tool_cat)
        
        db.session.commit()
        
        flash(f'Tool "{tool.name}" added successfully!', 'success')
        return redirect(url_for('tools.detail', tool_id=tool.id))
    
    # GET request - show form
    categories = Category.query.all()
    return render_template('admin_add_tool.html', categories=categories)


@admin_bp.route('/tools/<int:tool_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_tool(tool_id):
    """Edit existing tool (admin only)"""
    tool = db.session.get(Tool, tool_id)
    
    if not tool:
        flash('Tool not found.', 'error')
        return redirect(url_for('admin.index'))
    
    if request.method == 'POST':
        data = {
            'name': request.form.get('name'),
            'website': request.form.get('website'),
            'short_description': request.form.get('short_description'),
            'description': request.form.get('description'),
            'category': request.form.get('category'),
            'pricing': request.form.get('pricing'),
            'logo': request.form.get('logo', tool.logo),
            'tags': request.form.get('tags', '')
        }
        
        result = validate_tool_input(data)
        
        if not result.valid:
            return render_template('admin_edit_tool.html',
                                 tool=tool,
                                 errors=result.errors)
        
        # Update tool
        tool.name = result.data['name']
        tool.short_description = result.data['short_description']
        tool.description = result.data['description']
        tool.category = result.data['category']
        tool.pricing = result.data['pricing']
        tool.website = result.data['website']
        tool.logo = result.data['logo']
        tool.tags = str(result.data.get('tags', []))
        
        db.session.commit()
        
        flash(f'Tool "{tool.name}" updated successfully!', 'success')
        return redirect(url_for('tools.detail', tool_id=tool.id))
    
    return render_template('admin_edit_tool.html', tool=tool)


@admin_bp.route('/tools/<int:tool_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_tool(tool_id):
    """Delete tool (admin only)"""
    tool = db.session.get(Tool, tool_id)
    
    if not tool:
        return jsonify({'success': False, 'error': 'Tool not found'}), 404
    
    tool_name = tool.name
    db.session.delete(tool)
    db.session.commit()
    
    flash(f'Tool "{tool_name}" deleted successfully!', 'success')
    return redirect(url_for('tools.index'))


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """User management (admin only)"""
    page = request.args.get('page', 1, type=int)
    
    pagination = User.query.order_by(User.joined_at.desc()).paginate(
        page=page, per_page=30, error_out=False
    )
    
    return render_template('admin_users.html',
                          users=pagination.items,
                          pagination=pagination)


@admin_bp.route('/users/<int:user_id>/toggle-admin', methods=['POST'])
@login_required
@admin_required
def toggle_admin(user_id):
    """Toggle admin role for user"""
    user = db.session.get(User, user_id)
    
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404

    if user.id == current_user.id:
        flash('You cannot remove your own admin rights.', 'warning')
        return redirect(url_for('admin.users'))

    user.is_admin = not user.is_admin
    db.session.commit()
    flash(f'{user.username} is {"now an admin" if user.is_admin else "no longer an admin"}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/categories')
@login_required
@admin_required
def categories():
    """Category management"""
    categories = Category.query.all()
    return render_template('admin_categories.html', categories=categories)
