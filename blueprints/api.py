"""
API Blueprint for AnySite Hub
=============================
REST API endpoints for tools, prompts, and community.
"""

import hashlib
import io
import mimetypes
import os
import re
import time
import urllib.request

from flask import Blueprint, jsonify, request, current_app, redirect, send_file, url_for
from datetime import datetime, timezone
from flask_login import login_required, current_user
from models import db, Tool, Prompt, Post, Category, User
from sqlalchemy import or_
from decorators import json_required, api_auth_required

api_bp = Blueprint('api', __name__, url_prefix='/api')


# =============================================================================
# Tools API
# =============================================================================

@api_bp.route('/tools', methods=['GET'])
def get_tools():
    """Get list of tools with filtering"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('limit', 20, type=int)
    category = request.args.get('category')
    search = request.args.get('search')
    
    query = Tool.query
    
    if category:
        query = query.filter(Tool.category.ilike(f'%{category}%'))
    
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            or_(
                Tool.name.ilike(search_term),
                Tool.description.ilike(search_term)
            )
        )
    
    pagination = query.order_by(Tool.rating.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'data': [{
            'id': tool.id,
            'name': tool.name,
            'description': tool.short_description,
            'category': tool.category,
            'pricing': tool.pricing,
            'rating': tool.rating,
            'logo': tool.logo,
            'website': tool.website
        } for tool in pagination.items],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    })


@api_bp.route('/tools/<int:tool_id>', methods=['GET'])
def get_tool(tool_id):
    """Get single tool by ID"""
    tool = db.session.get(Tool, tool_id)
    
    if not tool:
        return jsonify({'success': False, 'error': 'Tool not found'}), 404
    
    return jsonify({
        'success': True,
        'data': {
            'id': tool.id,
            'name': tool.name,
            'description': tool.description,
            'short_description': tool.short_description,
            'category': tool.category,
            'pricing': tool.pricing,
            'rating': tool.rating,
            'review_count': tool.review_count,
            'logo': tool.logo,
            'website': tool.website,
            'tags': tool.tags
        }
    })


# =============================================================================
# Search API
# =============================================================================

@api_bp.route('/search/suggestions', methods=['GET'])
def search_suggestions():
    """Get search suggestions for typeahead"""
    query = request.args.get('q', '')
    
    if not query or len(query) < 2:
        return jsonify({'suggestions': []})
    
    search_term = f'%{query}%'
    
    # Search tools
    tools = Tool.query.filter(
        or_(
            Tool.name.ilike(search_term),
            Tool.description.ilike(search_term)
        )
    ).limit(5).all()
    
    suggestions = [{
        'type': 'tool',
        'id': tool.id,
        'text': tool.name,
        'category': tool.category
    } for tool in tools]
    
    return jsonify({'suggestions': suggestions})


# =============================================================================
# Recommendations API
# =============================================================================

@api_bp.route('/recommendations', methods=['GET'])
@login_required
def get_recommendations():
    """Get personalized tool recommendations"""
    # Get user's bookmarked tools
    bookmarked_tool_ids = [b.tool_id for b in current_user.tool_bookmarks]
    
    if not bookmarked_tool_ids:
        # Return popular tools if no bookmarks
        tools = Tool.query.order_by(Tool.rating.desc(), Tool.review_count.desc()).limit(10).all()
    else:
        # Get tools in same categories as bookmarked
        bookmarked_tools = Tool.query.filter(Tool.id.in_(bookmarked_tool_ids)).all()
        categories = [t.category for t in bookmarked_tools]
        
        tools = Tool.query.filter(
            db.and_(
                Tool.id.notin_(bookmarked_tool_ids),
                or_(*[Tool.category.ilike(f'%{cat}%') for cat in categories])
            )
        ).order_by(Tool.rating.desc()).limit(10).all()
    
    return jsonify({
        'success': True,
        'data': [{
            'id': tool.id,
            'name': tool.name,
            'description': tool.short_description,
            'rating': tool.rating,
            'logo': tool.logo
        } for tool in tools]
    })


# =============================================================================
# Health Check API
# =============================================================================

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Liveness probe for the platform health check — values must be JSON-serialisable.

    Also reports which database backend is live: on a free instance the SQLite baked
    into the image is wiped on every deploy, so `persistent: false` means accounts and
    posts will not survive a restart. No host, user or credentials are exposed.
    """
    from flask import current_app

    backend = (current_app.config.get('SQLALCHEMY_DATABASE_URI') or '').split(':', 1)[0] or 'unknown'
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'database': backend,
        'persistent': backend.startswith('postgres'),
    })

# NOTE: /api/agent/chat lives in app.py (agent_chat). A duplicate route used to
# shadow it here and 500'd every call (imported call_n8n from the wrong module).


# =============================================================================
# Tool logos — one upstream fetch per domain, then served from our own origin
# =============================================================================
_LOGO_DOMAIN = re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$')
_LOGO_EXT = {
    'image/png': 'png', 'image/jpeg': 'jpg', 'image/gif': 'gif', 'image/webp': 'webp',
    'image/svg+xml': 'svg', 'image/x-icon': 'ico', 'image/vnd.microsoft.icon': 'ico',
}
_LOGO_SIZES = (16, 32, 64, 128)
_LOGO_MAX_BYTES = 200 * 1024
_LOGO_TTL = 30 * 24 * 3600      # a month; logos rarely change
_LOGO_MISS_TTL = 3600           # retry a dead upstream once an hour, not once a view


def _logo_dir() -> str:
    path = os.path.join(current_app.instance_path, 'logo_cache')
    os.makedirs(path, exist_ok=True)
    return path


def _logo_cached(base: str):
    """Return (path, mimetype) for a warm cache entry, else (None, None)."""
    for ext in set(_LOGO_EXT.values()):
        path = os.path.join(_logo_dir(), f'{base}.{ext}')
        if os.path.exists(path) and (time.time() - os.path.getmtime(path)) < _LOGO_TTL:
            return path, mimetypes.guess_type(path)[0] or 'image/png'
    return None, None


def _logo_fetch(domain: str, size: int):
    """Fetch one favicon upstream. Returns (bytes, mimetype) or (None, None)."""
    url = f'https://www.google.com/s2/favicons?sz={size}&domain={domain}'
    with urllib.request.urlopen(url, timeout=3) as resp:
        ctype = (resp.headers.get('Content-Type') or '').split(';')[0].strip().lower()
        data = resp.read(_LOGO_MAX_BYTES + 1)
    if len(data) > _LOGO_MAX_BYTES or ctype not in _LOGO_EXT:
        return None, None
    return data, ctype


@api_bp.route('/logo', methods=['GET'])
def tool_logo():
    """Serve a tool logo from this origin so visitors never call a third party.

    The first visitor for a domain triggers one upstream fetch; the image is written to
    instance/logo_cache and every later view is answered locally. A failed fetch falls
    back to a local placeholder rather than a second external service.
    """
    domain = (request.args.get('d') or '').strip().lower()[:253]
    size = request.args.get('s', 64, type=int)
    placeholder = url_for('static', filename='img/tool-placeholder.svg')

    if size not in _LOGO_SIZES or not _LOGO_DOMAIN.match(domain):
        return redirect(placeholder, code=302)

    base = hashlib.sha1(f'{domain}:{size}'.encode()).hexdigest()
    path, ctype = _logo_cached(base)
    if path:
        return send_file(path, mimetype=ctype, conditional=True, max_age=_LOGO_TTL)

    try:
        data, ctype = _logo_fetch(domain, size)
    except Exception:
        data = None

    if data is None:
        resp = redirect(placeholder, code=302)
        resp.headers['Cache-Control'] = f'public, max-age={_LOGO_MISS_TTL}'
        return resp

    try:
        with open(os.path.join(_logo_dir(), f'{base}.{_LOGO_EXT[ctype]}'), 'wb') as fh:
            fh.write(data)
    except OSError:
        pass  # read-only filesystem — still answer this request
    return send_file(io.BytesIO(data), mimetype=ctype, max_age=_LOGO_TTL)
