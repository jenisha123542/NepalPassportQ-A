import json
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import pickle
import os
from typing import List, Dict
from chunker import ContentChunker

class NepalPassportEmbedder:
    def __init__(self, model_name: str = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'):
        self.model = SentenceTransformer(model_name)
        self.chunker = ContentChunker()
        self.index = None
        self.chunks = []
        self.embeddings = None
        
    def load_scraped_data(self, json_file: str = 'nepal_passport_data.json'):
        with open(json_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def extract_text_content(self, data: Dict) -> List[Dict]:
        """Extract only meaningful text content"""
        text_items = []
        
        for url, page_data in data.items():
            if 'error' in page_data:
                continue
            
            base_metadata = {'source_url': url, 'page_title': page_data.get('title', '')}
            
            # Priority 1: Main FAQ content
            if page_data.get('main_faq_content'):
                for faq_id, faq in page_data['main_faq_content'].items():
                    if faq.get('question'):
                        text_items.append({
                            'text': faq['question'],
                            'metadata': {
                                **base_metadata,
                                'content_type': 'faq_question',
                                'faq_type': faq.get('type', ''),
                                'faq_url': faq.get('url', '')
                            }
                        })
            
            # Priority 2: Clean page text (only if substantial and not repetitive)
            if page_data.get('clean_page_text'):
                clean_text = page_data['clean_page_text']
                # Only add if it's different from title and has substantial content
                if (len(clean_text) > 100 and 
                    clean_text != page_data.get('title') and 
                    not clean_text.startswith('Department of Passport')):
                    text_items.append({
                        'text': clean_text,
                        'metadata': {**base_metadata, 'content_type': 'clean_content'}
                    })
        
        return text_items
    
    def chunk_and_embed(self, json_file: str = 'nepal_passport_data.json'):
        print("Loading scraped data...")
        scraped_data = self.load_scraped_data(json_file)
        
        print("Extracting text content...")
        text_items = self.extract_text_content(scraped_data)
        
        print(f"Found {len(text_items)} meaningful text items")
        
        all_chunks = []
        for i, item in enumerate(text_items):
            chunks = self.chunker.create_chunks(item['text'], item['metadata'])
            for chunk in chunks:
                chunk['chunk_id'] = f"chunk_{len(all_chunks)}"
                all_chunks.append(chunk)
        
        print(f"Created {len(all_chunks)} chunks")
        
        if not all_chunks:
            print("No meaningful chunks created!")
            return [], np.array([])
        
        # Show sample of what we captured
        print("\nSample of captured content:")
        for i, chunk in enumerate(all_chunks[:5]):
            print(f"  {i+1}. {chunk['text'][:80]}...")
        
        chunk_texts = [chunk['text'] for chunk in all_chunks]
        
        print("Generating embeddings...")
        embeddings = self.model.encode(chunk_texts, show_progress_bar=True, batch_size=16)
        
        print("Creating FAISS index...")
        self.index = faiss.IndexFlatIP(embeddings.shape[1])
        self.index.add(embeddings.astype('float32'))
        
        self.chunks = all_chunks
        self.embeddings = embeddings
        
        print("Embedding completed!")
        return all_chunks, embeddings
    
    def save_embeddings(self, output_dir: str = 'embeddings'):
        os.makedirs(output_dir, exist_ok=True)
        
        faiss.write_index(self.index, os.path.join(output_dir, 'embeddings.index'))
        with open(os.path.join(output_dir, 'chunks_metadata.pkl'), 'wb') as f:
            pickle.dump(self.chunks, f)
        np.save(os.path.join(output_dir, 'embeddings.npy'), self.embeddings)
        
        # Save readable version for inspection
        readable_chunks = []
        for chunk in self.chunks:
            readable_chunks.append({
                'text': chunk['text'],
                'source': chunk['metadata']['source_url'],
                'type': chunk['metadata'].get('content_type', 'unknown')
            })
        
        with open(os.path.join(output_dir, 'chunks_readable.json'), 'w', encoding='utf-8') as f:
            json.dump(readable_chunks, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(self.chunks)} chunks to {output_dir}/")
    
    def load_embeddings(self, output_dir: str = 'embeddings'):
        self.index = faiss.read_index(os.path.join(output_dir, 'embeddings.index'))
        with open(os.path.join(output_dir, 'chunks_metadata.pkl'), 'rb') as f:
            self.chunks = pickle.load(f)
        self.embeddings = np.load(os.path.join(output_dir, 'embeddings.npy'))
        print(f"Loaded {len(self.chunks)} chunks")
    
    def search(self, query: str, k: int = 5) -> List[Dict]:
        if self.index is None:
            raise ValueError("No embeddings loaded.")
        
        query_embedding = self.model.encode([query])
        scores, indices = self.index.search(query_embedding.astype('float32'), k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.chunks):
                chunk = self.chunks[idx]
                results.append({
                    'chunk': chunk,
                    'score': float(score),
                    'rank': len(results) + 1
                })
        
        return results