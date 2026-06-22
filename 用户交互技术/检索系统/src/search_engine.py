from typing import List, Optional
from PIL import Image
from dataclasses import dataclass
from .clip_encoder import CLIPEncoder
from .vector_store import VectorStore, SearchResult
from .config import Config

@dataclass
class ImageResult:
    image_path: str
    score: float
    fine_label: str
    coarse_label: str
    category: str

class SearchEngine:
    def __init__(self, encoder: CLIPEncoder = None, vector_store: VectorStore = None):
        self.encoder = encoder or CLIPEncoder()
        self.vector_store = vector_store or VectorStore()
    
    def search_by_text(self, query: str, top_k: int = None) -> List[ImageResult]:
        if not query or not query.strip():
            return []
        
        top_k = top_k or Config.DEFAULT_TOP_K
        top_k = min(top_k, Config.MAX_RESULTS)
        
        query_vector = self.encoder.encode_text(query.strip())
        results = self.vector_store.query(query_vector[0].tolist(), top_k)
        
        return self._convert_results(results)
    
    def search_by_image(self, image: Image.Image, top_k: int = None) -> List[ImageResult]:
        if image is None:
            return []
        
        top_k = top_k or Config.DEFAULT_TOP_K
        top_k = min(top_k, Config.MAX_RESULTS)
        
        query_vector = self.encoder.encode_image(image)
        results = self.vector_store.query(query_vector[0].tolist(), top_k)
        
        return self._convert_results(results)
    
    def _convert_results(self, results: List[SearchResult]) -> List[ImageResult]:
        image_results = []
        for r in results:
            full_path = Config.DATASET_PATH / r.metadata['path']
            image_results.append(ImageResult(
                image_path=str(full_path),
                score=r.score,
                fine_label=r.metadata.get('fine_label', 'Unknown'),
                coarse_label=r.metadata.get('coarse_label', 'Unknown'),
                category=r.metadata.get('category', 'Unknown')
            ))
        return image_results
