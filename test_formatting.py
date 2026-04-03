"""
Test the ChatGPT-style formatting function
"""
import re

def format_chatgpt_style(text):
    """
    Format AI response text in ChatGPT-like style with proper line breaks and spacing.
    Handles common patterns like Tool listings, features, pricing, etc.
    """
    if not text or not isinstance(text, str):
        return text
    
    # Remove any existing excessive whitespace but preserve intentional line breaks
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Add line breaks before "Tool:" patterns (case-insensitive)
    text = re.sub(r'(?<!\n)\s*Tool:\s*', '\n\n**Tool:** ', text, flags=re.IGNORECASE)
    
    # Add line breaks before "What it does:" patterns
    text = re.sub(r'(?<!\n)\s*What it does:\s*', '\n**What it does:** ', text, flags=re.IGNORECASE)
    
    # Add line breaks before "Key Features:" patterns
    text = re.sub(r'(?<!\n)\s*Key Features:\s*', '\n**Key Features:**\n', text, flags=re.IGNORECASE)
    
    # Add line breaks before "Pricing:" patterns
    text = re.sub(r'(?<!\n)\s*Pricing:\s*', '\n**Pricing:** ', text, flags=re.IGNORECASE)
    
    # Add line breaks before "Best For:" patterns
    text = re.sub(r'(?<!\n)\s*Best For:\s*', '\n**Best For:** ', text, flags=re.IGNORECASE)
    
    # Format bullet points - convert • or * at start of features to new lines
    text = re.sub(r'\s*•\s*', '\n• ', text)
    text = re.sub(r'(?<=\w)\s*\*\s*(?=[A-Z])', '\n• ', text)
    
    # Add spacing between different tools (when we see a tool name followed by another tool)
    text = re.sub(r'(\n\*\*Tool:\*\*[^\n]+)', r'\n\1', text)
    
    # Clean up multiple consecutive newlines (max 2)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Clean up leading/trailing whitespace
    text = text.strip()
    
    return text

# Sample response from the screenshot (the paragraph format)
sample_response = """Here are the top 3 AI writing tools: Tool: Jasper What it does: AI-powered content generation platform Key Features: • Generate blog posts, marketing copy, and more • Supports multiple languages • Brand voice customization Pricing: Freemium Best For: Content creators and marketers looking to scale their content production. Tool: Copy.ai What it does: AI writing assistant for marketing and sales content Key Features: • Generate ad copy, product descriptions, and social media content • Multiple language support • Easy-to-use interface Pricing: Freemium Best For: Marketers and businesses needing quick, high-quality content creation. Tool: Rytr What it does: AI writing assistant for creating high-quality content Key Features: • Supports 30+ languages • Generate blog posts, emails, and ad copy • Customizable tone and style Pricing: Freemium Best For: Content creators, bloggers, and marketers looking for an affordable AI writing tool."""

print("=" * 80)
print("ORIGINAL (Paragraph Format):")
print("=" * 80)
print(sample_response)
print("\n" + "=" * 80)
print("FORMATTED (ChatGPT-like Style):")
print("=" * 80)
formatted = format_chatgpt_style(sample_response)
print(formatted)
print("\n" + "=" * 80)
print("✅ Formatting Complete!")
print("=" * 80)
