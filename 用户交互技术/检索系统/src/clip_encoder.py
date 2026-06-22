import os
os.environ['HF_ENDPOINT'] = os.environ.get('HF_ENDPOINT', 'https://hf-mirror.com')

import torch
from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import numpy as np
from typing import Union, List
from .config import Config

class CLIPEncoder:
    def __init__(self, model_name: str = None, device: str = None):
        self.model_name = model_name or Config.CLIP_MODEL_NAME
        self.device = device or Config.DEVICE
        self.model = None
        self.processor = None
        self._load_model()
    
    def _load_model(self):
        print(f'Loading CLIP model: {self.model_name} on {self.device}')
        self.processor = CLIPProcessor.from_pretrained(self.model_name)
        self.model = CLIPModel.from_pretrained(self.model_name)
        self.model.to(self.device)
        self.model.eval()
        print('CLIP model loaded successfully')
    
    def encode_text(self, text: Union[str, List[str]]) -> np.ndarray:
        if isinstance(text, str):
            text = [text]
        
        with torch.no_grad():
            inputs = self.processor(text=text, return_tensors='pt', padding=True)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            outputs = self.model.get_text_features(**inputs)
            if hasattr(outputs, 'pooler_output'):
                text_features = outputs.pooler_output
            else:
                text_features = outputs
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
            return text_features.cpu().numpy()
    
    def encode_image(self, image: Union[Image.Image, List[Image.Image]]) -> np.ndarray:
        if isinstance(image, Image.Image):
            image = [image]
        
        with torch.no_grad():
            inputs = self.processor(images=image, return_tensors='pt', padding=True)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            outputs = self.model.get_image_features(**inputs)
            if hasattr(outputs, 'pooler_output'):
                image_features = outputs.pooler_output
            else:
                image_features = outputs
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            return image_features.cpu().numpy()
    
    def get_vector_dim(self) -> int:
        return Config.CLIP_VECTOR_DIM
