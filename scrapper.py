import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin
import logging
import re
import json

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Focus on key URLs that likely have the main FAQ content
URLS = [
    "https://nepalpassport.gov.np/process/process-2",  # This seems to have 52 links - likely the main FAQ page
    "https://nepalpassport.gov.np/process/-1",
    "https://nepalpassport.gov.np/process/-2", 
    "https://nepalpassport.gov.np/process/-3",
    "https://nepalpassport.gov.np/process/-4",
]

class NepalPassportScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        })
        self.base_url = "https://nepalpassport.gov.np"
        
    def scrape_page(self, url):
        """Scrape individual page content with specific targeting"""
        try:
            logging.info(f"Scraping: {url}")
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove header, nav, footer to avoid noise
            for element in soup.find_all(['header', 'nav', 'footer', 'script', 'style']):
                element.decompose()
            
            page_data = {
                'url': url,
                'title': self.extract_title(soup),
                'main_faq_content': self.extract_main_faq_content(soup),
                'clean_page_text': self.extract_clean_text(soup),
            }
            
            return page_data
            
        except requests.RequestException as e:
            logging.error(f"Error scraping {url}: {e}")
            return {
                'url': url,
                'error': str(e)
            }
    
    def extract_title(self, soup):
        """Extract page title"""
        title_tag = soup.find('title')
        return title_tag.get_text().strip() if title_tag else ""
    
    def extract_main_faq_content(self, soup):
        """Extract only the main FAQ content, excluding headers and navigation"""
        faq_content = {}
        
        # First, try to find the specific grid from your HTML example
        target_grid = soup.find('div', class_='grid md:grid-cols-2 lg:grid-cols-3 gap-4')
        
        if target_grid:
            logging.info("Found target FAQ grid!")
            # Extract the FAQ items from this specific grid
            faq_links = target_grid.find_all('a', class_='bg-white p-6 flex flex-col gap-3 hover:bg-primary/10 transition-colors')
            
            for i, link in enumerate(faq_links):
                # Extract the question text
                title_div = link.find('div', class_='flex justify-between items-start')
                if title_div:
                    title_p = title_div.find('p', class_='text-primary/80 w-2/3 text-xl font-semibold')
                    question = title_p.get_text().strip() if title_p else ""
                    
                    if question:
                        href = link.get('href', '')
                        full_url = urljoin(self.base_url, href)
                        
                        faq_content[f"faq_{i}"] = {
                            'question': question,
                            'url': full_url,
                            'type': 'main_faq'
                        }
                        logging.info(f"Extracted FAQ: {question[:50]}...")
        
        # If no specific grid found, look for other FAQ patterns
        if not faq_content:
            faq_content = self.extract_faq_by_content(soup)
        
        return faq_content
    
    def extract_faq_by_content(self, soup):
        """Extract FAQ content by looking for question patterns"""
        faq_content = {}
        
        # Look for elements that contain FAQ questions
        potential_questions = soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'div'])
        
        faq_count = 0
        for element in potential_questions:
            text = element.get_text().strip()
            # Look for text that seems like a question (ends with ? or contains question words)
            if (text.endswith('?') or text.endswith('؟') or 
                any(word in text for word in ['के', 'कति', 'कहाँ', 'कसरी', 'कुन', 'कहिले'])) and len(text) > 10:
                
                # Skip if it's navigation or header text
                if not self.is_navigation_text(text):
                    faq_content[f"pattern_{faq_count}"] = {
                        'question': text,
                        'url': '',
                        'type': 'pattern_faq'
                    }
                    faq_count += 1
                    if faq_count >= 20:  # Limit to avoid too much noise
                        break
        
        return faq_content
    
    def is_navigation_text(self, text):
        """Check if text is likely navigation/header content"""
        navigation_indicators = [
            'गृहपृष्ठ', 'हाम्रो बारे', 'ऐन र नियमहरू', 'नागरिक बडापत्र', 
            'सोधिने प्रस्न', 'समाचार', 'डाउनलोड', 'अन्य', 'Home', 'About',
            'Laws', 'Citizenship', 'FAQ', 'News', 'Download', 'Others'
        ]
        
        return any(indicator in text for indicator in navigation_indicators)
    
    def extract_clean_text(self, soup):
        """Extract clean text content, excluding navigation and headers"""
        # Remove more unwanted elements
        unwanted_classes = ['header', 'nav', 'navbar', 'menu', 'footer', 'sidebar', 'breadcrumb']
        for element in soup.find_all(class_=unwanted_classes):
            element.decompose()
        
        # Also remove by ID
        unwanted_ids = ['header', 'nav', 'navbar', 'menu', 'footer', 'sidebar']
        for element in soup.find_all(id=unwanted_ids):
            element.decompose()
        
        # Get main content areas
        main_content = soup.find_all(['main', 'article', 'section'])
        if main_content:
            text_parts = []
            for content in main_content:
                text = content.get_text().strip()
                if text and len(text) > 50:  # Only substantial content
                    text_parts.append(text)
            
            if text_parts:
                return ' '.join(text_parts)
        
        # Fallback: get all text but clean it
        all_text = soup.get_text()
        lines = [line.strip() for line in all_text.splitlines() if line.strip()]
        # Filter out short lines and navigation text
        filtered_lines = [line for line in lines if len(line) > 20 and not self.is_navigation_text(line)]
        
        return ' '.join(filtered_lines[:20])  # Limit to first 20 meaningful lines
    
    def scrape_all_urls(self, urls, delay=2):
        """Scrape all URLs with delay between requests"""
        all_data = {}
        
        for i, url in enumerate(urls):
            print(f"Scraping {i+1}/{len(urls)}: {url}")
            page_data = self.scrape_page(url)
            all_data[url] = page_data
            
            time.sleep(delay)
        
        return all_data
    
    def save_to_json(self, data, filename='nepal_passport_data.json'):
        """Save scraped data to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logging.info(f"Data saved to {filename}")