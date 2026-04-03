"""
Decorators for AnySite Hub
==========================
Reusable decorators for authentication, authorization, and rate limiting.
"""

from functools import wraps
from flask import flash, redirect, url_for, abort, request
from flask_login import current_user


def admin_required(f):
    """
    Decorator to require admin role for a route.
    
    Usage:
        @app.route('/admin/panel')
        @admin_required
        def admin_panel():
            return render_template('admin.html')
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login', next=request.url))
        
        # Check if user has admin role (adjust based on your user model)
        if not getattr(current_user, 'is_admin', False):
            abort(403)  # Forbidden
        
        return f(*args, **kwargs)
    return decorated_function


def email_verified_required(f):
    """
    Decorator to require verified email for a route.
    
    Usage:
        @app.route('/prompts/upload')
        @email_verified_required
        def upload_prompt():
            return render_template('upload.html')
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login', next=request.url))
        
        if not getattr(current_user, 'email_verified', False):
            flash('Please verify your email before performing this action.', 'warning')
            return redirect(url_for('auth.verify_email_required'))
        
        return f(*args, **kwargs)
    return decorated_function


def contributor_required(f):
    """
    Decorator to require minimum user level for contribution routes.
    
    Usage:
        @app.route('/tools/submit')
        @contributor_required
        def submit_tool():
            return render_template('submit.html')
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login', next=request.url))
        
        # Require at least level 2 to contribute
        if getattr(current_user, 'level', 1) < 2:
            flash('You need to reach level 2 to contribute content.', 'warning')
            return redirect(url_for('dashboard.index'))
        
        return f(*args, **kwargs)
    return decorated_function


def json_required(f):
    """
    Decorator to require JSON content-type for API routes.
    
    Usage:
        @app.route('/api/tools', methods=['POST'])
        @json_required
        def create_tool():
            data = request.get_json()
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            from flask import jsonify
            return jsonify({
                'success': False,
                'error': 'Content-Type must be application/json'
            }), 400
        
        return f(*args, **kwargs)
    return decorated_function


def api_auth_required(f):
    """
    Decorator to require API authentication (for future API token support).
    
    Usage:
        @app.route('/api/admin/tools', methods=['POST'])
        @api_auth_required
        def api_create_tool():
            pass
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # For now, just require regular authentication
        # In future, check for API token in Authorization header
        if not current_user.is_authenticated:
            from flask import jsonify
            return jsonify({
                'success': False,
                'error': 'Authentication required'
            }), 401
        
        return f(*args, **kwargs)
    return decorated_function
