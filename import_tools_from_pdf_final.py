#!/usr/bin/env python3
"""
Final optimized script to import tools from PDF with better parsing logic.
This version filters out document titles and handles duplicates better.
"""

import re
import json
import sys
import os
from typing import List, Dict, Optional
import pdfplumber
from flask import Flask

from models import db, Tool, ToolCategory


def create_app() -> Flask:
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ai_tools_hub.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app


def migrate_existing_tools():
    """Migrate existing tools to use the new category system"""
    print("Migrating existing tools to new category system...")
    
    # Get all existing tools
    existing_tools = Tool.query.all()
    migrated_count = 0
    
    for tool in existing_tools:
        if tool.category:
            # Check if category relationship already exists
            existing_rel = ToolCategory.query.filter_by(
                tool_id=tool.id,
                category_name=tool.category
            ).first()
            
            if not existing_rel:
                # Create new category relationship
                category_rel = ToolCategory(
                    tool_id=tool.id,
                    category_name=tool.category
                )
                db.session.add(category_rel)
                migrated_count += 1
    
    if migrated_count > 0:
        db.session.commit()
        print(f"Migrated {migrated_count} existing tools to new category system")
    else:
        print("No migration needed - all tools already have category relationships")


def show_tools_categories():
    """Display all tools and their categories for debugging"""
    print("\nCurrent tools and their categories:")
    print("-" * 50)
    
    tools = Tool.query.all()
    for tool in tools:
        categories = tool.get_all_categories()
        merged = tool.get_merged_category_string()
        print(f"Tool: {tool.name}")
        print(f"  Main category field: {tool.category}")
        print(f"  All categories: {', '.join(categories)}")
        print(f"  Merged display: {merged}")
        print()


def normalize_bullets(text: str) -> str:
    return text.replace('\u2022', '•').replace('•', '•')


def extract_text_from_pdf(pdf_path: str) -> str:
    with pdfplumber.open(pdf_path) as pdf:
        pages_text: List[str] = []
        for page in pdf.pages:
            page_text = page.extract_text() or ''
            pages_text.append(page_text)
    return "\n".join(pages_text)


# More flexible regex patterns to catch different section formats
SECTION_HEADER_PATTERNS = [
    re.compile(r"^\s*\d+\)\s*(.+?)\s*$"),  # "1) Tool Name"
    re.compile(r"^\s*\d+\.\s*(.+?)\s*$"),  # "1. Tool Name"
    re.compile(r"^\s*\d+\s+(.+?)\s*$"),    # "1 Tool Name"
]


def is_document_title(text: str) -> bool:
    """Check if the text is likely a document title rather than a tool name"""
    title_indicators = [
        'ai image generation tools',
        'ai tools',
        'tools',
        'image generation',
        'generation tools'
    ]
    text_lower = text.lower()
    return any(indicator in text_lower for indicator in title_indicators)


def split_sections(raw_text: str) -> List[str]:
    """Improved section splitting that tries multiple patterns"""
    lines = [line.rstrip() for line in raw_text.splitlines()]
    sections: List[List[str]] = []
    current: List[str] = []
    
    for line in lines:
        # Check if this line matches any of our section header patterns
        is_header = any(pattern.match(line) for pattern in SECTION_HEADER_PATTERNS)
        
        if is_header and current:
            # Start a new section
            sections.append(current)
            current = []
        
        current.append(line)
    
    # Add the last section
    if current:
        sections.append(current)
    
    # Filter out sections that don't have a proper header
    valid_sections = []
    for section in sections:
        if section and any(pattern.match(section[0]) for pattern in SECTION_HEADER_PATTERNS):
            valid_sections.append("\n".join(section))
    
    return valid_sections


def parse_section(section_text: str) -> Optional[Dict]:
    lines = [l.strip() for l in section_text.splitlines() if l.strip()]
    if not lines:
        return None

    # Try to find the title using multiple patterns
    name = None
    for pattern in SECTION_HEADER_PATTERNS:
        m = pattern.match(lines[0])
        if m:
            name = m.group(1).strip()
            break
    
    if not name:
        return None
    
    # Skip document titles
    if is_document_title(name):
        return None

    data: Dict[str, object] = {
        'name': name,
        'short_description': '',
        'description': '',
        'category': '',  # Will be set from filename in import_pdf function
        'features': [],
        'pricing': 'Freemium',
        'website': '',
        'tags': [],
    }

    # Default logo for image generation tools
    data['logo'] = '🎨'

    # Walk the lines and capture blocks
    block = None
    features: List[str] = []
    for line in lines[1:]:
        low = line.lower()
        if low.startswith('• best for:'):
            data['short_description'] = line.split(':', 1)[1].strip()
            continue
        # Remove category extraction from PDF content - category will come from filename
        if low.startswith('• unique features:'):
            block = 'features'
            continue
        if low.startswith('• api availability:'):
            block = None
            continue
        if low.startswith('• plans:'):
            block = 'plans'
            continue
        if low.startswith('• link'):
            # capture URL after colon if present
            part = line.split(':', 1)
            if len(part) > 1:
                data['website'] = part[1].strip()
            continue

        # Sub-bullets inside features/plans begin with a bullet
        if block == 'features' and (line.startswith('•') or line.startswith('-')):
            item = line.lstrip('•-').strip()
            if item:
                features.append(item)
            continue

        # If line seems like a plain URL
        if re.match(r"https?://\S+", line):
            data['website'] = line.strip()

    if features:
        data['features'] = features

    # Build a richer description from short_description + features
    description_parts: List[str] = []
    if data['short_description']:
        description_parts.append(data['short_description'])
    if features:
        description_parts.append('Key features: ' + ', '.join(features))
    data['description'] = ' '.join(description_parts) or data['short_description'] or data['name']

    # Basic tags from category and keywords
    tags: List[str] = []
    if data['category']:
        tags.append(data['category'])
    for kw in ['AI', 'Image', 'Generator', 'Design', 'Art', 'Editing', 'Photo', 'OpenAI', 'Adobe']:
        if kw.lower() in section_text.lower():
            tags.append(kw)
    data['tags'] = sorted(set(tags))

    # Pricing heuristic from the Plans/Category text
    text_lower = section_text.lower()
    if 'free plan' in text_lower and 'paid' in text_lower:
        data['pricing'] = 'Freemium'
    elif 'free plan' in text_lower or 'included' in text_lower:
        data['pricing'] = 'Free'
    elif 'paid' in text_lower or 'subscription' in text_lower or 'premium' in text_lower:
        data['pricing'] = 'Paid'

    # Defaults for rating/reviews
    data['rating'] = 4.6
    data['review_count'] = 100

    # Ensure required fields have fallbacks
    if not data['website']:
        data['website'] = 'https://example.com'

    return data


def upsert_tool(tool_data: Dict) -> Tool:
    # Serialize JSON columns
    features_json = json.dumps(tool_data.get('features', []))
    tags_json = json.dumps(tool_data.get('tags', []))
    integrations_json = json.dumps([])

    def merge_category_label(cat1: str, cat2: str) -> str:
        parts = sorted([cat1.strip(), cat2.strip()])
        return f"{parts[0]} & {parts[1]}"

    name = tool_data['name']
    new_category = tool_data['category']

    # First, see if an entry with the same name AND category already exists
    existing_same = Tool.query.filter_by(name=name, category=new_category).first()
    if existing_same:
        # Update that specific entry only (do not touch other categories)
        existing_same.description = tool_data['description']
        existing_same.short_description = tool_data['short_description'] or existing_same.short_description
        existing_same.logo = tool_data.get('logo', existing_same.logo)
        existing_same.rating = tool_data.get('rating', existing_same.rating)
        existing_same.review_count = tool_data.get('review_count', existing_same.review_count)
        existing_same.pricing = tool_data['pricing']
        existing_same.website = tool_data['website']
        existing_same.features = features_json
        existing_same.integrations = integrations_json
        existing_same.tags = tags_json
        
        # Ensure ToolCategory relationship exists
        if new_category:
            existing_rel = ToolCategory.query.filter_by(tool_id=existing_same.id, category_name=new_category).first()
            if not existing_rel:
                db.session.add(ToolCategory(tool_id=existing_same.id, category_name=new_category))
        return existing_same

    # Otherwise, create a new entry for this name+category
    new_tool = Tool(
        name=name,
        description=tool_data['description'],
        short_description=tool_data['short_description'] or tool_data['description'][:200],
        logo=tool_data.get('logo', '🌇'),
        category=new_category,
        rating=tool_data.get('rating', 4.6),
        review_count=tool_data.get('review_count', 100),
        pricing=tool_data['pricing'],
        website=tool_data['website'],
        features=features_json,
        integrations=integrations_json,
        tags=tags_json,
    )
    db.session.add(new_tool)
    db.session.flush()  # ensure ID is assigned

    # Add the category relationship for the exact category entry, idempotently
    if new_category:
        existing_rel = ToolCategory.query.filter_by(tool_id=new_tool.id, category_name=new_category).first()
        if not existing_rel:
            db.session.add(ToolCategory(tool_id=new_tool.id, category_name=new_category))

    # Create merged-category entries with previously existing categories for this name
    # Avoid premature autoflush while we inspect existing rows
    from contextlib import contextmanager
    
    with db.session.no_autoflush:
        existing_entries = Tool.query.filter(Tool.name == name).all()
        existing_categories = sorted({t.category for t in existing_entries if t.category and ' & ' not in t.category})

    for existing_cat in existing_categories:
        if existing_cat == new_category:
            continue
        merged_label = merge_category_label(existing_cat, new_category)
        # If a merged entry for this pair doesn't exist, create it
        merged_exists = Tool.query.filter_by(name=name, category=merged_label).first()
        if not merged_exists:
            merged_tool = Tool(
                name=name,
                description=tool_data['description'],
                short_description=tool_data['short_description'] or tool_data['description'][:200],
                logo=tool_data.get('logo', '🌇'),
                category=merged_label,
                rating=tool_data.get('rating', 4.6),
                review_count=tool_data.get('review_count', 100),
                pricing=tool_data['pricing'],
                website=tool_data['website'],
                features=features_json,
                integrations=integrations_json,
                tags=tags_json,
            )
            db.session.add(merged_tool)
            db.session.flush()
            # We skip adding ToolCategory rows for merged labels to avoid clutter

    return new_tool


def import_pdf(pdf_path: str) -> List[str]:
    raw = extract_text_from_pdf(pdf_path)
    raw = normalize_bullets(raw)
    
    print(f"Extracted text length: {len(raw)} characters")
    
    sections = split_sections(raw)
    print(f"Found {len(sections)} sections")
    
    # Extract category exactly as filename (without extension)
    filename = os.path.basename(pdf_path)
    category = os.path.splitext(filename)[0]
    
    print(f"Category determined from filename '{filename}': {category}")
    
    imported: List[str] = []
    skipped: List[str] = []
    
    for i, section in enumerate(sections):
        print(f"Processing section {i+1}/{len(sections)}...")
        parsed = parse_section(section)
        if not parsed:
            # Try to get the name for reporting what was skipped
            lines = section.split('\n')
            if lines:
                first_line = lines[0].strip()
                if first_line:
                    skipped.append(first_line)
            print(f"  Skipped section {i+1}")
            continue
        
        # Set category from filename
        parsed['category'] = category
        
        print(f"  Parsed: {parsed['name']} (Category: {category})")
        upsert_tool(parsed)
        imported.append(parsed['name'])
    
    db.session.commit()
    
    if skipped:
        print(f"\nSkipped {len(skipped)} sections (likely document titles):")
        for name in skipped[:5]:  # Show first 5
            print(f"  - {name}")
        if len(skipped) > 5:
            print(f"  ... and {len(skipped) - 5} more")
    
    return imported


def main():
    if len(sys.argv) < 2:
        print('Usage: python import_tools_from_pdf_final.py path/to/file.pdf')
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    app = create_app()
    
    with app.app_context():
        db.create_all()
        
        # Migrate existing tools to new category system
        migrate_existing_tools()
        
        print(f"Starting import from: {pdf_path}")
        names = import_pdf(pdf_path)
        
        if names:
            print(f'\nSuccessfully imported {len(names)} tools:')
            for i, name in enumerate(names, 1):
                print(f"{i:2d}. {name}")
                
            # Show category information for imported tools
            print("\nCategory information for imported tools:")
            for name in names:
                tool = Tool.query.filter_by(name=name).first()
                if tool:
                    categories = tool.get_all_categories()
                    merged = tool.get_merged_category_string()
                    print(f"  {name}: {merged} (Categories: {', '.join(categories)})")
            
            # Show all tools and their categories
            show_tools_categories()
        else:
            print('No tools imported. Please verify the PDF format.')


if __name__ == '__main__':
    main()
