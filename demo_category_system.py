#!/usr/bin/env python3
"""
Demonstration script for the new category system.
This script shows how tools can now belong to multiple categories
and how category names are merged for display.
"""

from flask import Flask
from models import db, Tool, ToolCategory

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'demo-secret-key'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ai_tools_hub.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app

def demonstrate_category_system():
    """Demonstrate the new category system"""
    print("=== AI Tools Hub - New Category System Demo ===\n")
    
    # Show current state
    print("1. Current tools and their categories:")
    print("-" * 50)
    
    tools = Tool.query.all()
    if not tools:
        print("No tools found in database. Please import some tools first.")
        return
    
    for tool in tools:
        categories = tool.get_all_categories()
        merged = tool.get_merged_category_string()
        print(f"Tool: {tool.name}")
        print(f"  Categories: {merged}")
        print(f"  Individual categories: {', '.join(categories)}")
        print()
    
    # Demonstrate adding a new category to an existing tool
    print("2. Demonstrating adding new categories to existing tools:")
    print("-" * 50)
    
    if tools:
        # Pick the first tool to demonstrate
        demo_tool = tools[0]
        print(f"Adding 'AI Tools' category to: {demo_tool.name}")
        
        # Check if category already exists
        if 'AI Tools' not in demo_tool.get_all_categories():
            demo_tool.add_category("AI Tools")
            db.session.commit()
            print(f"✓ Added 'AI Tools' category to {demo_tool.name}")
        else:
            print(f"✓ {demo_tool.name} already has 'AI Tools' category")
        
        # Show updated state
        updated_categories = demo_tool.get_all_categories()
        updated_merged = demo_tool.get_merged_category_string()
        print(f"Updated categories: {updated_merged}")
        print(f"Individual categories: {', '.join(updated_categories)}")
    
    # Show final state
    print("\n3. Final state after demonstration:")
    print("-" * 50)
    
    for tool in tools:
        categories = tool.get_all_categories()
        merged = tool.get_merged_category_string()
        print(f"Tool: {tool.name}")
        print(f"  Categories: {merged}")
        print(f"  Individual categories: {', '.join(categories)}")
        print()
    
    # Show database relationships
    print("4. Database relationships:")
    print("-" * 50)
    
    for tool in tools:
        category_rels = ToolCategory.query.filter_by(tool_id=tool.id).all()
        print(f"{tool.name}:")
        if category_rels:
            for rel in category_rels:
                print(f"  - {rel.category_name}")
        else:
            print(f"  - No category relationships (using main category: {tool.category})")
        print()

def show_category_statistics():
    """Show statistics about categories"""
    print("5. Category statistics:")
    print("-" * 50)
    
    # Count tools per category
    from sqlalchemy import func
    
    # Get category counts from ToolCategory table
    category_counts = db.session.query(
        ToolCategory.category_name,
        func.count(ToolCategory.tool_id).label('tool_count')
    ).group_by(ToolCategory.category_name).all()
    
    if category_counts:
        print("Tools per category:")
        for category_name, count in category_counts:
            print(f"  {category_name}: {count} tools")
    else:
        print("No category relationships found in ToolCategory table")
    
    # Show tools with multiple categories
    print("\nTools with multiple categories:")
    tools_with_multiple = []
    for tool in Tool.query.all():
        categories = tool.get_all_categories()
        if len(categories) > 1:
            tools_with_multiple.append((tool.name, categories))
    
    if tools_with_multiple:
        for tool_name, categories in tools_with_multiple:
            print(f"  {tool_name}: {', '.join(categories)}")
    else:
        print("  No tools with multiple categories found")

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
        demonstrate_category_system()
        show_category_statistics()
