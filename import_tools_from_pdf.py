import re
import json
import sys
from typing import List, Dict, Optional

import pdfplumber
from flask import Flask

from models import db, Tool


def create_app() -> Flask:
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ai_tools_hub.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app


def normalize_bullets(text: str) -> str:
    return text.replace('\u2022', '•').replace('•', '•')


def extract_text_from_pdf(pdf_path: str) -> str:
    with pdfplumber.open(pdf_path) as pdf:
        pages_text: List[str] = []
        for page in pdf.pages:
            page_text = page.extract_text() or ''
            pages_text.append(page_text)
    return "\n".join(pages_text)


SECTION_HEADER_RE = re.compile(r"^\s*\d+\)\s*(.+?)\s*$")


def split_sections(raw_text: str) -> List[str]:
    lines = [line.rstrip() for line in raw_text.splitlines()]
    sections: List[List[str]] = []
    current: List[str] = []
    for line in lines:
        if SECTION_HEADER_RE.match(line):
            if current:
                sections.append(current)
                current = []
        current.append(line)
    if current:
        sections.append(current)
    return ["\n".join(s) for s in sections if any(SECTION_HEADER_RE.match(l) for l in s)]


def parse_section(section_text: str) -> Optional[Dict]:
    lines = [l.strip() for l in section_text.splitlines() if l.strip()]
    if not lines:
        return None

    # Title line like: "1) DALL·E 3"
    m = SECTION_HEADER_RE.match(lines[0])
    if not m:
        return None
    name = m.group(1)

    data: Dict[str, object] = {
        'name': name,
        'short_description': '',
        'description': '',
        'category': '',
        'features': [],
        'pricing': 'Freemium',
        'website': '',
        'tags': [],
    }

    # Basic mappings for emojis/categories where possible
    default_logo = '🎨' if 'image' in name.lower() or 'art' in name.lower() else '🧰'
    data['logo'] = default_logo

    # Walk the lines and capture blocks
    block = None
    features: List[str] = []
    for line in lines[1:]:
        low = line.lower()
        if low.startswith('• best for:'):
            data['short_description'] = line.split(':', 1)[1].strip()
            continue
        if low.startswith('• category:'):
            data['category'] = line.split(':', 1)[1].strip()
            continue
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
    if not data['category']:
        data['category'] = 'Design'
    if not data['website']:
        data['website'] = 'https://example.com'

    return data


def upsert_tool(tool_data: Dict) -> Tool:
    # Serialize JSON columns
    features_json = json.dumps(tool_data.get('features', []))
    tags_json = json.dumps(tool_data.get('tags', []))
    integrations_json = json.dumps([])

    existing = Tool.query.filter_by(name=tool_data['name']).first()
    if existing:
        existing.description = tool_data['description']
        existing.short_description = tool_data['short_description'] or existing.short_description
        existing.logo = tool_data.get('logo', existing.logo)
        existing.category = tool_data['category']
        existing.rating = tool_data.get('rating', existing.rating)
        existing.review_count = tool_data.get('review_count', existing.review_count)
        existing.pricing = tool_data['pricing']
        existing.website = tool_data['website']
        existing.features = features_json
        existing.integrations = integrations_json
        existing.tags = tags_json
        return existing
    else:
        new_tool = Tool(
            name=tool_data['name'],
            description=tool_data['description'],
            short_description=tool_data['short_description'] or tool_data['description'][:200],
            logo=tool_data.get('logo', '🧰'),
            category=tool_data['category'],
            rating=tool_data.get('rating', 4.6),
            review_count=tool_data.get('review_count', 100),
            pricing=tool_data['pricing'],
            website=tool_data['website'],
            features=features_json,
            integrations=integrations_json,
            tags=tags_json,
        )
        db.session.add(new_tool)
        return new_tool


def import_pdf(pdf_path: str) -> List[str]:
    raw = extract_text_from_pdf(pdf_path)
    raw = normalize_bullets(raw)
    sections = split_sections(raw)
    imported: List[str] = []
    for section in sections:
        parsed = parse_section(section)
        if not parsed:
            continue
        upsert_tool(parsed)
        imported.append(parsed['name'])
    db.session.commit()
    return imported


def main():
    if len(sys.argv) < 2:
        print('Usage: python import_tools_from_pdf.py path/to/file.pdf')
        sys.exit(1)
    pdf_path = sys.argv[1]
    app = create_app()
    with app.app_context():
        db.create_all()
        names = import_pdf(pdf_path)
        if names:
            print('Imported tools: ' + ', '.join(names))
        else:
            print('No tools imported. Please verify the PDF format.')


if __name__ == '__main__':
    main()


