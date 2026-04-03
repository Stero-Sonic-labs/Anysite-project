"""
=============================================================================
PROMPT BUILDER SCRIPT
=============================================================================
Purpose: Constructs prompts that combine retrieved context with user queries
Use Case: Final step before sending to LLM - formats context + question
Key Feature: Multiple prompt templates for different use cases
=============================================================================

WHAT IS PROMPT ENGINEERING IN RAG:
- Takes retrieved documents (context)
- Takes user's question
- Combines them into a well-formatted prompt
- Sends to LLM for answer generation

PROMPT STRUCTURE:
1. System Prompt: Instructions for the AI
2. Context: Retrieved relevant documents
3. Question: User's actual question
4. Instructions: How to use context

WHY PROMPT MATTERS:
- Good prompts = better answers
- Clear structure helps LLM understand task
- Proper formatting reduces hallucinations
- Citations improve trustworthiness
=============================================================================
"""

from typing import List, Dict, Any


class PromptBuilder:
    """
    Builds prompts for RAG applications
    
    WHAT IT DOES:
    - Combines retrieved context with user query
    - Formats everything for LLM consumption
    - Handles token limits and truncation
    - Supports multiple prompt templates
    
    PROMPT TYPES:
    1. Basic RAG: Simple context + question
    2. Conversational: Includes chat history
    3. Citation-based: Encourages source references
    4. Multi-query: Generates query variations
    """
    
    def __init__(self, system_prompt: str = None):
        """
        Initialize prompt builder with system instructions
        
        Args:
            system_prompt: Instructions for the AI assistant
                          Defines behavior and constraints
        
        DEFAULT SYSTEM PROMPT:
        - Be helpful and accurate
        - Use provided context
        - Admit when context doesn't have answer
        
        CUSTOM EXAMPLE:
            custom_prompt = "You are a Python expert. Answer using only the context."
            builder = PromptBuilder(system_prompt=custom_prompt)
        """
        self.system_prompt = system_prompt or """You are a helpful AI assistant. 
Use the provided context to answer the user's question accurately.
If the context doesn't contain relevant information, say so."""
    
    def build_rag_prompt(self, query: str, context_docs: List[Dict[str, Any]], 
                        max_context_length: int = 2000) -> str:
        """
        Build a RAG prompt with context (MOST COMMON USE CASE)
        
        PROMPT STRUCTURE:
        ┌─────────────────────────┐
        │ System Prompt           │ ← Instructions for AI
        ├─────────────────────────┤
        │ Context:                │
        │ [Document 1]            │ ← Retrieved documents
        │ [Document 2]            │
        │ [Document 3]            │
        ├─────────────────────────┤
        │ Question: <user query>  │ ← User's question
        ├─────────────────────────┤
        │ Answer:                 │ ← LLM generates here
        └─────────────────────────┘
        
        Args:
            query: User's question (e.g., "What is Python?")
            context_docs: Retrieved documents from vector DB
                         Each doc has: id, score, metadata (with text)
            max_context_length: Max characters for context (default: 2000)
                               Prevents exceeding token limits
        
        Returns:
            Formatted prompt string ready for LLM
        
        EXAMPLE:
            prompt = builder.build_rag_prompt(
                query="What is Python?",
                context_docs=retrieved_docs,
                max_context_length=1500
            )
            # Send prompt to OpenAI, Claude, etc.
        """
        # Extract and format context
        context_parts = []
        current_length = 0
        
        for idx, doc in enumerate(context_docs):
            text = doc.get('metadata', {}).get('text', '')
            source = doc.get('metadata', {}).get('source', 'Unknown')
            
            context_entry = f"[Document {idx + 1}] (Source: {source})\n{text}\n"
            
            if current_length + len(context_entry) > max_context_length:
                break
            
            context_parts.append(context_entry)
            current_length += len(context_entry)
        
        context = "\n".join(context_parts)
        
        # Build final prompt
        prompt = f"""{self.system_prompt}

Context:
{context}

Question: {query}

Answer:"""
        
        return prompt
    
    def build_conversational_rag_prompt(self, query: str, context_docs: List[Dict[str, Any]], 
                                       chat_history: List[Dict[str, str]] = None) -> str:
        """
        Build a conversational RAG prompt with chat history
        
        Args:
            query: Current user query
            context_docs: Retrieved context documents
            chat_history: Previous conversation turns
            
        Returns:
            Formatted prompt with history
        """
        # Format chat history
        history_text = ""
        if chat_history:
            for turn in chat_history[-5:]:  # Last 5 turns
                role = turn.get('role', 'user')
                content = turn.get('content', '')
                history_text += f"{role.capitalize()}: {content}\n"
        
        # Get context
        context_parts = []
        for idx, doc in enumerate(context_docs):
            text = doc.get('metadata', {}).get('text', '')
            context_parts.append(f"[{idx + 1}] {text}")
        
        context = "\n".join(context_parts)
        
        # Build prompt
        prompt = f"""{self.system_prompt}

Relevant Context:
{context}

Previous Conversation:
{history_text}

Current Question: {query}

Answer:"""
        
        return prompt
    
    def build_multi_query_prompt(self, original_query: str) -> str:
        """
        Build a prompt to generate multiple query variations
        
        Args:
            original_query: Original user query
            
        Returns:
            Prompt for generating query variations
        """
        prompt = f"""Generate 3 different variations of the following question to improve retrieval:

Original Question: {original_query}

Generate 3 alternative phrasings that capture the same intent:
1."""
        
        return prompt
    
    def build_summarization_prompt(self, documents: List[str]) -> str:
        """
        Build a prompt for summarizing retrieved documents
        
        Args:
            documents: List of document texts
            
        Returns:
            Summarization prompt
        """
        combined_text = "\n\n---\n\n".join(documents)
        
        prompt = f"""Summarize the following documents into a concise overview:

{combined_text}

Summary:"""
        
        return prompt
    
    def build_citation_prompt(self, query: str, context_docs: List[Dict[str, Any]]) -> str:
        """
        Build a prompt that encourages citations
        
        Args:
            query: User query
            context_docs: Retrieved context documents
            
        Returns:
            Prompt with citation instructions
        """
        # Number the documents
        context_parts = []
        for idx, doc in enumerate(context_docs):
            text = doc.get('metadata', {}).get('text', '')
            source = doc.get('metadata', {}).get('source', 'Unknown')
            context_parts.append(f"[{idx + 1}] {text} (Source: {source})")
        
        context = "\n\n".join(context_parts)
        
        prompt = f"""{self.system_prompt}

Context Documents:
{context}

Question: {query}

Instructions: Answer the question using the provided context. 
Cite your sources by referencing the document numbers [1], [2], etc.

Answer:"""
        
        return prompt


def main():
    # Example usage
    builder = PromptBuilder()
    
    # Mock context documents
    context_docs = [
        {
            'id': 'doc1',
            'score': 0.95,
            'metadata': {
                'text': 'Python is a high-level programming language known for its simplicity.',
                'source': 'Python Documentation'
            }
        },
        {
            'id': 'doc2',
            'score': 0.87,
            'metadata': {
                'text': 'Python was created by Guido van Rossum and released in 1991.',
                'source': 'Wikipedia'
            }
        }
    ]
    
    query = "What is Python?"
    
    # Build RAG prompt
    rag_prompt = builder.build_rag_prompt(query, context_docs)
    print("RAG Prompt:")
    print(rag_prompt)
    print("\n" + "="*50 + "\n")
    
    # Build citation prompt
    citation_prompt = builder.build_citation_prompt(query, context_docs)
    print("Citation Prompt:")
    print(citation_prompt)


if __name__ == "__main__":
    main()
