from upstash_vector import Index
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from .config import Config
import hashlib

@dataclass
class VectorData:
    id: str
    vector: List[float]
    metadata: Dict[str, Any]

@dataclass
class SearchResult:
    id: str
    score: float
    metadata: Dict[str, Any]

class VectorStore:
    def __init__(self, url: str = None, token: str = None):
        self.url = url or Config.UPSTASH_VECTOR_URL
        self.token = token or Config.UPSTASH_VECTOR_TOKEN
        Config.validate()
        self.index = Index(url=self.url, token=self.token)
        print('Connected to Upstash Vector')
    
    @staticmethod
    def generate_id(path: str) -> str:
        return hashlib.md5(path.encode()).hexdigest()
    
    def upsert_vectors(self, vectors: List[VectorData]) -> List[str]:
        from upstash_vector import Vector
        upstash_vectors = [
            Vector(
                id=v.id,
                vector=v.vector,
                metadata=v.metadata
            )
            for v in vectors
        ]
        result = self.index.upsert(vectors=upstash_vectors)
        return result
    
    def query(self, query_vector: List[float], top_k: int = 5) -> List[SearchResult]:
        results = self.index.query(
            vector=query_vector,
            top_k=top_k,
            include_metadata=True
        )
        return [
            SearchResult(
                id=r.id,
                score=r.score,
                metadata=r.metadata
            )
            for r in results
        ]
    
    def delete(self, ids: List[str]) -> bool:
        self.index.delete(ids=ids)
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        return self.index.info()
