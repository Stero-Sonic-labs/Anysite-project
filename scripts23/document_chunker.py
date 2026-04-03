"""
=============================================================================
DOCUMENT CHUNKER SCRIPT
=============================================================================
Purpose: Splits large documents into smaller, manageable pieces
Use Case: Prepare documents for embedding and RAG retrieval
Why Needed: LLMs have token limits, embeddings work better on focused text
=============================================================================

WHY CHUNKING IS IMPORTANT:
1. Token Limits: LLMs can only process limited text at once
2. Better Embeddings: Smaller chunks = more focused semantic meaning
3. Precise Retrieval: Find exact relevant sections, not entire documents
4. Cost Efficiency: Only embed/process what's needed

CHUNKING STRATEGIES:
1. Character-based: Fixed character count (simple, may break sentences)
2. Sentence-based: Split by sentences (better semantic coherence)
3. Paragraph-based: Split by paragraphs (preserves structure)
4. Semantic: Split by meaning (advanced, requires AI)

OVERLAP CONCEPT:
- Chunks share some text with neighbors
- Prevents losing context at boundaries
- Example: "...end of chunk 1" overlaps with "end of chunk 1..."
=============================================================================
"""

from typing import List, Dict, Any
import re


class DocumentChunker:
    """
    Splits documents into manageable chunks for embedding
    
    WHAT IT DOES:
    - Takes long text and breaks it into smaller pieces
    - Maintains context with overlapping chunks
    - Supports multiple chunking strategies
    
    WHEN TO USE:
    - Before generating embeddings for long documents
    - When document exceeds LLM context window
    - To improve retrieval precision
    
    CHUNK SIZE GUIDELINES:
    - Too small (< 100 chars): Loses context
    - Too large (> 1000 chars): Less precise retrieval
    - Recommended: 300-600 characters or 2-4 sentences
    """
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Initialize chunker with size and overlap settings
        
        Args:
            chunk_size: Maximum characters per chunk (default: 500)
                       Adjust based on your use case:
                       - Short answers: 200-300
                       - General purpose: 400-600
                       - Long context: 800-1000
            
            chunk_overlap: Characters shared between chunks (default: 50)
                          Prevents losing context at boundaries
                          Typical: 10-20% of chunk_size
        
        EXAMPLE:
            chunker = DocumentChunker(chunk_size=400, chunk_overlap=40)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def chunk_by_characters(self, text: str) -> List[str]:
        """
        Split text into chunks by character count (simplest method)
        
        HOW IT WORKS:
        1. Start at position 0
        2. Take chunk_size characters
        3. Move forward by (chunk_size - overlap)
        4. Repeat until end of text
        
        PROS:
        - Simple and fast
        - Predictable chunk sizes
        
        CONS:
        - May break mid-sentence or mid-word
        - Can lose semantic coherence
        
        Args:
            text: Input text to chunk
            
        Returns:
            List of text chunks
        
        EXAMPLE:
            text = "This is a long document..." (1000 chars)
            chunks = chunker.chunk_by_characters(text)
            # Returns: ["This is a...", "...long doc...", "...ument"]
        """
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - self.chunk_overlap
        
        return chunks
    
    def chunk_by_sentences(self, text: str) -> List[str]:
        """
        Split text into chunks by sentences
        
        Args:
            text: Input text to chunk
            
        Returns:
            List of text chunks
        """
        # Split by sentence endings
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= self.chunk_size:
                current_chunk += sentence + " "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + " "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def chunk_by_paragraphs(self, text: str) -> List[str]:
        """
        Split text into chunks by paragraphs
        
        Args:
            text: Input text to chunk
            
        Returns:
            List of text chunks
        """
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            if len(current_chunk) + len(para) <= self.chunk_size:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                # If paragraph is too long, split it further
                if len(para) > self.chunk_size:
                    sub_chunks = self.chunk_by_sentences(para)
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = para + "\n\n"
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def chunk_with_metadata(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Chunk text and attach metadata to each chunk
        
        Args:
            text: Input text to chunk
            metadata: Metadata to attach to each chunk
            
        Returns:
            List of dictionaries with 'text' and 'metadata' keys
        """
        chunks = self.chunk_by_sentences(text)
        
        result = []
        for idx, chunk in enumerate(chunks):
            chunk_data = {
                'text': chunk,
                'metadata': {
                    **(metadata or {}),
                    'chunk_index': idx,
                    'total_chunks': len(chunks),
                    'chunk_size': len(chunk)
                }
            }
            result.append(chunk_data)
        
        return result


def main():
    # Example usage
    chunker = DocumentChunker(chunk_size=200, chunk_overlap=20)
    
    sample_text = """
    Artificial intelligence (AI) is intelligence demonstrated by machines, in contrast to the natural intelligence displayed by humans and animals. Leading AI textbooks define the field as the study of "intelligent agents": any device that perceives its environment and takes actions that maximize its chance of successfully achieving its goals.
    
    Colloquially, the term "artificial intelligence" is often used to describe machines (or computers) that mimic "cognitive" functions that humans associate with the human mind, such as "learning" and "problem solving".
    
    As machines become increasingly capable, tasks considered to require "intelligence" are often removed from the definition of AI, a phenomenon known as the AI effect. A quip in Tesler's Theorem says "AI is whatever hasn't been done yet."
    """
    
    # Chunk by characters
    char_chunks = chunker.chunk_by_characters(sample_text)
    print(f"Character chunks: {len(char_chunks)}")
    
    # Chunk by sentences
    sent_chunks = chunker.chunk_by_sentences(sample_text)
    print(f"Sentence chunks: {len(sent_chunks)}")
    for i, chunk in enumerate(sent_chunks):
        print(f"\nChunk {i+1}: {chunk[:100]}...")
    
    # Chunk with metadata
    metadata = {'source': 'wikipedia', 'topic': 'AI'}
    meta_chunks = chunker.chunk_with_metadata(sample_text, metadata)
    print(f"\nChunks with metadata: {len(meta_chunks)}")
    print(f"First chunk metadata: {meta_chunks[0]['metadata']}")


if __name__ == "__main__":
    main()
