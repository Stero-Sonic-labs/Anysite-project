# RAG Scripts Collection (scripts23)

This folder contains mock/fake implementations of all major RAG (Retrieval Augmented Generation) algorithms and components.

## 📁 Scripts Overview

### 1. **embeddings_generator.py**
- Generates vector embeddings from text
- Supports batch processing
- Includes cosine similarity calculation
- Mock implementation using random normalized vectors

### 2. **vector_database.py**
- Vector storage and retrieval system
- Supports CRUD operations (Create, Read, Update, Delete)
- Cosine similarity search
- Persistence (save/load to JSON)
- Metadata filtering

### 3. **document_chunker.py**
- Splits documents into smaller chunks
- Multiple chunking strategies:
  - Character-based chunking
  - Sentence-based chunking
  - Paragraph-based chunking
- Configurable chunk size and overlap
- Metadata attachment to chunks

### 4. **rag_retriever.py**
- Retrieves relevant documents for queries
- Multiple retrieval strategies:
  - Semantic search
  - Hybrid search (semantic + keyword)
  - Reranking
  - Metadata filtering
- Score thresholding

### 5. **prompt_builder.py**
- Constructs prompts for LLMs
- Various prompt templates:
  - Basic RAG prompts
  - Conversational prompts with history
  - Citation-based prompts
  - Multi-query generation
  - Summarization prompts

### 6. **rag_pipeline.py**
- Complete end-to-end RAG orchestrator
- Integrates all components
- Document indexing
- Query processing
- Batch operations
- Export/import functionality

### 7. **semantic_search.py**
- Advanced semantic search engine
- Multi-query fusion (RRF - Reciprocal Rank Fusion)
- Query expansion
- Similar document finding
- Result clustering

### 8. **context_compressor.py**
- Optimizes retrieved context for LLM input
- Token limit management
- Multiple compression strategies:
  - Relevance-based compression
  - Sentence extraction
  - Summarization
  - Deduplication
- Context reordering (lost-in-middle mitigation)

## 🚀 Usage Example

```python
# Initialize components
from embeddings_generator import EmbeddingsGenerator
from vector_database import VectorDatabase
from document_chunker import DocumentChunker
from rag_retriever import RAGRetriever
from prompt_builder import PromptBuilder
from rag_pipeline import RAGPipeline

# Setup
embeddings_gen = EmbeddingsGenerator(model_name="text-embedding-ada-002", dimension=1536)
vector_db = VectorDatabase(dimension=1536)
retriever = RAGRetriever(vector_db, embeddings_gen)
prompt_builder = PromptBuilder()

# Create pipeline
pipeline = RAGPipeline(vector_db, embeddings_gen, retriever, prompt_builder)

# Index documents
documents = [
    {
        'id': 'doc1',
        'text': 'Your document text here',
        'metadata': {'source': 'file.txt', 'category': 'tech'}
    }
]
stats = pipeline.index_documents(documents)
print(f"Indexed {stats['indexed']} documents")

# Query
result = pipeline.query("What is this about?", top_k=5)
print(result['prompt'])

# Get answer from LLM (not included - use your preferred LLM API)
# answer = llm.generate(result['prompt'])
```

## 🔧 Key Features

### Embeddings
- Vector generation from text
- Batch processing support
- Similarity calculations

### Vector Database
- Fast similarity search
- Metadata filtering
- Persistence layer
- Scalable storage

### Document Processing
- Smart chunking strategies
- Overlap management
- Metadata preservation

### Retrieval
- Multiple search methods
- Reranking capabilities
- Hybrid search (semantic + keyword)
- Score-based filtering

### Prompt Engineering
- Template-based generation
- Conversational context
- Citation support
- Multi-query variations

### Context Optimization
- Token limit management
- Relevance-based compression
- Deduplication
- Strategic reordering

## 📊 RAG Pipeline Flow

```
1. Document Ingestion
   ↓
2. Chunking (document_chunker.py)
   ↓
3. Embedding Generation (embeddings_generator.py)
   ↓
4. Vector Storage (vector_database.py)
   ↓
5. User Query
   ↓
6. Query Embedding
   ↓
7. Similarity Search (rag_retriever.py / semantic_search.py)
   ↓
8. Context Compression (context_compressor.py)
   ↓
9. Prompt Construction (prompt_builder.py)
   ↓
10. LLM Generation (external)
```

## ⚠️ Important Notes

- These are **MOCK/FAKE** implementations for demonstration and n8n workflow purposes
- Embeddings use random vectors instead of real model outputs
- For production use, replace with actual implementations:
  - Use OpenAI, Cohere, or HuggingFace for real embeddings
  - Use Pinecone, Weaviate, Qdrant, or ChromaDB for vector databases
  - Use actual LLMs for summarization and reranking

## 🔗 Integration with n8n

These scripts can be called from n8n workflows using:
- Execute Command node
- Python Function node
- HTTP Request node (if wrapped in API)

Example n8n workflow:
1. Trigger: New document uploaded
2. Python: Run document_chunker.py
3. Python: Run embeddings_generator.py
4. Python: Run vector_database.py (insert)
5. Store: Save to database

Query workflow:
1. Trigger: User question received
2. Python: Run rag_pipeline.py query
3. HTTP: Send prompt to LLM API
4. Return: Send response to user

## 📝 License

Mock implementation for educational and development purposes.
