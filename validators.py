"""
Input Validators for AnySite Hub
================================
Centralized validation for all user inputs to prevent XSS, injection, and data corruption.
"""

from dataclasses import dataclass
from typing import Optional, List, Tuple
import re


@dataclass
class ValidationResult:
    """Result of a validation operation"""
    valid: bool
    data: Optional[dict] = None
    errors: Optional[List[str]] = None


def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """
    Validate email format.
    
    Returns:
        (is_valid, error_message)
    """
    if not email or not isinstance(email, str):
        return False, "Email is required"
    
    email = email.strip().lower()
    
    if len(email) < 5 or len(email) > 120:
        return False, "Email must be between 5 and 120 characters"
    
    # Basic email regex pattern
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Invalid email format"
    
    return True, None


def validate_password(password: str) -> Tuple[bool, Optional[str]]:
    """
    Validate password strength.
    
    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one number
    
    Returns:
        (is_valid, error_message)
    """
    if not password:
        return False, "Password is required"
    
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    
    return True, None


def validate_username(username: str) -> Tuple[bool, Optional[str]]:
    """
    Validate username format.
    
    Returns:
        (is_valid, error_message)
    """
    if not username or not isinstance(username, str):
        return False, "Username is required"
    
    username = username.strip()
    
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    
    if len(username) > 50:
        return False, "Username must be less than 50 characters"
    
    # Only allow alphanumeric characters and underscores
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False, "Username can only contain letters, numbers, and underscores"
    
    return True, None


def validate_url(url: str, require_https: bool = True) -> Tuple[bool, Optional[str]]:
    """
    Validate URL format.
    
    Returns:
        (is_valid, error_message)
    """
    if not url or not isinstance(url, str):
        return False, "URL is required"
    
    url = url.strip()
    
    if len(url) < 10 or len(url) > 500:
        return False, "URL must be between 10 and 500 characters"
    
    # URL pattern
    pattern = r'^https?://[^\s]+$' if not require_https else r'^https://[^\s]+$'
    if not re.match(pattern, url, re.IGNORECASE):
        return False, "Invalid URL format. Must start with http:// or https://"
    
    return True, None


def validate_tool_input(data: dict) -> ValidationResult:
    """
    Validate tool creation/editing input.
    
    Required fields:
    - name (2-100 chars)
    - website (valid URL)
    - short_description (1-200 chars)
    - description (10-5000 chars)
    - category (non-empty)
    - pricing (one of: Free, Freemium, Paid)
    
    Returns:
        ValidationResult with validated data or errors
    """
    errors = []
    validated_data = {}
    
    # Name validation
    name = data.get('name', '').strip()
    if not name:
        errors.append("Tool name is required")
    elif len(name) < 2:
        errors.append("Tool name must be at least 2 characters")
    elif len(name) > 100:
        errors.append("Tool name must be less than 100 characters")
    else:
        validated_data['name'] = name
    
    # Website validation
    website = data.get('website', '').strip()
    is_valid, error = validate_url(website, require_https=False)
    if not is_valid:
        errors.append(f"Website: {error}")
    else:
        validated_data['website'] = website
    
    # Short description validation
    short_desc = data.get('short_description', '').strip()
    if not short_desc:
        errors.append("Short description is required")
    elif len(short_desc) > 200:
        errors.append("Short description must be less than 200 characters")
    else:
        validated_data['short_description'] = short_desc
    
    # Description validation
    description = data.get('description', '').strip()
    if not description:
        errors.append("Description is required")
    elif len(description) < 10:
        errors.append("Description must be at least 10 characters")
    elif len(description) > 5000:
        errors.append("Description must be less than 5000 characters")
    else:
        validated_data['description'] = description
    
    # Category validation
    category = data.get('category', '').strip()
    if not category:
        errors.append("Category is required")
    elif len(category) > 50:
        errors.append("Category must be less than 50 characters")
    else:
        validated_data['category'] = category
    
    # Pricing validation
    pricing = data.get('pricing', '').strip()
    valid_pricing = ['Free', 'Freemium', 'Paid', 'Contact for Pricing']
    if not pricing:
        errors.append("Pricing is required")
    elif pricing not in valid_pricing:
        errors.append(f"Pricing must be one of: {', '.join(valid_pricing)}")
    else:
        validated_data['pricing'] = pricing
    
    # Logo (emoji) validation
    logo = data.get('logo', '🔧').strip()
    validated_data['logo'] = logo if logo else '🔧'
    
    # Tags (optional)
    tags = data.get('tags', [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(',') if t.strip()]
    validated_data['tags'] = tags[:20]  # Limit to 20 tags
    
    if errors:
        return ValidationResult(valid=False, errors=errors)
    
    return ValidationResult(valid=True, data=validated_data)


def validate_post_input(data: dict) -> ValidationResult:
    """
    Validate community post creation input.
    
    Returns:
        ValidationResult with validated data or errors
    """
    errors = []
    validated_data = {}
    
    # Title validation
    title = data.get('title', '').strip()
    if not title:
        errors.append("Title is required")
    elif len(title) < 5:
        errors.append("Title must be at least 5 characters")
    elif len(title) > 200:
        errors.append("Title must be less than 200 characters")
    else:
        validated_data['title'] = title
    
    # Content validation
    content = data.get('content', '').strip()
    if not content:
        errors.append("Content is required")
    elif len(content) < 10:
        errors.append("Content must be at least 10 characters")
    elif len(content) > 10000:
        errors.append("Content must be less than 10000 characters")
    else:
        validated_data['content'] = content
    
    # Type validation
    post_type = data.get('type', 'post').strip()
    valid_types = ['post', 'question', 'discussion', 'tutorial']
    if post_type not in valid_types:
        errors.append(f"Type must be one of: {', '.join(valid_types)}")
    else:
        validated_data['type'] = post_type
    
    # Tags (optional)
    tags = data.get('tags', [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(',') if t.strip()]
    validated_data['tags'] = tags[:10]  # Limit to 10 tags
    
    if errors:
        return ValidationResult(valid=False, errors=errors)
    
    return ValidationResult(valid=True, data=validated_data)


def validate_prompt_input(data: dict) -> ValidationResult:
    """
    Validate AI prompt creation input.
    
    Returns:
        ValidationResult with validated data or errors
    """
    errors = []
    validated_data = {}
    
    # Title validation
    title = data.get('title', '').strip()
    if not title:
        errors.append("Title is required")
    elif len(title) < 5:
        errors.append("Title must be at least 5 characters")
    elif len(title) > 200:
        errors.append("Title must be less than 200 characters")
    else:
        validated_data['title'] = title
    
    # Content validation
    content = data.get('content', '').strip()
    if not content:
        errors.append("Prompt content is required")
    elif len(content) < 10:
        errors.append("Prompt content must be at least 10 characters")
    elif len(content) > 5000:
        errors.append("Prompt content must be less than 5000 characters")
    else:
        validated_data['content'] = content
    
    # Category validation
    category = data.get('category', '').strip()
    if not category:
        errors.append("Category is required")
    else:
        validated_data['category'] = category
    
    # Tool validation (optional)
    tool = data.get('tool', '').strip()
    if tool:
        validated_data['tool'] = tool
    
    # Tool website (optional)
    tool_website = data.get('tool_website', '').strip()
    if tool_website:
        is_valid, error = validate_url(tool_website, require_https=False)
        if not is_valid:
            errors.append(f"Tool website: {error}")
        else:
            validated_data['tool_website'] = tool_website
    
    if errors:
        return ValidationResult(valid=False, errors=errors)
    
    return ValidationResult(valid=True, data=validated_data)


def sanitize_html(text: str) -> str:
    """
    Basic HTML sanitization to prevent XSS.
    Note: For production, consider using a library like bleach.
    
    Args:
        text: Input text that may contain HTML
        
    Returns:
        Sanitized text with dangerous tags removed
    """
    if not text:
        return ''
    
    # Remove script tags and their content
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove javascript: protocol
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    
    # Remove on* event handlers
    text = re.sub(r'\s+on\w+\s*=\s*["\'][^"\']*["\']', '', text, flags=re.IGNORECASE)
    
    # Allow only safe HTML tags
    allowed_tags = ['p', 'br', 'strong', 'em', 'u', 'ul', 'ol', 'li', 'a', 'code', 'pre']
    # This is a simplified sanitizer - for production use bleach library
    
    return text.strip()
