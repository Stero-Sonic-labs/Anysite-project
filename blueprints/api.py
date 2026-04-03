"""
API Blueprint for AnySite Hub
=============================
REST API endpoints for tools, prompts, and community.
"""

from flask import Blueprint, jsonify, request, current_app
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
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': db.func.current_timestamp().label('timestamp').compile()
    })


# =============================================================================
# Agent Chat API (existing - keep for backward compatibility)
# =============================================================================

@api_bp.route('/agent/chat', methods=['POST'])
@json_required
def agent_chat():
    """AI agent chat endpoint (legacy - to be migrated)"""
    # This should be migrated from app.py
    from app import call_n8n, keyword_fallback, N8NUnavailableError
    
    data = request.get_json()
    message = data.get('message', '')
    session_id = data.get('session_id', 'anonymous')
    chat_history = data.get('chat_history', [])
    
    if not message:
        return jsonify({'success': False, 'error': 'Message is required'}), 400
    
    try:
        # Try n8n agent first
        result = call_n8n(message, session_id, chat_history)
        return jsonify({
            'success': True,
            'answer': result['answer'],
            'tool_cards': result['tool_cards'],
            'sources': result['sources']
        })
    
    except N8NUnavailableError:
        # Fallback to keyword search
        result = keyword_fallback(message)
        return jsonify({
            'success': True,
            'answer': result['answer'],
            'tool_cards': result['tool_cards'],
            'sources': result['sources'],
            'fallback': True
        })
    
    except Exception as e:
        current_app.logger.error(f"Agent chat error: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to process request'
        }), 500
