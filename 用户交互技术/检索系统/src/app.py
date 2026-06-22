import gradio as gr
from typing import List, Optional, Tuple, Dict
from PIL import Image
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
import zipfile
import io

from .config import Config
from .search_engine import SearchEngine, ImageResult

CUSTOM_CSS = '''
.main-header {
    text-align: center;
    padding: 2rem 1rem;
    border-bottom: 1px solid rgba(128,128,128,0.2);
    margin-bottom: 1.5rem;
}
.main-header h1 {
    font-size: 2.25rem;
    font-weight: 700;
    color: var(--body-text-color, #1a1a2e);
    margin-bottom: 0.5rem;
    letter-spacing: -0.02em;
}
.main-header .subtitle {
    font-size: 0.95rem;
    color: var(--body-text-color-subdued, #64748b);
    font-weight: 500;
}
.search-panel {
    background: var(--background-fill-secondary, linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%));
    border-radius: 16px;
    padding: 1.5rem;
    border: 1px solid var(--border-color-primary, rgba(0,0,0,0.06));
}
.result-info {
    font-size: 0.95rem;
    font-weight: 500;
    padding: 0.75rem 1rem;
    background: var(--background-fill-secondary, #f8fafc);
    border-radius: 8px;
    color: var(--body-text-color, #334155);
    border: 1px solid var(--border-color-primary, rgba(0,0,0,0.08));
    margin-bottom: 1rem;
    min-height: 0;
}
.result-info:empty {
    display: none;
}
.instructions-card {
    background: var(--background-fill-secondary, #fafafa);
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    border: 1px solid var(--border-color-primary, rgba(0,0,0,0.06));
    margin-top: 1rem;
}
.instructions-card h3 {
    font-size: 1rem;
    font-weight: 600;
    color: var(--body-text-color, #334155);
    margin-bottom: 0.75rem;
}
.instructions-card ol {
    margin: 0;
    padding-left: 1.25rem;
    color: var(--body-text-color-subdued, #64748b);
    line-height: 1.8;
}
.instructions-card li {
    margin-bottom: 0.25rem;
}
.instructions-card strong {
    color: var(--body-text-color, #1e293b);
    font-weight: 600;
}
.favorites-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 1rem;
    background: var(--background-fill-tertiary);
    border-radius: 8px;
    font-weight: 600;
    color: var(--body-text-color);
    border: 1px solid var(--border-color-primary);
}
.gallery-container .gradio-gallery {
    border-radius: 12px;
    border: 1px solid var(--border-color-primary, rgba(0,0,0,0.08));
}
.action-buttons {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-top: 1rem;
}
.action-buttons button {
    flex: 1;
    min-width: 120px;
}
.selection-panel {
    background: var(--background-fill-secondary, #fafafa);
    border-radius: 12px;
    padding: 1rem;
    border: 1px solid var(--border-color-primary, rgba(0,0,0,0.06));
    margin-top: 1rem;
}
'''

CUSTOM_THEME = gr.themes.Soft(
    primary_hue='emerald',
    secondary_hue='slate',
    neutral_hue='slate',
)

class GradioApp:
    def __init__(self):
        self.search_engine = None
        self.favorites: List[Dict] = []
        self.current_query: str = ''
        self.current_image: Optional[Image.Image] = None
        self.current_results: List[Tuple[Image.Image, str]] = []
        self.selected_indices: List[int] = []
        self.current_selection_choices: List[str] = []
        self.current_result_paths: List[str] = []
    
    def initialize(self):
        if self.search_engine is None:
            self.search_engine = SearchEngine()
        return self.search_engine
    
    def search_by_text(self, text_query: str, top_k: int):
        self.initialize()
        
        if not text_query or not text_query.strip():
            return gr.update(value='', visible=False), [], gr.update(choices=[], value=[])
        
        self.current_query = text_query.strip()
        self.current_image = None
        self.selected_indices = []
        
        try:
            results = self.search_engine.search_by_text(self.current_query, top_k)
            query_info = f'"{self.current_query}"'
            
            if not results:
                return gr.update(value=f'<p>{query_info}: No images found. Please try different keywords.</p>', visible=True), [], gr.update(choices=[], value=[])
            
            gallery_items = []
            selection_choices = []
            result_paths = []
            for idx, r in enumerate(results):
                try:
                    img = Image.open(r.image_path)
                    filename = Path(r.image_path).stem
                    label = f'{r.fine_label} - {filename} ({r.score*100:.1f}%)'
                    gallery_items.append((img, label))
                    selection_choices.append(f'{idx+1}. {r.fine_label} - {filename}')
                    result_paths.append(r.image_path)
                except Exception as e:
                    print(f'Error loading image {r.image_path}: {e}')
                    continue
            
            self.current_results = gallery_items
            self.current_selection_choices = selection_choices
            self.current_result_paths = result_paths
            summary = f'<p>Found {len(results)} results for {query_info}</p>'
            return gr.update(value=summary, visible=True), gallery_items, gr.update(choices=selection_choices, value=[])
            
        except Exception as e:
            return gr.update(value=f'<p>Search error: {str(e)}</p>', visible=True), [], gr.update(choices=[], value=[])
    
    def search_by_image(self, image_query: Optional[Image.Image], top_k: int):
        self.initialize()
        
        if image_query is None:
            return gr.update(value='', visible=False), [], gr.update(choices=[], value=[])
        
        self.current_query = ''
        self.current_image = image_query
        self.selected_indices = []
        
        try:
            results = self.search_engine.search_by_image(image_query, top_k)
            query_info = 'Image Search'
            
            if not results:
                return gr.update(value=f'<p>{query_info}: No similar images found. Please try a different image.</p>', visible=True), [], gr.update(choices=[], value=[])
            
            gallery_items = []
            selection_choices = []
            result_paths = []
            for idx, r in enumerate(results):
                try:
                    img = Image.open(r.image_path)
                    filename = Path(r.image_path).stem
                    label = f'{r.fine_label} - {filename} ({r.score*100:.1f}%)'
                    gallery_items.append((img, label))
                    selection_choices.append(f'{idx+1}. {r.fine_label} - {filename}')
                    result_paths.append(r.image_path)
                except Exception as e:
                    print(f'Error loading image {r.image_path}: {e}')
                    continue
            
            self.current_results = gallery_items
            self.current_selection_choices = selection_choices
            self.current_result_paths = result_paths
            summary = f'<p>Found {len(results)} results for {query_info}</p>'
            return gr.update(value=summary, visible=True), gallery_items, gr.update(choices=selection_choices, value=[])
            
        except Exception as e:
            return gr.update(value=f'<p>Search error: {str(e)}</p>', visible=True), [], gr.update(choices=[], value=[])
    
    def update_selection(self, selected: List[str]):
        self.selected_indices = []
        for item in selected:
            try:
                idx = int(item.split('.')[0]) - 1
                self.selected_indices.append(idx)
            except:
                continue
    
    def select_all_results(self) -> List[str]:
        return self.current_selection_choices
    
    def deselect_all_results(self) -> List[str]:
        self.selected_indices = []
        return []
    
    def add_selected_to_favorites(self):
        if not self.selected_indices:
            gr.Warning('Please select images first')
            return
        
        existing_paths = {item.get('image_path') for item in self.favorites}
        added_count = 0
        already_favorited_count = 0
        
        for idx in self.selected_indices:
            if 0 <= idx < len(self.current_results):
                img, label = self.current_results[idx]
                image_path = self.current_result_paths[idx] if idx < len(self.current_result_paths) else None
                
                if image_path and image_path in existing_paths:
                    already_favorited_count += 1
                    continue
                
                favorite_item = {
                    'image': img.copy(),
                    'label': label,
                    'image_path': image_path,
                    'added_at': datetime.now().isoformat()
                }
                self.favorites.append(favorite_item)
                existing_paths.add(image_path)
                added_count += 1
        
        if added_count > 0 and already_favorited_count == 0:
            gr.Info(f'✓ Added {added_count} image(s) to favorites')
        elif added_count > 0 and already_favorited_count > 0:
            gr.Info(f'✓ Added {added_count} image(s), {already_favorited_count} already in favorites')
        elif added_count == 0 and already_favorited_count > 0:
            gr.Warning('All selected images are already in favorites')
    
    def download_selected_images(self) -> Optional[str]:
        if not self.selected_indices:
            return None
        
        try:
            if len(self.selected_indices) == 1:
                idx = self.selected_indices[0]
                if 0 <= idx < len(self.current_results):
                    img, _ = self.current_results[idx]
                    temp_dir = tempfile.mkdtemp()
                    temp_path = Path(temp_dir) / f'image_{idx+1}.jpg'
                    img.save(temp_path, 'JPEG', quality=95)
                    return str(temp_path)
            else:
                temp_dir = tempfile.mkdtemp()
                zip_path = Path(temp_dir) / 'selected_images.zip'
                
                with zipfile.ZipFile(zip_path, 'w') as zipf:
                    for idx in self.selected_indices:
                        if 0 <= idx < len(self.current_results):
                            img, label = self.current_results[idx]
                            img_bytes = io.BytesIO()
                            img.save(img_bytes, format='JPEG', quality=95)
                            img_bytes.seek(0)
                            zipf.writestr(f'image_{idx+1}_{label.split("(")[0].strip()}.jpg', img_bytes.read())
                
                return str(zip_path)
        except Exception as e:
            print(f'Error downloading images: {e}')
            return None
    
    def get_favorites_gallery(self) -> Tuple[List, List[str]]:
        if not self.favorites:
            return [], []
        
        gallery_items = []
        selection_choices = []
        for idx, item in enumerate(self.favorites):
            label = item['label']
            gallery_items.append((item['image'], label))
            label_parts = label.split('(')[0].strip()
            selection_choices.append(f'{idx+1}. {label_parts}')
        
        self.favorites_selection_choices = selection_choices
        return gallery_items, selection_choices
    
    def select_all_favorites(self) -> List[str]:
        return getattr(self, 'favorites_selection_choices', [])
    
    def remove_selected_from_favorites(self, selected: List[str]) -> str:
        if not selected:
            return f'Favorites: {len(self.favorites)} images (No images selected for removal)'
        
        indices_to_remove = []
        for item in selected:
            try:
                idx = int(item.split('.')[0]) - 1
                indices_to_remove.append(idx)
            except:
                continue
        
        indices_to_remove.sort(reverse=True)
        for idx in indices_to_remove:
            if 0 <= idx < len(self.favorites):
                self.favorites.pop(idx)
        
        return f'Favorites: {len(self.favorites)} images ({len(indices_to_remove)} removed)'
    
    def clear_favorites(self) -> str:
        self.favorites = []
        return 'Favorites: 0 images'
    
    def get_favorites_info(self) -> str:
        return f'Favorites: {len(self.favorites)} images'
    
    def add_to_favorites_from_modal(self, index: int):
        if index < 0 or index >= len(self.current_results):
            return
        
        img, label = self.current_results[index]
        image_path = self.current_result_paths[index] if index < len(self.current_result_paths) else None
        
        existing_paths = {item.get('image_path') for item in self.favorites}
        
        if image_path and image_path in existing_paths:
            gr.Warning('This image is already in favorites')
            return
        
        favorite_item = {
            'image': img.copy(),
            'label': label,
            'image_path': image_path,
            'added_at': datetime.now().isoformat()
        }
        self.favorites.append(favorite_item)
        gr.Info('Added to favorites')
    
    def handle_gallery_select(self, evt: gr.SelectData):
        if evt.index < len(self.current_results):
            img, label = self.current_results[evt.index]
            return img, label, evt.index
        return None, '', -1

def create_app() -> gr.Blocks:
    app_instance = GradioApp()
    
    with gr.Blocks(
        title='Grocery Image Retrieval System',
        css=CUSTOM_CSS
    ) as demo:
        with gr.Row(elem_classes=['main-header']):
            gr.Markdown(
                '''
                # Grocery Image Retrieval System
                <span class="subtitle">maded by Li/Wang</span>
                '''
            )
        
        with gr.Tabs() as tabs:
            with gr.Tab('Search'):
                with gr.Tabs() as search_tabs:
                    with gr.Tab('Text Search'):
                        with gr.Row():
                            with gr.Column(scale=1, elem_classes=['search-panel']):
                                gr.Markdown('### Text Search')
                                
                                text_input = gr.Textbox(
                                    label='Search Query',
                                    placeholder='Enter product description, e.g., "red apple", "banana", "kiwi"',
                                    lines=2,
                                    show_label=True
                                )
                                
                                top_k_slider_text = gr.Slider(
                                    label='Number of Results',
                                    minimum=1,
                                    maximum=Config.MAX_RESULTS,
                                    value=Config.DEFAULT_TOP_K,
                                    step=1
                                )
                                
                                search_text_btn = gr.Button('Search', variant='primary', size='lg')
                                
                                with gr.Row():
                                    with gr.Column(elem_classes=['instructions-card']):
                                        gr.Markdown(
                                            '''
                                            ### Instructions
                                            1. Enter a product description in English
                                            2. Adjust the number of results using the slider
                                            3. Click "Search" to find matching images
                                            4. Select images and use action buttons below
                                            '''
                                        )
                    
                    with gr.Tab('Image Search'):
                        with gr.Row():
                            with gr.Column(scale=1, elem_classes=['search-panel']):
                                gr.Markdown('### Image Search')
                                
                                image_input = gr.Image(
                                    label='Upload Image',
                                    type='pil',
                                    height=200,
                                    show_label=True,
                                    sources=['upload']
                                )
                                
                                top_k_slider_image = gr.Slider(
                                    label='Number of Results',
                                    minimum=1,
                                    maximum=Config.MAX_RESULTS,
                                    value=Config.DEFAULT_TOP_K,
                                    step=1
                                )
                                
                                search_image_btn = gr.Button('Search', variant='primary', size='lg')
                                
                                with gr.Row():
                                    with gr.Column(elem_classes=['instructions-card']):
                                        gr.Markdown(
                                            '''
                                            ### Instructions
                                            1. Upload a product image
                                            2. Adjust the number of results using the slider
                                            3. Click "Search" to find similar images
                                            4. Select images and use action buttons below
                                            '''
                                        )
                
                result_summary = gr.HTML('', elem_classes=['result-info'], visible=False)
                
                with gr.Row(elem_classes=['gallery-container']):
                    result_gallery = gr.Gallery(
                        label='Search Results',
                        show_label=True,
                        columns=6,
                        rows=3,
                        height=300,
                        object_fit='contain',
                        allow_preview=False
                    )
                
                with gr.Row(visible=False) as detail_row:
                    with gr.Column(scale=2):
                        detail_image = gr.Image(
                            label='Selected Image',
                            type='pil',
                            show_label=True,
                            interactive=False,
                            buttons=['download']
                        )
                    with gr.Column(scale=1):
                        detail_label = gr.Textbox(
                            label='Image Label',
                            interactive=False,
                            lines=2
                        )
                        detail_index = gr.Number(label='Image Index', value=-1, visible=False)
                        
                        with gr.Row():
                            detail_favorite_btn = gr.Button('Add to Favorites', variant='primary', size='lg')
                        
                        detail_close_btn = gr.Button('Close', variant='stop', size='sm')
                
                with gr.Row(elem_classes=['selection-panel']):
                    with gr.Column(scale=3):
                        selection_checkbox = gr.CheckboxGroup(
                            label='Select Images to Operate',
                            choices=[],
                            value=[],
                            interactive=True
                        )
                    with gr.Column(scale=1):
                        with gr.Row():
                            select_all_btn = gr.Button('Select All', size='sm')
                            deselect_all_btn = gr.Button('Deselect All', size='sm')
                
                with gr.Row(elem_classes=['action-buttons']):
                    add_to_favorites_btn = gr.Button('Add to Favorites', variant='primary', size='lg')
                    download_btn = gr.Button('Download Selected', variant='secondary', size='lg')
                
                download_file = gr.File(label='Download', visible=False)
            
            with gr.Tab('Favorites') as favorites_tab:
                favorites_info = gr.Markdown('Favorites: 0 images', elem_classes=['favorites-badge'])
                
                favorites_gallery = gr.Gallery(
                    label='Favorite Images',
                    show_label=True,
                    columns=6,
                    rows=3,
                    height=300,
                    object_fit='contain',
                    allow_preview=False
                )
                
                with gr.Row(visible=False) as fav_detail_row:
                    with gr.Column(scale=2):
                        fav_detail_image = gr.Image(
                            label='Selected Image',
                            type='pil',
                            show_label=True,
                            interactive=False,
                            buttons=['download']
                        )
                    with gr.Column(scale=1):
                        fav_detail_label = gr.Textbox(
                            label='Image Label',
                            interactive=False,
                            lines=2
                        )
                        fav_detail_index = gr.Number(label='Image Index', value=-1, visible=False)
                        
                        with gr.Row():
                            fav_remove_btn = gr.Button('Remove from Favorites', variant='stop', size='lg')
                        
                        fav_close_btn = gr.Button('Close', variant='secondary', size='sm')
                
                with gr.Row(elem_classes=['selection-panel']):
                    with gr.Column(scale=3):
                        favorites_selection = gr.CheckboxGroup(
                            label='Select Images to Remove',
                            choices=[],
                            value=[],
                            interactive=True
                        )
                    with gr.Column(scale=1):
                        with gr.Row():
                            select_all_fav_btn = gr.Button('Select All', size='sm')
                            deselect_all_fav_btn = gr.Button('Deselect All', size='sm')
                
                with gr.Row():
                    remove_selected_btn = gr.Button('Remove Selected', variant='secondary', size='lg')
                    clear_all_btn = gr.Button('Clear All', variant='stop', size='lg')
                
                refresh_fav_btn = gr.Button('Refresh Favorites', variant='primary', size='lg')
        
        search_text_btn.click(
            fn=app_instance.search_by_text,
            inputs=[text_input, top_k_slider_text],
            outputs=[result_summary, result_gallery, selection_checkbox]
        )
        
        text_input.submit(
            fn=app_instance.search_by_text,
            inputs=[text_input, top_k_slider_text],
            outputs=[result_summary, result_gallery, selection_checkbox]
        )
        
        search_image_btn.click(
            fn=app_instance.search_by_image,
            inputs=[image_input, top_k_slider_image],
            outputs=[result_summary, result_gallery, selection_checkbox]
        )
        
        selection_checkbox.change(
            fn=app_instance.update_selection,
            inputs=[selection_checkbox],
            outputs=[]
        )
        
        select_all_btn.click(
            fn=app_instance.select_all_results,
            outputs=[selection_checkbox]
        )
        
        deselect_all_btn.click(
            fn=app_instance.deselect_all_results,
            outputs=[selection_checkbox]
        )
        
        add_to_favorites_btn.click(
            fn=app_instance.add_selected_to_favorites
        )
        
        result_gallery.select(
            fn=app_instance.handle_gallery_select,
            outputs=[detail_image, detail_label, detail_index]
        ).then(
            fn=lambda: gr.update(visible=True),
            outputs=[detail_row]
        )
        
        detail_favorite_btn.click(
            fn=app_instance.add_to_favorites_from_modal,
            inputs=[detail_index]
        )
        
        detail_close_btn.click(
            fn=lambda: gr.update(visible=False),
            outputs=[detail_row]
        )
        
        download_btn.click(
            fn=app_instance.download_selected_images,
            outputs=[download_file]
        )
        
        def refresh_favorites():
            gallery, choices = app_instance.get_favorites_gallery()
            info = app_instance.get_favorites_info()
            return info, gallery, gr.update(choices=choices, value=[])
        
        refresh_fav_btn.click(
            fn=refresh_favorites,
            outputs=[favorites_info, favorites_gallery, favorites_selection]
        )
        
        select_all_fav_btn.click(
            fn=app_instance.select_all_favorites,
            outputs=[favorites_selection]
        )
        
        deselect_all_fav_btn.click(
            fn=lambda: [],
            outputs=[favorites_selection]
        )
        
        def remove_selected(selected):
            result = app_instance.remove_selected_from_favorites(selected)
            gallery, choices = app_instance.get_favorites_gallery()
            return result, gallery, gr.update(choices=choices, value=[])
        
        remove_selected_btn.click(
            fn=remove_selected,
            inputs=[favorites_selection],
            outputs=[favorites_info, favorites_gallery, favorites_selection]
        )
        
        def clear_all():
            result = app_instance.clear_favorites()
            return result, [], gr.update(choices=[], value=[])
        
        clear_all_btn.click(
            fn=clear_all,
            outputs=[favorites_info, favorites_gallery, favorites_selection]
        )
        
        def handle_favorites_gallery_select(evt: gr.SelectData):
            if evt.index < len(app_instance.favorites):
                item = app_instance.favorites[evt.index]
                return item['image'], item['label'], evt.index
            return None, '', -1
        
        favorites_gallery.select(
            fn=handle_favorites_gallery_select,
            outputs=[fav_detail_image, fav_detail_label, fav_detail_index]
        ).then(
            fn=lambda: gr.update(visible=True),
            outputs=[fav_detail_row]
        )
        
        def remove_from_favorites_by_index(index):
            if index < 0 or index >= len(app_instance.favorites):
                return app_instance.get_favorites_info(), *app_instance.get_favorites_gallery(), gr.update(visible=False)
            
            app_instance.favorites.pop(index)
            gallery, choices = app_instance.get_favorites_gallery()
            info = app_instance.get_favorites_info()
            return info, gallery, gr.update(choices=choices, value=[]), gr.update(visible=False)
        
        fav_remove_btn.click(
            fn=remove_from_favorites_by_index,
            inputs=[fav_detail_index],
            outputs=[favorites_info, favorites_gallery, favorites_selection, fav_detail_row]
        )
        
        fav_close_btn.click(
            fn=lambda: gr.update(visible=False),
            outputs=[fav_detail_row]
        )
        
        def on_favorites_tab_select():
            gallery, choices = app_instance.get_favorites_gallery()
            info = app_instance.get_favorites_info()
            return info, gallery, gr.update(choices=choices, value=[])
        
        favorites_tab.select(
            fn=on_favorites_tab_select,
            outputs=[favorites_info, favorites_gallery, favorites_selection]
        )
    
    return demo

def main():
    demo = create_app()
    demo.launch(
        server_name='0.0.0.0',
        server_port=7860,
        share=False,
        show_error=True
    )

if __name__ == '__main__':
    main()
