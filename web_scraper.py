import requests
from bs4 import BeautifulSoup
import json
import time
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import re

class RealTimeScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.driver = None
        
    def setup_selenium(self):
        """Setup Selenium WebDriver"""
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            print("✅ Selenium WebDriver setup successfully")
        except Exception as e:
            print(f"❌ Selenium setup failed: {e}")
            self.driver = None

    def scrape_news_headlines(self, source='bbc'):
        """Scrape news headlines from various sources"""
        sources = {
            'bbc': 'https://www.bbc.com/news',
            'cnn': 'https://edition.cnn.com/world',
            'reuters': 'https://www.reuters.com/world/',
            'theguardian': 'https://www.theguardian.com/international'
        }
        
        if source not in sources:
            return {"error": "Invalid news source"}
        
        try:
            url = sources[source]
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            headlines = []
            
            if source == 'bbc':
                # BBC News scraping
                for headline in soup.find_all(['h1', 'h2', 'h3'], class_=re.compile(r'heading|title')):
                    text = headline.get_text().strip()
                    if text and len(text) > 10:
                        headlines.append(text)
            
            elif source == 'cnn':
                # CNN scraping
                for headline in soup.find_all(['h1', 'h2', 'h3'], class_=re.compile(r'headline|title')):
                    text = headline.get_text().strip()
                    if text and len(text) > 10:
                        headlines.append(text)
            
            elif source == 'reuters':
                # Reuters scraping
                for headline in soup.find_all(['h1', 'h2', 'h3', 'a'], class_=re.compile(r'heading|title')):
                    text = headline.get_text().strip()
                    if text and len(text) > 10:
                        headlines.append(text)
            
            elif source == 'theguardian':
                # The Guardian scraping
                for headline in soup.find_all(['h1', 'h2', 'h3', 'a'], class_=re.compile(r'headline|title')):
                    text = headline.get_text().strip()
                    if text and len(text) > 10:
                        headlines.append(text)
            
            return headlines[:20]  # Return top 20 headlines
            
        except Exception as e:
            return {"error": f"Scraping failed: {str(e)}"}

    def scrape_reddit_public(self, subreddit='all', limit=10):
        """Scrape Reddit using public JSON endpoints (no API required)"""
        try:
            url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit={limit}"
            response = self.session.get(url, timeout=10)
            
            if response.status_code != 200:
                return {"error": f"Failed to fetch Reddit data: {response.status_code}"}
            
            data = response.json()
            posts = []
            
            for post in data['data']['children']:
                post_data = post['data']
                posts.append({
                    'title': post_data.get('title', ''),
                    'content': post_data.get('selftext', ''),
                    'author': post_data.get('author', ''),
                    'score': post_data.get('score', 0),
                    'comments': post_data.get('num_comments', 0),
                    'created': post_data.get('created_utc', 0),
                    'url': post_data.get('url', ''),
                    'subreddit': post_data.get('subreddit', '')
                })
            
            return posts
            
        except Exception as e:
            return {"error": f"Reddit scraping failed: {str(e)}"}

    def scrape_twitter_trends(self):
        """Scrape Twitter trends without API"""
        try:
            # Using Nitter alternative (Twitter frontend)
            url = "https://nitter.net/"
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            trends = []
            trend_elements = soup.find_all('div', class_='trend')
            
            for trend in trend_elements:
                text = trend.get_text().strip()
                if text:
                    trends.append(text)
            
            return trends[:10]  # Return top 10 trends
            
        except Exception as e:
            return {"error": f"Twitter trends scraping failed: {str(e)}"}

    def scrape_google_news(self, query=''):
        """Scrape Google News"""
        try:
            if query:
                url = f"https://news.google.com/search?q={query}&hl=en-US&gl=US&ceid=US:en"
            else:
                url = "https://news.google.com/topstories?hl=en-US&gl=US&ceid=US:en"
            
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            articles = []
            
            # Find article elements
            for article in soup.find_all('article'):
                title_element = article.find('h3') or article.find('h4')
                if title_element:
                    title = title_element.get_text().strip()
                    if title:
                        articles.append(title)
            
            return articles[:15]  # Return top 15 articles
            
        except Exception as e:
            return {"error": f"Google News scraping failed: {str(e)}"}

    def scrape_forum_posts(self, platform='hackernews'):
        """Scrape forum posts"""
        platforms = {
            'hackernews': 'https://news.ycombinator.com/',
            'producthunt': 'https://www.producthunt.com/'
        }
        
        if platform not in platforms:
            return {"error": "Invalid forum platform"}
        
        try:
            url = platforms[platform]
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            posts = []
            
            if platform == 'hackernews':
                # Hacker News scraping
                for post in soup.find_all('tr', class_='athing'):
                    title_elem = post.find('a', class_='titlelink')
                    if title_elem:
                        title = title_elem.get_text().strip()
                        posts.append(title)
            
            elif platform == 'producthunt':
                # Product Hunt scraping
                for post in soup.find_all('h3'):
                    title = post.get_text().strip()
                    if title:
                        posts.append(title)
            
            return posts[:10]  # Return top 10 posts
            
        except Exception as e:
            return {"error": f"Forum scraping failed: {str(e)}"}

    def get_sample_texts(self):
        """Get sample texts for testing when scraping fails"""
        sample_texts = [
            "I'm so happy today! Everything is going perfectly well.",
            "This is absolutely terrible. I can't believe this happened.",
            "I'm feeling optimistic about the future and what's to come.",
            "This situation makes me angry and frustrated beyond words.",
            "I love spending time with my family and friends.",
            "The uncertainty of this situation is really scary.",
            "I'm surprised by how quickly things have changed.",
            "This is disgusting and completely unacceptable behavior.",
            "I trust that everything will work out in the end.",
            "I'm feeling sad and lonely today, need some company."
        ]
        return sample_texts

# Global instance
scraper = RealTimeScraper()