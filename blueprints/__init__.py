"""
AnySite Hub - Blueprints Package
=================================
Modular blueprint structure for better code organization and maintainability.
"""

from flask import Blueprint, render_template

# Initialize blueprint registry
blueprints = {}


def register_blueprints(app):
    """Register all blueprints with the Flask app"""
    from .auth import auth_bp
    from .tools import tools_bp
    from .prompts import prompts_bp
    from .community import community_bp
    from .api import api_bp
    from .dashboard import dashboard_bp
    from .admin import admin_bp
    
    # Register each blueprint
    app.register_blueprint(auth_bp)
    app.register_blueprint(tools_bp)
    app.register_blueprint(prompts_bp)
    app.register_blueprint(community_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    
    # Store references for testing
    blueprints.update({
        'auth': auth_bp,
        'tools': tools_bp,
        'prompts': prompts_bp,
        'community': community_bp,
        'api': api_bp,
        'dashboard': dashboard_bp,
        'admin': admin_bp
    })
