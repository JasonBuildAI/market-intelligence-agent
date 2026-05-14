"""
ChromaDB Vector Service for competitor analysis agent system.

This module provides vector database operations using ChromaDB for storing and
searching competitor documents and analysis insights with semantic search capabilities.
"""

import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


@dataclass
class DocumentChunk:
    """Represents a chunk of a document with metadata."""
    content: str
    metadata: Dict[str, Any]
    chunk_index: int = 0


@dataclass
class SearchResult:
    """Represents a search result with content and similarity score."""
    id: str
    content: str
    metadata: Dict[str, Any]
    similarity_score: float


class ChromaDBService:
    """
    Service class for ChromaDB vector database operations.
    
    Provides functionality for:
    - Initializing ChromaDB client connections
    - Managing competitor_documents and analysis_insights collections
    - Document embedding and storage with chunking support
    - Semantic search with filtering capabilities
    """
    
    # Collection names
    COMPETITOR_DOCS_COLLECTION = "competitor_documents"
    ANALYSIS_INSIGHTS_COLLECTION = "analysis_insights"
    
    # Default embedding model
    DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Default chunk settings
    DEFAULT_CHUNK_SIZE = 512
    DEFAULT_CHUNK_OVERLAP = 50
    
    def __init__(
        self,
        chroma_host: Optional[str] = None,
        chroma_port: Optional[int] = None,
        chroma_path: Optional[str] = None,
        embedding_model: Optional[str] = None
    ):
        """
        Initialize ChromaDB service.
        
        Args:
            chroma_host: ChromaDB server host (for client/server mode)
            chroma_port: ChromaDB server port (for client/server mode)
            chroma_path: Local path for persistent storage (for local mode)
            embedding_model: Name of the sentence-transformers model to use
        """
        self.chroma_host = chroma_host or os.getenv("CHROMADB_HOST", "localhost")
        self.chroma_port = chroma_port or int(os.getenv("CHROMADB_PORT", "8000"))
        self.chroma_path = chroma_path or os.getenv("CHROMADB_PATH", "./chroma_db")
        self.embedding_model_name = embedding_model or os.getenv(
            "EMBEDDING_MODEL", 
            self.DEFAULT_EMBEDDING_MODEL
        )
        
        self._client: Optional[chromadb.Client] = None
        self._embedding_model: Optional[SentenceTransformer] = None
        self._competitor_docs_collection: Optional[chromadb.Collection] = None
        self._analysis_insights_collection: Optional[chromadb.Collection] = None
    
    def _get_client(self) -> chromadb.Client:
        """Get or create ChromaDB client."""
        if self._client is None:
            if self.chroma_host and self.chroma_host != "localhost":
                # Client/server mode
                self._client = chromadb.HttpClient(
                    host=self.chroma_host,
                    port=self.chroma_port,
                    settings=Settings(
                        anonymized_telemetry=False,
                        allow_reset=True
                    )
                )
            else:
                # Local persistent mode
                os.makedirs(self.chroma_path, exist_ok=True)
                self._client = chromadb.PersistentClient(
                    path=self.chroma_path,
                    settings=Settings(
                        anonymized_telemetry=False,
                        allow_reset=True
                    )
                )
        return self._client
    
    def _get_embedding_model(self) -> SentenceTransformer:
        """Get or load sentence transformer model."""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer(self.embedding_model_name)
        return self._embedding_model
    
    def _get_competitor_docs_collection(self) -> chromadb.Collection:
        """Get or create competitor_documents collection."""
        if self._competitor_docs_collection is None:
            client = self._get_client()
            self._competitor_docs_collection = client.get_or_create_collection(
                name=self.COMPETITOR_DOCS_COLLECTION,
                metadata={
                    "description": "存储竞品文档的向量数据，支持语义搜索",
                    "created_at": datetime.utcnow().isoformat(),
                    "hnsw:space": "cosine"
                }
            )
        return self._competitor_docs_collection
    
    def _get_analysis_insights_collection(self) -> chromadb.Collection:
        """Get or create analysis_insights collection."""
        if self._analysis_insights_collection is None:
            client = self._get_client()
            self._analysis_insights_collection = client.get_or_create_collection(
                name=self.ANALYSIS_INSIGHTS_COLLECTION,
                metadata={
                    "description": "存储分析洞察的向量数据，支持语义搜索",
                    "created_at": datetime.utcnow().isoformat(),
                    "hnsw:space": "cosine"
                }
            )
        return self._analysis_insights_collection
    
    def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        model = self._get_embedding_model()
        embedding = model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    def _chunk_text(
        self,
        text: str,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
    ) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Input text to chunk
            chunk_size: Maximum size of each chunk
            chunk_overlap: Number of characters to overlap between chunks
            
        Returns:
            List of text chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at a sentence or word boundary
            if end < len(text):
                # Look for sentence ending
                sentence_end = text.rfind('. ', start, end)
                if sentence_end != -1 and sentence_end > start + chunk_size // 2:
                    end = sentence_end + 1
                else:
                    # Look for word boundary
                    word_end = text.rfind(' ', start, end)
                    if word_end != -1:
                        end = word_end
            
            chunks.append(text[start:end].strip())
            start = end - chunk_overlap
        
        return chunks
    
    def store_document(
        self,
        task_id: str,
        competitor_name: str,
        document_type: str,
        content: str,
        source_url: Optional[str] = None,
        data_dimension: Optional[str] = None,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
    ) -> List[str]:
        """
        Store a document in the competitor_documents collection with chunking.
        
        Args:
            task_id: Task UUID
            competitor_name: Name of the competitor
            document_type: Type of document (e.g., 'product_page', 'news', 'review')
            content: Document content to store
            source_url: URL source of the document
            data_dimension: Data dimension category (e.g., 'product', 'pricing', 'market')
            chunk_size: Size of each chunk
            chunk_overlap: Overlap between chunks
            
        Returns:
            List of stored document chunk IDs
        """
        collection = self._get_competitor_docs_collection()
        collected_at = datetime.utcnow().isoformat()
        
        # Chunk the document
        chunks = self._chunk_text(content, chunk_size, chunk_overlap)
        
        doc_ids = []
        embeddings = []
        metadatas = []
        documents = []
        
        for idx, chunk in enumerate(chunks):
            doc_id = f"{task_id}_{competitor_name}_{document_type}_{uuid.uuid4().hex[:8]}"
            
            metadata = {
                "task_id": task_id,
                "competitor_name": competitor_name,
                "document_type": document_type,
                "source_url": source_url or "",
                "data_dimension": data_dimension or "",
                "collected_at": collected_at,
                "chunk_index": idx,
                "total_chunks": len(chunks)
            }
            
            embedding = self._generate_embedding(chunk)
            
            doc_ids.append(doc_id)
            embeddings.append(embedding)
            metadatas.append(metadata)
            documents.append(chunk)
        
        # Batch add to collection
        collection.add(
            ids=doc_ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents
        )
        
        return doc_ids
    
    def store_insight(
        self,
        task_id: str,
        insight_type: str,
        content: str,
        competitor_name: Optional[str] = None,
        confidence: float = 0.0
    ) -> str:
        """
        Store an analysis insight in the analysis_insights collection.
        
        Args:
            task_id: Task UUID
            insight_type: Type of insight (e.g., 'strength', 'weakness', 'opportunity', 'threat')
            content: Insight content to store
            competitor_name: Optional competitor name associated with the insight
            confidence: Confidence score (0.0 to 1.0)
            
        Returns:
            Stored insight ID
        """
        collection = self._get_analysis_insights_collection()
        
        insight_id = f"{task_id}_{insight_type}_{uuid.uuid4().hex[:8]}"
        created_at = datetime.utcnow().isoformat()
        
        metadata = {
            "task_id": task_id,
            "insight_type": insight_type,
            "competitor_name": competitor_name or "",
            "confidence": confidence,
            "created_at": created_at
        }
        
        embedding = self._generate_embedding(content)
        
        collection.add(
            ids=[insight_id],
            embeddings=[embedding],
            metadatas=[metadata],
            documents=[content]
        )
        
        return insight_id
    
    def search_documents(
        self,
        query: str,
        task_id: Optional[str] = None,
        competitor_name: Optional[str] = None,
        document_type: Optional[str] = None,
        data_dimension: Optional[str] = None,
        top_k: int = 10,
        similarity_threshold: float = 0.0
    ) -> List[SearchResult]:
        """
        Search competitor documents with semantic similarity and filters.
        
        Args:
            query: Search query text
            task_id: Filter by task ID
            competitor_name: Filter by competitor name
            document_type: Filter by document type
            data_dimension: Filter by data dimension
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score (0.0 to 1.0)
            
        Returns:
            List of search results with similarity scores
        """
        collection = self._get_competitor_docs_collection()
        
        # Build filter conditions
        where_conditions = {}
        if task_id:
            where_conditions["task_id"] = task_id
        if competitor_name:
            where_conditions["competitor_name"] = competitor_name
        if document_type:
            where_conditions["document_type"] = document_type
        if data_dimension:
            where_conditions["data_dimension"] = data_dimension
        
        # Generate query embedding
        query_embedding = self._generate_embedding(query)
        
        # Perform search
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_conditions if where_conditions else None,
            include=["metadatas", "documents", "distances"]
        )
        
        # Convert to SearchResult objects
        search_results = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                # Convert cosine distance to similarity score (1 - distance)
                distance = results["distances"][0][i]
                similarity = 1.0 - distance
                
                if similarity >= similarity_threshold:
                    search_results.append(SearchResult(
                        id=doc_id,
                        content=results["documents"][0][i],
                        metadata=results["metadatas"][0][i],
                        similarity_score=similarity
                    ))
        
        return search_results
    
    def search_insights(
        self,
        query: str,
        task_id: Optional[str] = None,
        insight_type: Optional[str] = None,
        competitor_name: Optional[str] = None,
        min_confidence: float = 0.0,
        top_k: int = 10,
        similarity_threshold: float = 0.0
    ) -> List[SearchResult]:
        """
        Search analysis insights with semantic similarity and filters.
        
        Args:
            query: Search query text
            task_id: Filter by task ID
            insight_type: Filter by insight type
            competitor_name: Filter by competitor name
            min_confidence: Minimum confidence score
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score (0.0 to 1.0)
            
        Returns:
            List of search results with similarity scores
        """
        collection = self._get_analysis_insights_collection()
        
        # Build filter conditions
        where_conditions = {}
        if task_id:
            where_conditions["task_id"] = task_id
        if insight_type:
            where_conditions["insight_type"] = insight_type
        if competitor_name:
            where_conditions["competitor_name"] = competitor_name
        if min_confidence > 0:
            where_conditions["confidence"] = {"$gte": min_confidence}
        
        # Generate query embedding
        query_embedding = self._generate_embedding(query)
        
        # Perform search
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_conditions if where_conditions else None,
            include=["metadatas", "documents", "distances"]
        )
        
        # Convert to SearchResult objects
        search_results = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                # Convert cosine distance to similarity score (1 - distance)
                distance = results["distances"][0][i]
                similarity = 1.0 - distance
                
                if similarity >= similarity_threshold:
                    search_results.append(SearchResult(
                        id=doc_id,
                        content=results["documents"][0][i],
                        metadata=results["metadatas"][0][i],
                        similarity_score=similarity
                    ))
        
        return search_results
    
    def delete_documents_by_task(self, task_id: str) -> int:
        """
        Delete all documents for a specific task.
        
        Args:
            task_id: Task UUID
            
        Returns:
            Number of documents deleted
        """
        collection = self._get_competitor_docs_collection()
        
        # Get all documents for the task
        results = collection.get(
            where={"task_id": task_id},
            include=[]
        )
        
        if results["ids"]:
            collection.delete(ids=results["ids"])
            return len(results["ids"])
        
        return 0
    
    def delete_insights_by_task(self, task_id: str) -> int:
        """
        Delete all insights for a specific task.
        
        Args:
            task_id: Task UUID
            
        Returns:
            Number of insights deleted
        """
        collection = self._get_analysis_insights_collection()
        
        # Get all insights for the task
        results = collection.get(
            where={"task_id": task_id},
            include=[]
        )
        
        if results["ids"]:
            collection.delete(ids=results["ids"])
            return len(results["ids"])
        
        return 0
    
    def get_document_stats(self, task_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get statistics about stored documents.
        
        Args:
            task_id: Optional task ID to filter stats
            
        Returns:
            Dictionary with document statistics
        """
        collection = self._get_competitor_docs_collection()
        
        if task_id:
            results = collection.get(
                where={"task_id": task_id},
                include=["metadatas"]
            )
            total_count = len(results["ids"])
            
            # Count by competitor
            competitor_counts = {}
            document_type_counts = {}
            
            for metadata in results["metadatas"]:
                competitor = metadata.get("competitor_name", "unknown")
                doc_type = metadata.get("document_type", "unknown")
                
                competitor_counts[competitor] = competitor_counts.get(competitor, 0) + 1
                document_type_counts[doc_type] = document_type_counts.get(doc_type, 0) + 1
            
            return {
                "total_documents": total_count,
                "by_competitor": competitor_counts,
                "by_document_type": document_type_counts,
                "task_id": task_id
            }
        else:
            # Get all stats
            count = collection.count()
            return {
                "total_documents": count,
                "task_id": None
            }
    
    def get_insight_stats(self, task_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get statistics about stored insights.
        
        Args:
            task_id: Optional task ID to filter stats
            
        Returns:
            Dictionary with insight statistics
        """
        collection = self._get_analysis_insights_collection()
        
        if task_id:
            results = collection.get(
                where={"task_id": task_id},
                include=["metadatas"]
            )
            total_count = len(results["ids"])
            
            # Count by insight type
            insight_type_counts = {}
            
            for metadata in results["metadatas"]:
                insight_type = metadata.get("insight_type", "unknown")
                insight_type_counts[insight_type] = insight_type_counts.get(insight_type, 0) + 1
            
            return {
                "total_insights": total_count,
                "by_insight_type": insight_type_counts,
                "task_id": task_id
            }
        else:
            count = collection.count()
            return {
                "total_insights": count,
                "task_id": None
            }


# Singleton instance for dependency injection
_vector_service_instance: Optional[ChromaDBService] = None


def get_vector_service() -> ChromaDBService:
    """
    Get or create the singleton ChromaDB service instance.
    
    Returns:
        ChromaDBService instance
    """
    global _vector_service_instance
    if _vector_service_instance is None:
        _vector_service_instance = ChromaDBService()
    return _vector_service_instance


def reset_vector_service():
    """Reset the singleton instance (useful for testing)."""
    global _vector_service_instance
    _vector_service_instance = None
