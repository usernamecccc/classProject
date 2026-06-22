from pathlib import Path
from typing import List, Tuple, Dict, Any
from PIL import Image
import pandas as pd
from tqdm import tqdm
from .config import Config
from .clip_encoder import CLIPEncoder
from .vector_store import VectorStore, VectorData

class DataProcessor:
    def __init__(self, dataset_path: Path = None):
        self.dataset_path = dataset_path or Config.DATASET_PATH
        self.classes_df = None
        self._load_classes()
    
    def _load_classes(self):
        classes_file = self.dataset_path / 'classes.csv'
        if classes_file.exists():
            self.classes_df = pd.read_csv(classes_file, sep=',')
            print(f'Loaded {len(self.classes_df)} classes from classes.csv')
        else:
            print(f'Warning: classes.csv not found at {classes_file}')
    
    def get_image_paths(self, split: str = 'train') -> List[Tuple[str, Dict[str, Any]]]:
        images = []
        split_path = self.dataset_path / split
        
        if not split_path.exists():
            print(f'Warning: Split path {split_path} does not exist')
            return images
        
        for category_dir in split_path.iterdir():
            if not category_dir.is_dir():
                continue
            
            category = category_dir.name
            
            for coarse_dir in category_dir.iterdir():
                if not coarse_dir.is_dir():
                    continue
                
                coarse_label = coarse_dir.name
                
                for item in coarse_dir.iterdir():
                    if item.is_dir():
                        fine_label = item.name
                        
                        for img_file in item.iterdir():
                            if img_file.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                                metadata = {
                                    'path': str(img_file.relative_to(self.dataset_path)),
                                    'fine_label': fine_label,
                                    'coarse_label': coarse_label,
                                    'category': category
                                }
                                images.append((str(img_file), metadata))
                    elif item.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                        metadata = {
                            'path': str(item.relative_to(self.dataset_path)),
                            'fine_label': coarse_label,
                            'coarse_label': coarse_label,
                            'category': category
                        }
                        images.append((str(item), metadata))
        
        print(f'Found {len(images)} images in {split} split')
        return images
    
    def build_index(
        self,
        encoder: CLIPEncoder,
        vector_store: VectorStore,
        split: str = 'train',
        batch_size: int = None
    ):
        batch_size = batch_size or Config.BATCH_SIZE
        images = self.get_image_paths(split)
        
        if not images:
            print('No images found to index')
            return
        
        print(f'Building index for {len(images)} images with batch size {batch_size}')
        
        for i in tqdm(range(0, len(images), batch_size), desc='Encoding images'):
            batch = images[i:i + batch_size]
            batch_paths = [item[0] for item in batch]
            batch_metadata = [item[1] for item in batch]
            
            try:
                pil_images = []
                valid_items = []
                for path, metadata in zip(batch_paths, batch_metadata):
                    try:
                        img = Image.open(path).convert('RGB')
                        pil_images.append(img)
                        valid_items.append((path, metadata))
                    except Exception as e:
                        print(f'Error loading image {path}: {e}')
                        continue
                
                if not pil_images:
                    continue
                
                vectors = encoder.encode_image(pil_images)
                
                vector_data_list = []
                for (path, metadata), vector in zip(valid_items, vectors):
                    vector_id = VectorStore.generate_id(path)
                    vector_data_list.append(VectorData(
                        id=vector_id,
                        vector=vector.tolist(),
                        metadata=metadata
                    ))
                
                vector_store.upsert_vectors(vector_data_list)
                
            except Exception as e:
                print(f'Error processing batch {i}: {e}')
                continue
        
        stats = vector_store.get_stats()
        print(f'Index built successfully. Total vectors: {stats.vector_count}')
