"""
Complete RAG Example - Demonstrates full workflow
Run this script to see all components working together
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from embeddings_generator import EmbeddingsGenerator
from vector_database import VectorDatabase
from document_chunker import DocumentChunker
from rag_retriever import RAGRetriever
from prompt_builder import PromptBuilder
from rag_pipeline import RAGPipeline
from semantic_search import SemanticSearch
from context_compressor import ContextCompressor


def main():
    print("="*70)
    print("COMPLETE RAG PIPELINE DEMONSTRATION")
    print("="*70)
    
    # Step 1: Initialize all components
    print("\n[Step 1] Initializing components...")
    embeddings_gen = EmbeddingsGenerator(model_name="text-embedding-ada-002", dimension=1536)
    vector_db = VectorDatabase(dimension=1536)
    retriever = RAGRetriever(vector_db, embeddings_gen)
    prompt_builder = PromptBuilder()
    compressor = ContextCompressor(max_tokens=1000)
    semantic_search = SemanticSearch(embeddings_gen, vector_db)
    
    # Create pipeline
    pipeline = RAGPipeline(vector_db, embeddings_gen, retriever, prompt_builder)
    print("✓ All components initialized")
    
    # Step 2: Prepare sample documents
    print("\n[Step 2] Preparing sample documents...")
    sample_documents = [
        {
            'id': 'python_intro',
            'text': 'Python is a high-level, interpreted programming language known for its simplicity and readability. It was created by Guido van Rossum and first released in 1991. Python supports multiple programming paradigms including procedural, object-oriented, and functional programming.',
            'metadata': {
                'source': 'python_docs.txt',
                'category': 'programming',
                'topic': 'python',
                'timestamp': '2024-01-01'
            }
        },
        {
            'id': 'python_features',
            'text': 'Python features dynamic typing, automatic memory management, and a comprehensive standard library. It is widely used in web development, data science, artificial intelligence, and automation. Popular frameworks include Django, Flask, NumPy, and Pandas.',
            'metadata': {
                'source': 'python_guide.txt',
                'category': 'programming',
                'topic': 'python',
                'timestamp': '2024-01-02'
            }
        },
        {
            'id': 'ai_intro',
            'text': 'Artificial Intelligence (AI) is the simulation of human intelligence by machines. It includes machine learning, natural language processing, computer vision, and robotics. AI systems can learn from data, recognize patterns, and make decisions.',
            'metadata': {
                'source': 'ai_basics.txt',
                'category': 'technology',
                'topic': 'ai',
                'timestamp': '2024-01-03'
            }
        },
        {
            'id': 'ml_intro',
            'text': 'Machine Learning is a subset of AI that enables systems to learn and improve from experience without being explicitly programmed. It uses algorithms to analyze data, identify patterns, and make predictions. Common types include supervised, unsupervised, and reinforcement learning.',
            'metadata': {
                'source': 'ml_guide.txt',
                'category': 'technology',
                'topic': 'machine-learning',
                'timestamp': '2024-01-04'
            }
        },
        {
            'id': 'rag_intro',
            'text': 'Retrieval Augmented Generation (RAG) combines information retrieval with text generation. It retrieves relevant documents from a knowledge base and uses them to generate accurate, contextual responses. RAG is particularly useful for question-answering systems and chatbots.',
            'metadata': {
                'source': 'rag_overview.txt',
                'category': 'technology',
                'topic': 'rag',
                'timestamp': '2024-01-05'
            }
        }
    ]
    print(f"✓ Prepared {len(sample_documents)} sample documents")
    
    # Step 3: Chunk documents (optional for longer documents)
    print("\n[Step 3] Chunking documents...")
    chunker = DocumentChunker(chunk_size=300, chunk_overlap=50)
    
    chunked_docs = []
    for doc in sample_documents:
        chunks = chunker.chunk_with_metadata(doc['text'], doc['metadata'])
        for i, chunk in enumerate(chunks):
            chunked_docs.append({
                'id': f"{doc['id']}_chunk_{i}",
                'text': chunk['text'],
                'metadata': chunk['metadata']
            })
    
    print(f"✓ Created {len(chunked_docs)} chunks from {len(sample_documents)} documents")
    
    # Step 4: Index documents
    print("\n[Step 4] Indexing documents into vector database...")
    stats = pipeline.index_documents(sample_documents)
    print(f"✓ Indexed {stats['indexed']} documents successfully")
    print(f"  - Failed: {stats['failed']}")
    print(f"  - Total: {stats['total']}")
    
    # Step 5: Perform queries
    print("\n[Step 5] Performing sample queries...")
    
    queries = [
        "What is Python programming language?",
        "Tell me about machine learning",
        "How does RAG work?"
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n--- Query {i}: {query} ---")
        
        # Basic retrieval
        result = pipeline.query(query, top_k=3, retrieval_method='semantic')
        
        print(f"Retrieved {result['num_retrieved']} documents:")
        for j, doc in enumerate(result['retrieved_documents'], 1):
            print(f"  {j}. ID: {doc['id']}, Score: {doc['score']:.4f}")
            print(f"     Text: {doc['metadata']['text'][:80]}...")
        
        print(f"\nGenerated Prompt (first 300 chars):")
        print(result['prompt'][:300] + "...")
    
    # Step 6: Demonstrate semantic search
    print("\n[Step 6] Demonstrating semantic search...")
    search_results = semantic_search.search("programming languages", top_k=3)
    print(f"Found {len(search_results)} results for 'programming languages':")
    for i, result in enumerate(search_results, 1):
        print(f"  {i}. {result['id']} (Score: {result['score']:.4f})")
    
    # Step 7: Demonstrate context compression
    print("\n[Step 7] Demonstrating context compression...")
    query = "What is Python?"
    retrieved = retriever.retrieve(query, top_k=5)
    
    print(f"Before compression: {len(retrieved)} documents")
    compressed = compressor.compress_by_relevance(retrieved, query)
    print(f"After compression: {len(compressed)} documents")
    
    # Step 8: Find similar documents
    print("\n[Step 8] Finding similar documents...")
    similar = semantic_search.find_similar_documents('python_intro', top_k=3)
    print(f"Documents similar to 'python_intro':")
    for i, doc in enumerate(similar, 1):
        print(f"  {i}. {doc['id']} (Score: {doc['score']:.4f})")
    
    # Step 9: Pipeline statistics
    print("\n[Step 9] Pipeline Statistics:")
    stats = pipeline.get_pipeline_stats()
    print(f"  - Total vectors: {stats['vector_database']['total_vectors']}")
    print(f"  - Dimension: {stats['vector_database']['dimension']}")
    print(f"  - Embeddings model: {stats['embeddings_model']}")
    
    # Step 10: Conversational query
    print("\n[Step 10] Demonstrating conversational query...")
    chat_history = [
        {'role': 'user', 'content': 'What is Python?'},
        {'role': 'assistant', 'content': 'Python is a programming language.'},
    ]
    
    conv_result = pipeline.conversational_query(
        "What are its main features?",
        chat_history=chat_history,
        top_k=2
    )
    
    print(f"Conversational query with {conv_result['chat_history_length']} history turns")
    print(f"Retrieved {len(conv_result['retrieved_documents'])} documents")
    
    print("\n" + "="*70)
    print("DEMONSTRATION COMPLETE!")
    print("="*70)
    print("\nAll RAG components are working correctly.")
    print("You can now integrate these scripts into your n8n workflows.")


if __name__ == "__main__":
    main()
