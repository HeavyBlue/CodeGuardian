"""
CodeGuardian - ChromaDB Vector Database Module
Persistent ChromaDB connection, data insertion, and semantic search operations.
"""

from typing import List, Dict, Optional
from pathlib import Path
import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions
from core.ingestor import CodeChunk
from config import settings

try:
    from langchain_ollama import OllamaEmbeddings
except ImportError:
    from langchain_community.embeddings import OllamaEmbeddings


class VectorStore:
    """ChromaDB-based vector database manager."""
    
    def __init__(self):
        """Initializes ChromaDB client and collection."""
        self.client = None
        self.collection = None
        self.embedding_function = None
        self._initialize_db()
    
    def _initialize_db(self):
        """Initializes ChromaDB database."""
        # Create persistent directory
        settings.chroma_persist_directory.mkdir(parents=True, exist_ok=True)
        
        # Create ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_directory),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Ollama embedding function
        try:
            # Use new langchain-ollama package
            try:
                from langchain_ollama import OllamaEmbeddings as NewOllamaEmbeddings
                ollama_embeddings = NewOllamaEmbeddings(
                    base_url=settings.ollama_base_url,
                    model=settings.ollama_embedding_model
                )
            except ImportError:
                from langchain_community.embeddings import OllamaEmbeddings
                ollama_embeddings = OllamaEmbeddings(
                    base_url=settings.ollama_base_url,
                    model=settings.ollama_embedding_model
                )
            
            # Wrapper embedding function for ChromaDB
            from chromadb.api.types import EmbeddingFunction as ChromaEmbeddingFunction
            
            class OllamaEmbeddingFunction(ChromaEmbeddingFunction):
                def __init__(self, embeddings):
                    self._embeddings = embeddings
                
                def __call__(self, input: List[str]) -> List[List[float]]:
                    """Embed texts with Ollama."""
                    embeddings = []
                    for text in input:
                        emb = self._embeddings.embed_query(text)
                        embeddings.append(emb)
                    return embeddings
            
            self.embedding_function = OllamaEmbeddingFunction(ollama_embeddings)
            print(f"OK: Ollama embedding ({settings.ollama_embedding_model}) loaded")
            
        except Exception as e:
            print(f"WARNING: Ollama embedding error, using default embedding: {e}")
            # Fallback: ChromaDB default embedding
            self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            embedding_function=self.embedding_function,
            metadata={"description": "CodeGuardian code analysis collection"}
        )
        print(f"OK: Collection ready: {settings.chroma_collection_name}")
    
    def add_chunks(self, chunks: List[CodeChunk], batch_size: int = 100):
        """
        Adds code chunks to vector database.
        
        Args:
            chunks: List of CodeChunks to add
            batch_size: Batch size (for large files)
        """
        if not chunks:
            return
        
        total_chunks = len(chunks)
        print(f"[ADD] Adding {total_chunks} chunks to vector database...")
        
        # Add in batches
        for i in range(0, total_chunks, batch_size):
            batch = chunks[i:i + batch_size]
            
            documents = []
            metadatas = []
            ids = []
            
            for idx, chunk in enumerate(batch):
                # Document: code content
                documents.append(chunk.content)
                
                # Metadata
                metadatas.append({
                    'file_path': chunk.file_path,
                    'chunk_type': chunk.chunk_type,
                    'name': chunk.name,
                    'start_line': chunk.start_line,
                    'end_line': chunk.end_line,
                    'language': chunk.language,
                    **chunk.metadata
                })
                
                # Unique ID: file_path:start_line:end_line
                chunk_id = f"{chunk.file_path}:{chunk.start_line}:{chunk.end_line}"
                ids.append(chunk_id)
            
            try:
                self.collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids
                )
                print(f"  OK: Batch {i // batch_size + 1}/{(total_chunks + batch_size - 1) // batch_size} added")
            except Exception as e:
                print(f"  ERROR: Error adding batch: {e}")
    
    def search(
        self, 
        query: str, 
        n_results: int = None,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Performs semantic search.
        
        Args:
            query: Search query
            n_results: Number of results to return (default: from config)
            filter_dict: ChromaDB metadata filter
            
        Returns:
            List of search results
        """
        if n_results is None:
            n_results = settings.retrieval_k
        
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=filter_dict
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    formatted_results.append({
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results.get('distances') else None
                    })
            
            return formatted_results
        
        except Exception as e:
            print(f"WARNING: Search error: {e}")
            return []
    
    def get_by_file(self, file_path: str) -> List[Dict]:
        """
        Gets all chunks belonging to a specific file.
        
        Args:
            file_path: File path
            
        Returns:
            Chunk list
        """
        try:
            results = self.collection.get(
                where={"file_path": file_path}
            )
            
            formatted_results = []
            if results['documents']:
                for i in range(len(results['documents'])):
                    formatted_results.append({
                        'id': results['ids'][i],
                        'content': results['documents'][i],
                        'metadata': results['metadatas'][i] if results['metadatas'] else {}
                    })
            
            return formatted_results
        
        except Exception as e:
            print(f"WARNING: Error getting file chunks: {e}")
            return []
    
    def delete_by_file(self, file_path: str):
        """
        Deletes all chunks belonging to a specific file.
        
        Args:
            file_path: File path to delete
        """
        try:
            # First get IDs belonging to file
            results = self.collection.get(
                where={"file_path": file_path}
            )
            
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                print(f"[DELETE] {len(results['ids'])} chunks deleted: {file_path}")
        
        except Exception as e:
            print(f"ERROR: Deletion error: {e}")
    
    def clear_all(self):
        """Clears entire collection."""
        try:
            self.client.delete_collection(name=settings.chroma_collection_name)
            print(f"[DELETE] Collection deleted: {settings.chroma_collection_name}")
            
            # Recreate
            self.collection = self.client.create_collection(
                name=settings.chroma_collection_name,
                embedding_function=self.embedding_function,
                metadata={"description": "CodeGuardian code analysis collection"}
            )
            print(f"OK: New collection created: {settings.chroma_collection_name}")
        
        except Exception as e:
            print(f"ERROR: Cleanup error: {e}")
    
    def get_collection_stats(self) -> Dict:
        """
        Returns collection statistics.
        
        Returns:
            Statistics information
        """
        try:
            count = self.collection.count()
            
            return {
                'total_chunks': count,
                'collection_name': settings.chroma_collection_name,
                'persist_directory': str(settings.chroma_persist_directory)
            }
        except Exception as e:
            print(f"ERROR: Statistics error: {e}")
            return {'error': str(e)}
