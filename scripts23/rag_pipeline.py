"""
=============================================================================
RAG PIPELINE SCRIPT - COMPLETE END-TO-END ORCHESTRATOR
=============================================================================
Purpose: Ties together ALL RAG components into a single workflow
Use Case: One-stop solution for indexing documents and answering queries
This is the MAIN script you'll use in production
=============================================================================

COMPLETE RAG WORKFLOW:
┌──────────────────────────────────────────────────────────────┐
│ INDEXING PHASE (One-time or periodic)                       │
├──────────────────────────────────────────────────────────────┤
│ 1. Documents → Chunker → Chunks                             │
│ 2. Chunks → Embeddings Generator → Vectors                  │
│ 3. Vectors → Vector Database → Stored & Indexed             │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│ QUERY PHASE (Every user question)                           │
├──────────────────────────────────────────────────────────────┤
│ 1. User Query → Embeddings Generator → Query Vector         │
│ 2. Query Vector → Retriever → Relevant Documents            │
│ 3. Documents + Query → Prompt Builder → Formatted Prompt    │
│ 4. Prompt → LLM (external) → Answer                         │
└──────────────────────────────────────────────────────────────┘

COMPONENTS INTEGRATED:
✓ Vector Database (storage)
✓ Embeddings Generator (vectorization)
✓ Retriever (search)
✓ Prompt Builder (formatting)

WHAT THIS PIPELINE DOES:
- Manages the entire RAG lifecycle
- Handles indexing and querying
- Provides statistics and monitoring
- Supports batch operations
- Enables import/export
=============================================================================
"""

from typing import List, Dict, Any
import json


class RAGPipeline:
    """
    Complete RAG pipeline orchestrator
    
    THIS IS YOUR MAIN INTERFACE FOR RAG
    
    WHAT IT DOES:
    - Index documents (one-time setup)
    - Answer queries (ongoing usage)
    - Manage all components together
    - Handle errors and edge cases
    
    TYPICAL USAGE:
    1. Initialize pipeline with all components
    2. Index your documents once
    3. Query as many times as needed
    4. Update index when documents change
    """
    
    def __init__(self, vector_db, embeddings_generator, retriever, prompt_builder):
        """
        Initialize RAG pipeline with all required components
        
        Args:
            vector_db: Vector database instance (storage)
            embeddings_generator: Converts text to vectors
            retriever: Searches for relevant documents
            prompt_builder: Formats prompts for LLM
        
        SETUP EXAMPLE:
            # Create all components
            vector_db = VectorDatabase(dimension=1536)
            embeddings_gen = EmbeddingsGenerator()
            retriever = RAGRetriever(vector_db, embeddings_gen)
            prompt_builder = PromptBuilder()
            
            # Create pipeline
            pipeline = RAGPipeline(vector_db, embeddings_gen, retriever, prompt_builder)
        """
        self.vector_db = vector_db
        self.embeddings_generator = embeddings_generator
        self.retriever = retriever
        self.prompt_builder = prompt_builder
    
    def index_documents(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Index documents into the vector database (SETUP PHASE)
        
        THIS IS STEP 1: Load your knowledge base
        
        WHAT HAPPENS:
        1. Takes your documents (text + metadata)
        2. Generates embeddings for each document
        3. Stores in vector database
        4. Returns statistics
        
        Args:
            documents: List of documents, each with:
                      - 'id': Unique identifier (required)
                      - 'text': Document content (required)
                      - 'metadata': Extra info like source, date, etc. (optional)
        
        Returns:
            Statistics dictionary with:
            - 'indexed': Number successfully indexed
            - 'failed': Number that failed
            - 'total': Total documents processed
        
        EXAMPLE:
            documents = [
                {
                    'id': 'doc_1',
                    'text': 'Python is a programming language...',
                    'metadata': {'source': 'wiki', 'category': 'tech'}
                },
                {
                    'id': 'doc_2',
                    'text': 'Machine learning is...',
                    'metadata': {'source': 'blog', 'category': 'ai'}
                }
            ]
            stats = pipeline.index_documents(documents)
            print(f"Indexed {stats['indexed']} documents")
        """
        indexed_count = 0
        failed_count = 0
        
        for doc in documents:
            try:
                doc_id = doc['id']
                text = doc['text']
                metadata = doc.get('metadata', {})
                metadata['text'] = text  # Store original text in metadata
                
                # Generate embedding
                embedding = self.embeddings_generator.generate_embedding(text)
                
                # Insert into vector database
                self.vector_db.insert(doc_id, embedding, metadata)
                indexed_count += 1
                
            except Exception as e:
                print(f"Failed to index document {doc.get('id', 'unknown')}: {e}")
                failed_count += 1
        
        return {
            'indexed': indexed_count,
            'failed': failed_count,
            'total': len(documents)
        }
    
    def query(self, user_query: str, top_k: int = 5, 
             retrieval_method: str = 'semantic') -> Dict[str, Any]:
        """
        Execute a RAG query
        
        Args:
            user_query: User's question
            top_k: Number of documents to retrieve
            retrieval_method: 'semantic', 'hybrid', or 'rerank'
            
        Returns:
            Dictionary with retrieved docs, prompt, and metadata
        """
        # Retrieve relevant documents
        if retrieval_method == 'semantic':
            retrieved_docs = self.retriever.retrieve(user_query, top_k=top_k)
        elif retrieval_method == 'hybrid':
            retrieved_docs = self.retriever.hybrid_search(user_query, top_k=top_k)
        elif retrieval_method == 'rerank':
            retrieved_docs = self.retriever.retrieve_with_reranking(user_query, top_k=top_k)
        else:
            raise ValueError(f"Unknown retrieval method: {retrieval_method}")
        
        # Build prompt
        prompt = self.prompt_builder.build_rag_prompt(user_query, retrieved_docs)
        
        return {
            'query': user_query,
            'retrieved_documents': retrieved_docs,
            'prompt': prompt,
            'num_retrieved': len(retrieved_docs),
            'retrieval_method': retrieval_method
        }
    
    def conversational_query(self, user_query: str, chat_history: List[Dict[str, str]] = None,
                            top_k: int = 5) -> Dict[str, Any]:
        """
        Execute a conversational RAG query with history
        
        Args:
            user_query: Current user question
            chat_history: Previous conversation turns
            top_k: Number of documents to retrieve
            
        Returns:
            Query results with conversational context
        """
        # Retrieve documents
        retrieved_docs = self.retriever.retrieve(user_query, top_k=top_k)
        
        # Build conversational prompt
        prompt = self.prompt_builder.build_conversational_rag_prompt(
            user_query, retrieved_docs, chat_history
        )
        
        return {
            'query': user_query,
            'retrieved_documents': retrieved_docs,
            'prompt': prompt,
            'chat_history_length': len(chat_history) if chat_history else 0
        }
    
    def batch_query(self, queries: List[str], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Execute multiple queries in batch
        
        Args:
            queries: List of user queries
            top_k: Number of documents to retrieve per query
            
        Returns:
            List of query results
        """
        results = []
        for query in queries:
            result = self.query(query, top_k=top_k)
            results.append(result)
        
        return results
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics"""
        db_stats = self.vector_db.get_stats()
        
        return {
            'vector_database': db_stats,
            'embeddings_model': self.embeddings_generator.model_name,
            'embedding_dimension': self.embeddings_generator.dimension
        }
    
    def export_index(self, filepath: str):
        """Export vector database index"""
        self.vector_db.save_to_file(filepath)
        print(f"Index exported to {filepath}")
    
    def import_index(self, filepath: str):
        """Import vector database index"""
        self.vector_db.load_from_file(filepath)
        print(f"Index imported from {filepath}")


def main():
    """Example usage of the complete RAG pipeline"""
    print("RAG Pipeline Example")
    print("="*50)
    
    # This is a mock example - in real usage, you would initialize actual instances
    print("\nTo use this pipeline:")
    print("1. Initialize vector_db from vector_database.py")
    print("2. Initialize embeddings_generator from embeddings_generator.py")
    print("3. Initialize retriever from rag_retriever.py")
    print("4. Initialize prompt_builder from prompt_builder.py")
    print("5. Create RAGPipeline instance with all components")
    print("\nExample:")
    print("""
from vector_database import VectorDatabase
from embeddings_generator import EmbeddingsGenerator
from rag_retriever import RAGRetriever
from prompt_builder import PromptBuilder

# Initialize components
vector_db = VectorDatabase(dimension=1536)
embeddings_gen = EmbeddingsGenerator()
retriever = RAGRetriever(vector_db, embeddings_gen)
prompt_builder = PromptBuilder()

# Create pipeline
pipeline = RAGPipeline(vector_db, embeddings_gen, retriever, prompt_builder)

# Index documents
documents = [
    {'id': 'doc1', 'text': 'Your document text here', 'metadata': {'source': 'file.txt'}}
]
pipeline.index_documents(documents)

# Query
result = pipeline.query("Your question here")
print(result['prompt'])
    """)


if __name__ == "__main__":
    main()
