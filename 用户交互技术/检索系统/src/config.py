import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    UPSTASH_VECTOR_URL: str = os.getenv('UPSTASH_VECTOR_URL', '')
    UPSTASH_VECTOR_TOKEN: str = os.getenv('UPSTASH_VECTOR_TOKEN', '')
    CLIP_MODEL_NAME: str = os.getenv('CLIP_MODEL_NAME', 'openai/clip-vit-base-patch32')
    DATASET_PATH: Path = Path(os.getenv('DATASET_PATH', './GroceryStoreDataset/dataset'))
    MAX_RESULTS: int = int(os.getenv('MAX_RESULTS', '20'))
    DEFAULT_TOP_K: int = int(os.getenv('DEFAULT_TOP_K', '5'))
    DEVICE: str = os.getenv('DEVICE', 'cpu')
    
    CLIP_VECTOR_DIM: int = 512
    BATCH_SIZE: int = 16
    
    @classmethod
    def validate(cls) -> bool:
        if not cls.UPSTASH_VECTOR_URL or not cls.UPSTASH_VECTOR_TOKEN:
            raise ValueError('UPSTASH_VECTOR_URL and UPSTASH_VECTOR_TOKEN must be set in .env file')
        return True
