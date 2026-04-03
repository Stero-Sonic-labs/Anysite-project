"""
=============================================================================
SEMANTIC SEARCH SCRIPT - ADVANCED SEARCH TECHNIQUES
=============================================================================
Purpose: Advanced semantic search with multiple strategies
Use Case: When basic retrieval isn't enough - improves accuracy
Key Features: Multi-query fusion, query expansion, clustering
=============================================================================

WHAT IS SEMANTIC SEARCH:
- Searches by MEANING, not just keywords
- "Python programming" finds "coding in Python" even without exact match
- Uses vector embeddings to understand context
- Much better than traditional keyword search

ADVANCED TECHNIQUES:
1. Multi-Query Search: Generate variations, search all, combine results
2. Query Expansion: Add related terms to improve coverage
3. Hybrid Search: Combine semantic + keyword matching
4. Clustering: Group similar results together

WHY USE ADVANCED SEARCH:
- Better recall (find more relevant documents)
- Better precision (reduce irrelevant results)
- Handle ambiguous queries
- Improve user experience

COMPARISON:
Keyword Search: "python programming" → exact match only
Semantic Search: "python programming" → coding, development, scripting, etc.
=============================================================================
"""

import numpy as np
from typing import List, Dict, Any, Tuple


class SemanticSearch:
    """
    Semantic search engine using vector embeddings
    
    WHAT IT DOES:
    - Searches by meaning, not keywords
    - Supports advanced retrieval strategies
    - Combines multiple search methods
    - Improves search quality
    
    WHEN TO USE:
    - When basic search isn't accurate enough
    - For complex or ambiguous queries
    - When you need high-quality results
    - For production RAG systems
    """
    
    def __init__(self, embeddings_generator, vector_db):
        """
        Initialize semantic search engine
        
        Args:
            embeddings_generator: Converts text to vectors
            vector_db: Stores and searches vectors
        
        EXAMPLE:
            search_engine = SemanticSearch(embeddings_gen, vector_db)
        """
        self.embeddings_generator = embeddings_generator
        self.vector_db = vector_db
    
    def search(self, query: str, top_k: int = 10, 
              filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Perform semantic search (BASIC METHOD)
        
        HOW IT WORKS:
        1. Convert query to embedding
        2. Search vector database
        3. Apply optional metadata filters
        4. Return top K results
        
        Args:
            query: Search query (e.g., "machine learning tutorials")
            top_k: Number of results (default: 10)
            filters: Optional metadata filters
                    Example: {'category': 'tech', 'language': 'en'}
        
        Returns:
            List of search results with scores
        
        EXAMPLE:
            results = search_engine.search(
                query="Python programming",
                top_k=5,
                filters={'category': 'tutorials'}
            )
            
        Returns:
            List of search results with scores
        """
        # Generate query embedding
        query_embedding = self.embeddings_generator.generate_embedding(query)
        
        # Search vector database
        results = self.vector_db.search(query_embedding, top_k=top_k * 2)
        
        # Apply filters if provided
        if filters:
            filtered_results = []
            for result in results:
                metadata = result.get('metadata', {})
                match = all(metadata.get(k) == v for k, v in filters.items())
                if match:
                    filtered_results.append(result)
            results = filtered_results
        
        return results[:top_k]
    
    def multi_query_search(self, queries: List[str], top_k: int = 10,
                          fusion_method: str = 'rrf') -> List[Dict[str, Any]]:
        """
        Search with multiple query variations and fuse results
        
        Args:
            queries: List of query variations
            top_k: Number of final results
            fusion_method: 'rrf' (Reciprocal Rank Fusion) or 'score'
            
        Returns:
            Fused search results
        """
        all_results = {}
        
        # Search with each query
        for query in queries:
            results = self.search(query, top_k=top_k * 2)
            
            for rank, result in enumerate(results):
                doc_id = result['id']
                
                if doc_id not in all_results:
                    all_results[doc_id] = {
                        'result': result,
                        'ranks': [],
                        'scores': []
                    }
                
                all_results[doc_id]['ranks'].append(rank + 1)
                all_results[doc_id]['scores'].append(result['score'])
        
        # Fuse results
        fused_results = []
        for doc_id, data in all_results.items():
            result = data['result'].copy()
            
            if fusion_method == 'rrf':
                # Reciprocal Rank Fusion
                k = 60  # RRF constant
                rrf_score = sum(1 / (k + rank) for rank in data['ranks'])
                result['fused_score'] = rrf_score
            else:
                # Average score
                result['fused_score'] = np.mean(data['scores'])
            
            fused_results.append(result)
        
        # Sort by fused score
        fused_results.sort(key=lambda x: x['fused_score'], reverse=True)
        
        return fused_results[:top_k]
    
    def search_with_expansion(self, query: str, expansion_terms: List[str],
                             top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Search with query expansion
        
        Args:
            query: Original query
            expansion_terms: Additional terms to expand the query
            top_k: Number of results
            
        Returns:
            Expanded search results
        """
        # Create expanded queries
        expanded_queries = [query]
        for term in expansion_terms:
            expanded_queries.append(f"{query} {term}")
        
        # Use multi-query search
        return self.multi_query_search(expanded_queries, top_k=top_k)
    
    def find_similar_documents(self, document_id: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Find documents similar to a given document
        
        Args:
            document_id: ID of the reference document
            top_k: Number of similar documents to return
            
        Returns:
            List of similar documents
        """
        # Get the document's vector
        if document_id not in self.vector_db.ids:
            raise ValueError(f"Document {document_id} not found")
        
        idx = self.vector_db.ids.index(document_id)
        doc_vector = self.vector_db.vectors[idx]
        
        # Search for similar documents
        results = self.vector_db.search(doc_vector, top_k=top_k + 1)
        
        # Remove the document itself from results
        results = [r for r in results if r['id'] != document_id]
        
        return results[:top_k]
    
    def cluster_search_results(self, query: str, num_clusters: int = 3,
                              results_per_cluster: int = 3) -> Dict[int, List[Dict[str, Any]]]:
        """
        Search and cluster results
        
        Args:
            query: Search query
            num_clusters: Number of clusters
            results_per_cluster: Results to return per cluster
            
        Returns:
            Dictionary mapping cluster IDs to results
        """
        # Get more results for clustering
        results = self.search(query, top_k=num_clusters * results_per_cluster * 2)
        
        if not results:
            return {}
        
        # Extract vectors
        vectors = []
        for result in results:
            idx = self.vector_db.ids.index(result['id'])
            vectors.append(self.vector_db.vectors[idx])
        
        vectors = np.array(vectors)
        
        # Simple k-means clustering (mock implementation)
        # In real implementation, use sklearn or similar
        cluster_assignments = np.random.randint(0, num_clusters, len(results))
        
        # Group results by cluster
        clustered_results = {i: [] for i in range(num_clusters)}
        for result, cluster_id in zip(results, cluster_assignments):
            if len(clustered_results[cluster_id]) < results_per_cluster:
                clustered_results[cluster_id].append(result)
        
        return clustered_results


def main():
    # Example usage
    print("Semantic Search Engine")
    print("="*50)
    print("\nThis script requires embeddings_generator and vector_db instances")
    print("See rag_pipeline.py for complete integration example")


if __name__ == "__main__":
    main()
