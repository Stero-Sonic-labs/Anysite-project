"""
=============================================================================
RAG RETRIEVER SCRIPT
=============================================================================
Purpose: Retrieves relevant documents for Retrieval Augmented Generation
Use Case: Core component that finds context for LLM to answer questions
Key Feature: Multiple retrieval strategies for better accuracy
=============================================================================

WHAT IS RETRIEVAL IN RAG:
- Takes user's question
- Searches vector database for relevant documents
- Returns most similar/relevant content
- This context is then given to LLM for answering

RETRIEVAL STRATEGIES:
1. Semantic Search: Pure vector similarity
2. Hybrid Search: Combines semantic + keyword matching
3. Reranking: Two-stage retrieval for better accuracy
4. Filtered Search: Apply metadata filters (date, category, etc.)

QUALITY FACTORS:
- top_k: How many documents to retrieve (more = more context)
- score_threshold: Minimum similarity to include (higher = stricter)
- retrieval_method: Which strategy to use
=============================================================================
"""

from typing import List, Dict, Any
import numpy as np


class RAGRetriever:
    """
    Retrieves relevant context for RAG applications
    
    WHAT IT DOES:
    - Converts user question to embedding
    - Searches vector database for similar documents
    - Filters and ranks results
    - Returns most relevant context
    
    COMPONENTS NEEDED:
    - vector_db: Where documents are stored
    - embeddings_generator: Converts text to vectors
    
    RETRIEVAL FLOW:
    User Query → Embedding → Vector Search → Filter → Rank → Return Results
    """
    
    def __init__(self, vector_db, embeddings_generator):
        """
        Initialize RAG retriever with required components
        
        Args:
            vector_db: Vector database instance (stores all documents)
            embeddings_generator: Converts text to embeddings
        
        EXAMPLE:
            retriever = RAGRetriever(vector_db, embeddings_gen)
        """
        self.vector_db = vector_db
        self.embeddings_generator = embeddings_generator
    
    def retrieve(self, query: str, top_k: int = 5, score_threshold: float = 0.7) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents for a query (BASIC SEMANTIC SEARCH)
        
        HOW IT WORKS:
        1. Convert query to embedding vector
        2. Search vector database for similar vectors
        3. Filter results by similarity threshold
        4. Return top K results
        
        Args:
            query: User's question (e.g., "What is Python?")
            top_k: Number of documents to return (default: 5)
                   - More = more context but slower
                   - Less = faster but may miss info
            score_threshold: Minimum similarity score (0-1, default: 0.7)
                            - Higher = stricter, only very relevant docs
                            - Lower = more permissive, may include less relevant
        
        Returns:
            List of relevant documents with:
            - id: Document identifier
            - score: Similarity score (0-1)
            - metadata: Document text and other info
        
        EXAMPLE:
            results = retriever.retrieve("What is Python?", top_k=3, score_threshold=0.8)
            # Returns top 3 documents with similarity >= 0.8
        """
        # STEP 1: Convert user query to embedding vector
        query_embedding = self.embeddings_generator.generate_embedding(query)
        
        # STEP 2: Search vector database for similar documents
        results = self.vector_db.search(query_embedding, top_k=top_k)
        
        # STEP 3: Filter results by minimum similarity threshold
        # Only keep documents that are similar enough
        filtered_results = [r for r in results if r['score'] >= score_threshold]
        
        return filtered_results
    
    def retrieve_with_reranking(self, query: str, top_k: int = 5, rerank_top_n: int = 20) -> List[Dict[str, Any]]:
        """
        Retrieve and rerank documents
        
        Args:
            query: User query string
            top_k: Final number of documents to return
            rerank_top_n: Number of candidates to retrieve before reranking
            
        Returns:
            Reranked list of documents
        """
        # First retrieval - get more candidates
        candidates = self.retrieve(query, top_k=rerank_top_n, score_threshold=0.0)
        
        # Mock reranking (in real implementation, use cross-encoder or similar)
        # Here we just add some noise to simulate reranking
        for candidate in candidates:
            rerank_score = candidate['score'] * (1 + np.random.uniform(-0.1, 0.1))
            candidate['rerank_score'] = rerank_score
        
        # Sort by rerank score
        candidates.sort(key=lambda x: x['rerank_score'], reverse=True)
        
        return candidates[:top_k]
    
    def retrieve_with_filters(self, query: str, filters: Dict[str, Any], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieve documents with metadata filtering
        
        Args:
            query: User query string
            filters: Dictionary of metadata filters
            top_k: Number of documents to retrieve
            
        Returns:
            Filtered list of documents
        """
        # Get initial results
        results = self.retrieve(query, top_k=top_k * 2, score_threshold=0.0)
        
        # Apply metadata filters
        filtered_results = []
        for result in results:
            metadata = result.get('metadata', {})
            
            # Check if all filter conditions are met
            match = True
            for key, value in filters.items():
                if metadata.get(key) != value:
                    match = False
                    break
            
            if match:
                filtered_results.append(result)
                if len(filtered_results) >= top_k:
                    break
        
        return filtered_results
    
    def hybrid_search(self, query: str, top_k: int = 5, alpha: float = 0.5) -> List[Dict[str, Any]]:
        """
        Combine semantic and keyword search
        
        Args:
            query: User query string
            top_k: Number of documents to retrieve
            alpha: Weight for semantic search (1-alpha for keyword search)
            
        Returns:
            Hybrid search results
        """
        # Semantic search
        semantic_results = self.retrieve(query, top_k=top_k * 2, score_threshold=0.0)
        
        # Mock keyword search (in real implementation, use BM25 or similar)
        keyword_scores = {}
        for result in semantic_results:
            # Simple keyword matching
            text = result['metadata'].get('text', '').lower()
            query_lower = query.lower()
            keyword_score = sum(1 for word in query_lower.split() if word in text)
            keyword_scores[result['id']] = keyword_score
        
        # Normalize keyword scores
        max_keyword = max(keyword_scores.values()) if keyword_scores else 1
        
        # Combine scores
        for result in semantic_results:
            semantic_score = result['score']
            keyword_score = keyword_scores.get(result['id'], 0) / max_keyword
            result['hybrid_score'] = alpha * semantic_score + (1 - alpha) * keyword_score
        
        # Sort by hybrid score
        semantic_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        return semantic_results[:top_k]


def main():
    # Mock usage example
    print("RAG Retriever initialized")
    print("This script requires vector_db and embeddings_generator instances")
    print("See rag_pipeline.py for complete usage example")


if __name__ == "__main__":
    main()
