import re
from typing import List, Dict

class ContentChunker:
    def __init__(self, max_chunk_size: int = 400, overlap: int = 50):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap
        
    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def create_chunks(self, text: str, metadata: Dict) -> List[Dict]:
        """Create chunks from text with metadata - optimized for FAQs"""
        if not text or len(text) < 10:
            return []
        
        cleaned_text = self.clean_text(text)
        
        # For FAQ questions, keep them as individual chunks
        if len(cleaned_text) <= 200 or 'faq' in metadata.get('content_type', ''):
            return [{
                'text': cleaned_text,
                'metadata': metadata.copy(),
                'chunk_size': len(cleaned_text),
                'word_count': len(cleaned_text.split())
            }]
        
        # For longer text, split into sentences
        sentences = re.split(r'[।?!]\s+', cleaned_text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) > self.max_chunk_size and current_chunk:
                chunks.append({
                    'text': current_chunk.strip(),
                    'metadata': metadata.copy(),
                    'chunk_size': len(current_chunk),
                    'word_count': len(current_chunk.split())
                })
                current_chunk = sentence + '। '
            else:
                current_chunk += sentence + '। '
        
        if current_chunk:
            chunks.append({
                'text': current_chunk.strip().rstrip('।'),
                'metadata': metadata.copy(),
                'chunk_size': len(current_chunk),
                'word_count': len(current_chunk.split())
            })
        
        return chunks