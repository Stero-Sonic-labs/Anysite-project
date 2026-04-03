"""
=============================================================================
CONTEXT COMPRESSOR SCRIPT - OPTIMIZE CONTEXT FOR LLM
=============================================================================
Purpose: Reduces retrieved context to fit within LLM token limits
Use Case: When you retrieve too much context, compress it intelligently
Key Feature: Multiple compression strategies without losing important info
=============================================================================

THE TOKEN LIMIT PROBLEM:
- LLMs have maximum input size (e.g., GPT-4: 8K, 32K, 128K tokens)
- Retrieved documents may exceed this limit
- Need to compress while keeping relevant information
- Can't just truncate - might lose important context

COMPRESSION STRATEGIES:
1. Relevance-based: Keep highest scoring documents
2. Extraction: Pull out most relevant sentences
3. Summarization: Use AI to summarize (advanced)
4. Deduplication: Remove redundant information
5. Reordering: Put important info at start/end

WHY COMPRESSION MATTERS:
- Prevents token limit errors
- Reduces API costs (fewer tokens = cheaper)
- Improves response quality (less noise)
- Faster processing (less text to analyze)

TOKEN ESTIMATION:
- 1 token ≈ 4 characters (English)
- 1 token ≈ 0.75 words (English)
- Varies by language and tokenizer
=============================================================================
"""

from typing import List, Dict, Any
import re


class ContextCompressor:
    """
    Compresses retrieved context to fit within token limits
    
    WHAT IT DOES:
    - Takes retrieved documents (may be too long)
    - Compresses to fit LLM token limit
    - Preserves most important information
    - Removes redundancy
    
    WHEN TO USE:
    - Retrieved context exceeds token limit
    - Want to reduce API costs
    - Need to prioritize most relevant info
    - Have many similar/duplicate documents
    
    COMPRESSION METHODS:
    1. compress_by_relevance() - Keep top scoring docs
    2. compress_by_extraction() - Extract key sentences
    3. deduplicate_context() - Remove duplicates
    4. reorder_for_context() - Strategic positioning
    """
    
    def __init__(self, max_tokens: int = 2000):
        """
        Initialize context compressor with token limit
        
        Args:
            max_tokens: Maximum tokens allowed (default: 2000)
                       Adjust based on your LLM:
                       - GPT-3.5: ~4K total (leave room for response)
                       - GPT-4: ~8K, 32K, or 128K
                       - Claude: ~100K
        
        EXAMPLE:
            # For GPT-3.5 with 4K limit
            # Reserve 1K for question + response
            compressor = ContextCompressor(max_tokens=3000)
        """
        self.max_tokens = max_tokens
    
    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count (rough approximation)
        
        TOKEN COUNTING:
        - Exact: Use tiktoken library (OpenAI)
        - Approximate: ~4 characters per token (this method)
        
        ACCURACY:
        - Good enough for compression decisions
        - For billing, use exact tokenizer
        
        Args:
            text: Input text to estimate
            
        Returns:
            Estimated token count
        
        EXAMPLE:
            text = "Hello world"  # 11 characters
            tokens = compressor.estimate_tokens(text)
            # Returns: 2-3 tokens (11 // 4 = 2)
        """
        # ROUGH ESTIMATION: ~4 characters per token
        # This is approximate but fast
        # For exact count, use: tiktoken.encoding_for_model("gpt-4").encode(text)
        return len(text) // 4
    
    def compress_by_relevance(self, documents: List[Dict[str, Any]], 
                             query: str = None) -> List[Dict[str, Any]]:
        """
        Compress documents by relevance scores
        
        Args:
            documents: Retrieved documents with scores
            query: Optional query for additional relevance filtering
            
        Returns:
            Compressed list of documents
        """
        # Sort by score
        sorted_docs = sorted(documents, key=lambda x: x.get('score', 0), reverse=True)
        
        compressed = []
        total_tokens = 0
        
        for doc in sorted_docs:
            text = doc.get('metadata', {}).get('text', '')
            tokens = self.estimate_tokens(text)
            
            if total_tokens + tokens <= self.max_tokens:
                compressed.append(doc)
                total_tokens += tokens
            else:
                # Try to include partial document
                remaining_tokens = self.max_tokens - total_tokens
                if remaining_tokens > 100:  # Only if meaningful amount remains
                    partial_text = text[:remaining_tokens * 4]
                    partial_doc = doc.copy()
                    partial_doc['metadata'] = doc['metadata'].copy()
                    partial_doc['metadata']['text'] = partial_text + "..."
                    partial_doc['truncated'] = True
                    compressed.append(partial_doc)
                break
        
        return compressed
    
    def compress_by_extraction(self, documents: List[Dict[str, Any]], 
                              query: str) -> List[Dict[str, Any]]:
        """
        Extract most relevant sentences from documents
        
        Args:
            documents: Retrieved documents
            query: User query
            
        Returns:
            Documents with extracted relevant sentences
        """
        query_terms = set(query.lower().split())
        compressed = []
        total_tokens = 0
        
        for doc in documents:
            text = doc.get('metadata', {}).get('text', '')
            sentences = re.split(r'[.!?]+', text)
            
            # Score sentences by query term overlap
            scored_sentences = []
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                
                sentence_terms = set(sentence.lower().split())
                overlap = len(query_terms & sentence_terms)
                scored_sentences.append((sentence, overlap))
            
            # Sort by relevance
            scored_sentences.sort(key=lambda x: x[1], reverse=True)
            
            # Take top sentences that fit
            extracted_text = []
            for sentence, _ in scored_sentences:
                tokens = self.estimate_tokens(sentence)
                if total_tokens + tokens <= self.max_tokens:
                    extracted_text.append(sentence)
                    total_tokens += tokens
                else:
                    break
            
            if extracted_text:
                compressed_doc = doc.copy()
                compressed_doc['metadata'] = doc['metadata'].copy()
                compressed_doc['metadata']['text'] = '. '.join(extracted_text) + '.'
                compressed_doc['compressed'] = True
                compressed.append(compressed_doc)
            
            if total_tokens >= self.max_tokens:
                break
        
        return compressed
    
    def compress_by_summarization(self, documents: List[Dict[str, Any]]) -> str:
        """
        Create a summary of all documents (mock implementation)
        
        Args:
            documents: Retrieved documents
            
        Returns:
            Summarized text
        """
        # In real implementation, this would use an LLM for summarization
        # Here we just concatenate and truncate
        
        all_text = []
        for doc in documents:
            text = doc.get('metadata', {}).get('text', '')
            all_text.append(text)
        
        combined = ' '.join(all_text)
        
        # Truncate to max tokens
        max_chars = self.max_tokens * 4
        if len(combined) > max_chars:
            combined = combined[:max_chars] + "..."
        
        return combined
    
    def deduplicate_context(self, documents: List[Dict[str, Any]], 
                           similarity_threshold: float = 0.9) -> List[Dict[str, Any]]:
        """
        Remove duplicate or highly similar documents
        
        Args:
            documents: Retrieved documents
            similarity_threshold: Threshold for considering documents as duplicates
            
        Returns:
            Deduplicated documents
        """
        if not documents:
            return []
        
        deduplicated = [documents[0]]
        
        for doc in documents[1:]:
            text1 = doc.get('metadata', {}).get('text', '').lower()
            
            is_duplicate = False
            for existing_doc in deduplicated:
                text2 = existing_doc.get('metadata', {}).get('text', '').lower()
                
                # Simple similarity check (in real implementation, use embeddings)
                common_words = len(set(text1.split()) & set(text2.split()))
                total_words = len(set(text1.split()) | set(text2.split()))
                
                if total_words > 0:
                    similarity = common_words / total_words
                    if similarity >= similarity_threshold:
                        is_duplicate = True
                        break
            
            if not is_duplicate:
                deduplicated.append(doc)
        
        return deduplicated
    
    def reorder_for_context(self, documents: List[Dict[str, Any]], 
                           strategy: str = 'relevance') -> List[Dict[str, Any]]:
        """
        Reorder documents for optimal context presentation
        
        Args:
            documents: Retrieved documents
            strategy: 'relevance', 'chronological', or 'lost_in_middle'
            
        Returns:
            Reordered documents
        """
        if strategy == 'relevance':
            # Most relevant first
            return sorted(documents, key=lambda x: x.get('score', 0), reverse=True)
        
        elif strategy == 'chronological':
            # Sort by timestamp if available
            return sorted(documents, 
                         key=lambda x: x.get('metadata', {}).get('timestamp', ''))
        
        elif strategy == 'lost_in_middle':
            # Put most relevant at start and end (avoid lost in middle effect)
            sorted_docs = sorted(documents, key=lambda x: x.get('score', 0), reverse=True)
            reordered = []
            for i, doc in enumerate(sorted_docs):
                if i % 2 == 0:
                    reordered.insert(0, doc)  # Add to start
                else:
                    reordered.append(doc)  # Add to end
            return reordered
        
        return documents


def main():
    # Example usage
    compressor = ContextCompressor(max_tokens=500)
    
    # Mock documents
    documents = [
        {
            'id': 'doc1',
            'score': 0.95,
            'metadata': {
                'text': 'Python is a high-level programming language. It is known for its simplicity and readability. Python supports multiple programming paradigms.',
                'source': 'doc1.txt'
            }
        },
        {
            'id': 'doc2',
            'score': 0.87,
            'metadata': {
                'text': 'Python was created by Guido van Rossum. It was first released in 1991. Python has become one of the most popular programming languages.',
                'source': 'doc2.txt'
            }
        }
    ]
    
    query = "What is Python programming language?"
    
    # Compress by relevance
    compressed = compressor.compress_by_relevance(documents, query)
    print(f"Compressed to {len(compressed)} documents")
    
    # Extract relevant sentences
    extracted = compressor.compress_by_extraction(documents, query)
    print(f"\nExtracted context from {len(extracted)} documents")
    for doc in extracted:
        print(f"- {doc['metadata']['text'][:100]}...")
    
    # Deduplicate
    deduped = compressor.deduplicate_context(documents)
    print(f"\nDeduplicated: {len(deduped)} unique documents")


if __name__ == "__main__":
    main()
