import logging
import uuid
from typing import List, Dict, Any, Optional
import json

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self, persist_directory: str = "./backend/data/chromadb"):
        self.persist_directory = persist_directory
        self.client = None
        self.collection = None
        self.fallback_storage = {}  # In-memory fallback
        
        self._initialize()
    
    def _initialize(self):
        """Initialize ChromaDB client and collection"""
        if CHROMADB_AVAILABLE:
            try:
                self.client = chromadb.PersistentClient(
                    path=self.persist_directory,
                    settings=Settings(anonymized_telemetry=False)
                )
                self.collection = self.client.get_or_create_collection(
                    name="shadow_profiles",
                    metadata={"description": "ShadowProfile harvested data"}
                )
                logger.info("ChromaDB initialized successfully")
                return
            except Exception as e:
                logger.warning(f"ChromaDB initialization failed: {e}")
        
        logger.info("Using in-memory fallback storage")
        self.client = None
        self.collection = None
    
    def store_harvest_data(self, harvest_result: "HarvestResult") -> str:
        """Store harvested data in vector store"""
        doc_id = str(uuid.uuid4())
        
        # Prepare text chunks for storage
        text_chunks = self._chunk_text(harvest_result.raw_text)
        
        # Prepare metadata
        metadata = {
            'url': harvest_result.url,
            'platform': harvest_result.platform,
            'scraped_at': harvest_result.scraped_at,
            'post_frequency': harvest_result.post_frequency,
            'vocabulary_density': harvest_result.vocabulary_density,
            'technical_terms': json.dumps(harvest_result.technical_terms),
            'software_mentioned': json.dumps(harvest_result.software_mentioned),
            'links_count': len(harvest_result.links_found)
        }
        
        if self.collection:
            try:
                # Store in ChromaDB
                documents = []
                metadatas = []
                ids = []
                
                for i, chunk in enumerate(text_chunks):
                    chunk_id = f"{doc_id}_{i}"
                    chunk_metadata = metadata.copy()
                    chunk_metadata['chunk_index'] = i
                    chunk_metadata['chunk_id'] = chunk_id
                    
                    documents.append(chunk)
                    metadatas.append(chunk_metadata)
                    ids.append(chunk_id)
                
                self.collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids
                )
                
                logger.info(f"Stored {len(text_chunks)} chunks for {harvest_result.url}")
                return doc_id
                
            except Exception as e:
                logger.error(f"ChromaDB storage failed: {e}")
        
        # Fallback to in-memory storage
        self.fallback_storage[doc_id] = {
            'harvest_result': harvest_result,
            'chunks': text_chunks,
            'metadata': metadata
        }
        
        logger.info(f"Stored in fallback storage for {harvest_result.url}")
        return doc_id
    
    def _chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at word boundary
            if end < len(text):
                last_space = chunk.rfind(' ')
                if last_space > start + chunk_size // 2:
                    chunk = chunk[:last_space]
                    end = start + last_space
            
            chunks.append(chunk.strip())
            start = max(end - overlap, start + 1)  # Ensure progress
        
        return chunks
    
    def search_similar(self, query: str, limit: int = 5, url_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search for similar content"""
        results = []
        
        if self.collection:
            try:
                # Build where clause for filtering
                where_clause = {}
                if url_filter:
                    where_clause['url'] = url_filter
                
                search_results = self.collection.query(
                    query_texts=[query],
                    n_results=limit,
                    where=where_clause if where_clause else None
                )
                
                for i in range(len(search_results['documents'][0])):
                    results.append({
                        'id': search_results['ids'][0][i],
                        'document': search_results['documents'][0][i],
                        'metadata': search_results['metadatas'][0][i],
                        'distance': search_results['distances'][0][i]
                    })
                
                return results
                
            except Exception as e:
                logger.error(f"ChromaDB search failed: {e}")
        
        # Fallback to simple text search in memory
        query_lower = query.lower()
        for doc_id, data in self.fallback_storage.items():
            if url_filter and data['metadata']['url'] != url_filter:
                continue
                
            for i, chunk in enumerate(data['chunks']):
                if query_lower in chunk.lower():
                    results.append({
                        'id': f"{doc_id}_{i}",
                        'document': chunk,
                        'metadata': data['metadata'],
                        'distance': 0.5  # Dummy distance
                    })
                    
                    if len(results) >= limit:
                        break
            
            if len(results) >= limit:
                break
        
        return results
    
    def get_all_urls(self) -> List[str]:
        """Get all unique URLs in storage"""
        urls = set()
        
        if self.collection:
            try:
                results = self.collection.get()
                for metadata in results['metadatas']:
                    urls.add(metadata.get('url', ''))
                return list(urls)
            except Exception as e:
                logger.error(f"ChromaDB query failed: {e}")
        
        # Fallback
        for data in self.fallback_storage.values():
            urls.add(data['metadata']['url'])
        
        return list(urls)
    
    def delete_by_url(self, url: str) -> bool:
        """Delete all data for a specific URL"""
        if self.collection:
            try:
                self.collection.delete(where={"url": url})
                logger.info(f"Deleted ChromaDB data for {url}")
                return True
            except Exception as e:
                logger.error(f"ChromaDB deletion failed: {e}")
        
        # Fallback deletion
        to_delete = []
        for doc_id, data in self.fallback_storage.items():
            if data['metadata']['url'] == url:
                to_delete.append(doc_id)
        
        for doc_id in to_delete:
            del self.fallback_storage[doc_id]
        
        if to_delete:
            logger.info(f"Deleted fallback data for {url}")
            return True
        
        return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        stats = {
            'storage_type': 'chromadb' if self.collection else 'fallback',
            'total_documents': 0,
            'total_chunks': 0,
            'unique_urls': 0
        }
        
        if self.collection:
            try:
                results = self.collection.get()
                stats['total_chunks'] = len(results['ids'])
                urls = set(metadata.get('url', '') for metadata in results['metadatas'])
                stats['unique_urls'] = len(urls)
            except Exception as e:
                logger.error(f"ChromaDB stats failed: {e}")
        else:
            stats['total_documents'] = len(self.fallback_storage)
            stats['total_chunks'] = sum(len(data['chunks']) for data in self.fallback_storage.values())
            stats['unique_urls'] = len(set(data['metadata']['url'] for data in self.fallback_storage.values()))
        
        return stats