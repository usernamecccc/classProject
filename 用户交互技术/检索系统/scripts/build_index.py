import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import Config
from src.clip_encoder import CLIPEncoder
from src.vector_store import VectorStore
from src.data_processor import DataProcessor

def main():
    print('=' * 60)
    print('Building Vector Index for Grocery Image Retrieval System')
    print('=' * 60)
    
    print(f'\nConfiguration:')
    print(f'  Dataset Path: {Config.DATASET_PATH}')
    print(f'  CLIP Model: {Config.CLIP_MODEL_NAME}')
    print(f'  Device: {Config.DEVICE}')
    print(f'  Batch Size: {Config.BATCH_SIZE}')
    
    encoder = CLIPEncoder()
    vector_store = VectorStore()
    data_processor = DataProcessor()
    
    for split in ['train', 'val', 'test']:
        print(f'\n{"=" * 60}')
        print(f'Processing {split} split')
        print('=' * 60)
        data_processor.build_index(encoder, vector_store, split)
    
    print('\n' + '=' * 60)
    print('Index building completed!')
    print('=' * 60)
    
    stats = vector_store.get_stats()
    print(f'\nFinal Statistics:')
    print(f'  Total Vectors: {stats.vector_count}')
    print(f'  Index Size: {stats.pending_vector_count} pending')

if __name__ == '__main__':
    main()
