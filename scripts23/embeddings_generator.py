"""
=============================================================================
EMBEDDINGS GENERATOR SCRIPT
=============================================================================
Purpose: Converts text into numerical vector representations (embeddings)
Use Case: Foundation for semantic search and similarity matching in RAG
Mock Implementation: Uses random vectors instead of real AI models
=============================================================================
"""

import numpy as np
from typing import List, Dict, Any


class EmbeddingsGenerator:
    """
    Mock embeddings generator for text data
    
    WHAT IT DOES:
    - Converts text strings into numerical vectors (embeddings)
    - Each text becomes a list of numbers (e.g., 1536 dimensions)
    - Similar texts should have similar vectors
    
    REAL WORLD USAGE:
    - In production, use OpenAI, Cohere, or HuggingFace models
    - This mock version uses random vectors for testing
    
    WHEN TO USE:
    - Before storing documents in vector database
    - When searching/querying for similar content
    - For semantic similarity calculations
    """
    
    def __init__(self, model_name: str = "text-embedding-ada-002", dimension: int = 1536):
        """
        Initialize the embeddings generator
        
        Args:
            model_name: Name of the embedding model (e.g., "text-embedding-ada-002")
            dimension: Size of the embedding vector (common: 384, 768, 1536)
        
        COMMON DIMENSIONS:
        - OpenAI ada-002: 1536
        - Sentence-BERT: 384 or 768
        - Cohere: 4096
        """
        self.model_name = model_name
        self.dimension = dimension
        print(f"Initialized {model_name} with dimension {dimension}")
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for a single text
        
        HOW IT WORKS:
        1. Takes text as input
        2. Converts to numerical vector
        3. Normalizes vector (makes length = 1)
        4. Returns as list of floats
        
        Args:
            text: Input text string (e.g., "What is Python?")
            
        Returns:
            List of floats representing the embedding vector
            Example: [0.123, -0.456, 0.789, ...] (1536 numbers)
        
        MOCK BEHAVIOR:
        - Generates random numbers (in real: uses AI model)
        - Normalizes to unit length (important for cosine similarity)
        """
        # STEP 1: Generate random vector (MOCK - real version calls AI API)
        embedding = np.random.randn(self.dimension)
        
        # STEP 2: Normalize the vector to unit length
        # This ensures cosine similarity works correctly
        # Formula: vector / ||vector|| (divide by magnitude)
        embedding = embedding / np.linalg.norm(embedding)
        
        # STEP 3: Convert numpy array to Python list
        return embedding.tolist()
    
    def batch_generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts at once
        
        WHY BATCH PROCESSING:
        - More efficient than one-by-one
        - Reduces API calls in production
        - Faster processing for large datasets
        
        Args:
            texts: List of text strings
            Example: ["Text 1", "Text 2", "Text 3"]
            
        Returns:
            List of embedding vectors (one per input text)
            Example: [[0.1, 0.2, ...], [0.3, 0.4, ...], ...]
        
        USE CASE:
        - Indexing multiple documents at once
        - Processing CSV files with many rows
        - Bulk data import into vector database
        """
        embeddings = []
        # Process each text and collect embeddings
        for text in texts:
            embeddings.append(self.generate_embedding(text))
        return embeddings
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors
        
        WHAT IS COSINE SIMILARITY:
        - Measures how similar two vectors are
        - Range: -1 (opposite) to 1 (identical)
        - 0 means perpendicular (unrelated)
        
        FORMULA:
        similarity = (A · B) / (||A|| × ||B||)
        Since our vectors are normalized: similarity = A · B (dot product)
        
        Args:
            vec1: First embedding vector
            vec2: Second embedding vector
            
        Returns:
            Similarity score between -1 and 1
            - 1.0 = identical/very similar
            - 0.0 = unrelated
            - -1.0 = opposite
        
        USE CASE:
        - Compare query to documents
        - Find similar items
        - Measure relevance
        """
        # Convert lists to numpy arrays for calculation
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        
        # Calculate dot product (since vectors are normalized)
        # This gives us the cosine similarity directly
        return float(np.dot(vec1_np, vec2_np))


def main():
    """
    EXAMPLE USAGE - How to use this script
    
    STEPS DEMONSTRATED:
    1. Initialize generator
    2. Generate single embedding
    3. Generate batch embeddings
    4. Calculate similarity between embeddings
    """
    
    # STEP 1: Create embeddings generator instance
    # Default: OpenAI ada-002 model with 1536 dimensions
    generator = EmbeddingsGenerator()
    
    # STEP 2: Generate embedding for single text
    # This converts text into a numerical vector
    text = "This is a sample text for embedding generation"
    embedding = generator.generate_embedding(text)
    print(f"Generated embedding of dimension: {len(embedding)}")
    # Output: Generated embedding of dimension: 1536
    
    # STEP 3: Generate embeddings for multiple texts (batch processing)
    # More efficient than calling generate_embedding() multiple times
    texts = [
        "First document about AI",
        "Second document about machine learning",
        "Third document about embeddings"
    ]
    batch_embeddings = generator.batch_generate_embeddings(texts)
    print(f"Generated {len(batch_embeddings)} embeddings")
    # Output: Generated 3 embeddings
    
    # STEP 4: Calculate similarity between two embeddings
    # This shows how similar two texts are (0-1 scale)
    similarity = generator.cosine_similarity(batch_embeddings[0], batch_embeddings[1])
    print(f"Similarity between first two documents: {similarity:.4f}")
    # Output: Similarity between first two documents: 0.8234 (example)
    
    # INTERPRETATION:
    # - High similarity (>0.7): Documents are very related
    # - Medium similarity (0.3-0.7): Somewhat related
    # - Low similarity (<0.3): Not related


if __name__ == "__main__":
    main()
