import json
import os
import shutil
from scrapper import NepalPassportScraper, URLS
from embeder import NepalPassportEmbedder

class NepalPassportQA:
    def __init__(self):
        self.embedder = NepalPassportEmbedder()
        self.loaded = False
        
    def setup_system(self):
        print("Step 1: Scraping key pages...")
        scraper = NepalPassportScraper()
        scraped_data = scraper.scrape_all_urls(URLS)
        self.save_to_json(scraped_data)
        
        print("Step 2: Processing content...")
        chunks, embeddings = self.embedder.chunk_and_embed()
        
        if len(chunks) == 0:
            print("No meaningful content found!")
            return False
        
        self.embedder.save_embeddings()
        self.loaded = True
        print(f"✅ System ready with {len(chunks)} quality chunks!")
        return True
    
    def save_to_json(self, data, filename='nepal_passport_data.json'):
        """Save scraped data to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Data saved to {filename}")
    
    def load_existing_system(self):
        try:
            self.embedder.load_embeddings()
            self.loaded = True
            print(f"✅ System loaded with {len(self.embedder.chunks)} chunks")
            return True
        except Exception as e:
            print(f"Error loading: {e}")
            return False
    
    def ask_question(self, question: str, k: int = 3):
        if not self.loaded:
            print("System not loaded.")
            return
        
        print(f"\nQ: {question}")
        print("-" * 60)
        
        results = self.embedder.search(question, k=k)
        
        if not results:
            print("No relevant information found.")
            return
        
        print(f"Found {len(results)} relevant results:\n")
        for i, result in enumerate(results, 1):
            chunk = result['chunk']
            print(f"{i}. [{result['score']:.3f}] {chunk['text']}")
            print(f"   Source: {chunk['metadata']['source_url']}")
            print()