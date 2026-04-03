"""
=============================================================================
VECTOR DATABASE SCRIPT
=============================================================================
Purpose: Stores and searches vector embeddings for similarity matching
Use Case: Core storage system for RAG - enables semantic search
Mock Implementation: In-memory storage (real: Pinecone, Weaviate, ChromaDB)
=============================================================================

KEY CONCEPTS:
- Vector Database: Specialized DB for storing and searching embeddings
- Similarity Search: Find vectors closest to a query vector
- Metadata: Additional info stored with each vector (text, source, etc.)
- CRUD Operations: Create, Read, Update, Delete vectors

REAL-WORLD ALTERNATIVES:
- Pinecone (cloud, managed)
- Weaviate (open-source, self-hosted)
- ChromaDB (lightweight, embedded)
- Qdrant (high-performance)
- FAISS (Facebook, local)
=============================================================================
"""

import numpy as np
from typing import List, Dict, Any, Tuple
import json


class VectorDatabase:
    """
    Mock vector database for storing and searching embeddings
    
    WHAT IT DOES:
    - Stores embedding vectors with IDs and metadata
    - Searches for similar vectors using cosine similarity
    - Supports CRUD operations (Create, Read, Update, Delete)
    - Can save/load database to/from disk
    
    DATA STRUCTURE:
    - vectors: List of embedding vectors (the numerical data)
    - ids: List of unique identifiers (e.g., "doc_1", "doc_2")
    - metadata: List of additional info (text, source, category, etc.)
    
    LIMITATIONS (Mock Version):
    - Stores everything in memory (lost on restart)
    - Linear search (slow for large datasets)
    - No indexing or optimization
    
    PRODUCTION ALTERNATIVES:
    - Use Pinecone, Weaviate, or ChromaDB for real applications
    """
    
    def __init__(self, dimension: int = 1536):
        """
        Initialize the vector database
        
        Args:
            dimension: Size of embedding vectors (must match embeddings generator)
                      Common values: 384, 768, 1536, 4096
        
        IMPORTANT: All vectors must have the same dimension!
        """
        self.dimension = dimension  # Size of each vector
        self.vectors = []          # List to store all embedding vectors
        self.metadata = []         # List to store metadata for each vector
        self.ids = []              # List to store unique IDs for each vector
        print(f"Initialized Vector Database with dimension {dimension}")
    
    def insert(self, vector_id: str, vector: List[float], metadata: Dict[str, Any] = None):
        """
        Insert a vector into the database
        
        WHAT HAPPENS:
        1. Validates vector dimension matches database
        2. Stores vector, ID, and metadata in parallel lists
        3. Maintains alignment: vectors[i], ids[i], metadata[i] belong together
        
        Args:
            vector_id: Unique identifier (e.g., "doc_123", "chunk_5")
            vector: Embedding vector (must be same dimension as database)
            metadata: Optional dict with extra info (text, source, category, etc.)
        
        EXAMPLE:
            db.insert("doc_1", [0.1, 0.2, ...], {"text": "Hello", "source": "file.txt"})
        
        RAISES:
            ValueError: If vector dimension doesn't match database dimension
        """
        # VALIDATION: Check if vector has correct dimension
        if len(vector) != self.dimension:
            raise ValueError(f"Vector dimension mismatch. Expected {self.dimension}, got {len(vector)}")
        
        # STEP 1: Add vector ID to the list
        self.ids.append(vector_id)
        
        # STEP 2: Add vector to the list
        self.vectors.append(vector)
        
        # STEP 3: Add metadata (or empty dict if none provided)
        self.metadata.append(metadata or {})
        
        print(f"Inserted vector {vector_id}")
    
    def batch_insert(self, data: List[Dict[str, Any]]):
        """
        Insert multiple vectors at once (bulk operation)
        
        WHY USE THIS:
        - More efficient than calling insert() many times
        - Useful for initial data loading
        - Better for importing from CSV or database
        
        Args:
            data: List of dictionaries, each containing:
                  - 'id': Unique identifier
                  - 'vector': Embedding vector
                  - 'metadata': Optional metadata dict
        
        EXAMPLE:
            data = [
                {'id': 'doc_1', 'vector': [0.1, 0.2, ...], 'metadata': {'text': 'Hello'}},
                {'id': 'doc_2', 'vector': [0.3, 0.4, ...], 'metadata': {'text': 'World'}}
            ]
            db.batch_insert(data)
        """
        # Loop through each item and insert it
        for item in data:
            self.insert(item['id'], item['vector'], item.get('metadata'))
    
    def search(self, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar vectors using cosine similarity
        
        THIS IS THE CORE OF RAG:
        - Takes a query vector (from user question)
        - Compares it to all stored vectors
        - Returns the most similar ones
        
        HOW IT WORKS:
        1. Calculate similarity between query and each stored vector
        2. Sort by similarity (highest first)
        3. Return top K most similar results
        
        Args:
            query_vector: Query embedding vector (from user's question)
            top_k: Number of results to return (default: 5)
                   Higher = more context but slower
                   Lower = faster but less context
            
        Returns:
            List of dictionaries, each containing:
            - 'id': Vector ID
            - 'score': Similarity score (0-1, higher = more similar)
            - 'metadata': Associated metadata (text, source, etc.)
        
        EXAMPLE:
            results = db.search(query_vector, top_k=3)
            # Returns: [
            #   {'id': 'doc_5', 'score': 0.95, 'metadata': {...}},
            #   {'id': 'doc_2', 'score': 0.87, 'metadata': {...}},
            #   {'id': 'doc_8', 'score': 0.82, 'metadata': {...}}
            # ]
        """
        # EDGE CASE: Return empty if no vectors in database
        if not self.vectors:
            return []
        
        # STEP 1: Convert query to numpy array for calculation
        query_np = np.array(query_vector)
        similarities = []
        
        # STEP 2: Calculate similarity with each stored vector
        for idx, vector in enumerate(self.vectors):
            vector_np = np.array(vector)
            # Cosine similarity (dot product since vectors are normalized)
            similarity = np.dot(query_np, vector_np)
            # Store index and similarity score
            similarities.append((idx, similarity))
        
        # STEP 3: Sort by similarity score (highest first)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Get top_k results
        results = []
        for idx, score in similarities[:top_k]:
            results.append({
                'id': self.ids[idx],
                'score': float(score),
                'metadata': self.metadata[idx]
            })
        
        return results
    
    def delete(self, vector_id: str) -> bool:
        """
        Delete a vector by ID
        
        Args:
            vector_id: ID of the vector to delete
            
        Returns:
            True if deleted, False if not found
        """
        if vector_id in self.ids:
            idx = self.ids.index(vector_id)
            del self.ids[idx]
            del self.vectors[idx]
            del self.metadata[idx]
            print(f"Deleted vector {vector_id}")
            return True
        return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        return {
            'total_vectors': len(self.vectors),
            'dimension': self.dimension,
            'ids': self.ids
        }
    
    def save_to_file(self, filepath: str):
        """Save database to JSON file"""
        data = {
            'dimension': self.dimension,
            'vectors': self.vectors,
            'metadata': self.metadata,
            'ids': self.ids
        }
        with open(filepath, 'w') as f:
            json.dump(data, f)
        print(f"Database saved to {filepath}")
    
    def load_from_file(self, filepath: str):
        """Load database from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        self.dimension = data['dimension']
        self.vectors = data['vectors']
        self.metadata = data['metadata']
        self.ids = data['ids']
        print(f"Database loaded from {filepath}")


def main():
    # Example usage
    db = VectorDatabase(dimension=1536)
    
    # Insert some mock vectors
    for i in range(10):
        vector = np.random.randn(1536).tolist()
        metadata = {
            'text': f'Document {i}',
            'category': f'Category {i % 3}',
            'timestamp': f'2024-01-{i+1:02d}'
        }
        db.insert(f'doc_{i}', vector, metadata)
    
    # Search
    query_vector = np.random.randn(1536).tolist()
    results = db.search(query_vector, top_k=3)
    
    print("\nSearch Results:")
    for result in results:
        print(f"ID: {result['id']}, Score: {result['score']:.4f}, Metadata: {result['metadata']}")
    
    # Stats
    print("\nDatabase Stats:")
    print(db.get_stats())


if __name__ == "__main__":
    main()
