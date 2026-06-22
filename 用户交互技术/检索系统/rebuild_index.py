import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.clip_encoder import CLIPEncoder
from src.vector_store import VectorStore
from src.data_processor import DataProcessor

def rebuild_index():
    print('=' * 60)
    print('Rebuilding Vector Index')
    print('=' * 60)
    
    encoder = CLIPEncoder()
    vector_store = VectorStore()
    data_processor = DataProcessor()
    
    print('\n1. Getting database statistics:')
    stats = vector_store.get_stats()
    print(f'   Current vectors: {stats.vector_count}')
    
    print('\n2. Checking dataset path:')
    print(f'   Dataset path: {Config.DATASET_PATH}')
    print(f'   Exists: {Config.DATASET_PATH.exists()}')
    
    print('\n3. Counting images to index:')
    for split in ['train', 'test']:
        images = data_processor.get_image_paths(split)
        print(f'   {split}: {len(images)} images')
    
    print('\n4. Building index for train split:')
    data_processor.build_index(encoder, vector_store, 'train')
    
    print('\n5. Building index for test split:')
    data_processor.build_index(encoder, vector_store, 'test')
    
    print('\n6. Final statistics:')
    stats = vector_store.get_stats()
    print(f'   Total vectors: {stats.vector_count}')

if __name__ == '__main__':
    rebuild_index()
