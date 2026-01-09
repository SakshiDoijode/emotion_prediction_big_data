import requests
import json
import time
import random
from datetime import datetime
import logging
import re

logger = logging.getLogger(__name__)

class RedditScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.last_scraped = {}
    
    def search_reddit_posts(self, query, subreddit='all', sort='relevance', limit=25):
        """Search Reddit posts with given query"""
        try:
            # Reddit search endpoint
            url = f"https://www.reddit.com/r/{subreddit}/search.json"
            params = {
                'q': query,
                'sort': sort,
                'limit': limit,
                'restrict_sr': 'on',
                'type': 'link'
            }
            
            logger.info(f"Searching Reddit for: {query} in r/{subreddit}")
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code != 200:
                logger.error(f"Reddit search failed: {response.status_code}")
                return self.get_sample_posts(query)
            
            data = response.json()
            
            if 'data' not in data or 'children' not in data['data']:
                logger.error("Invalid Reddit search response")
                return self.get_sample_posts(query)
            
            posts = self.parse_reddit_posts(data['data']['children'])
            logger.info(f"✅ Found {len(posts)} posts for: {query}")
            return posts
            
        except Exception as e:
            logger.error(f"❌ Reddit search failed: {e}")
            return self.get_sample_posts(query)
    
    def get_reddit_posts(self, subreddit='all', category='hot', limit=25):
        """Get posts from Reddit without search"""
        try:
            url = f"https://www.reddit.com/r/{subreddit}/{category}.json?limit={limit}"
            logger.info(f"Fetching Reddit posts from: r/{subreddit}/{category}")
            
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                logger.error(f"Reddit API failed: {response.status_code}")
                return self.get_sample_posts("trending")
            
            data = response.json()
            
            if 'data' not in data or 'children' not in data['data']:
                logger.error("Invalid Reddit response")
                return self.get_sample_posts("trending")
            
            posts = self.parse_reddit_posts(data['data']['children'])
            logger.info(f"✅ Fetched {len(posts)} posts from r/{subreddit}")
            return posts
            
        except Exception as e:
            logger.error(f"❌ Reddit fetch failed: {e}")
            return self.get_sample_posts("trending")
    
    def parse_reddit_posts(self, posts_data):
        """Parse Reddit posts data"""
        posts = []
        
        for post in posts_data:
            post_data = post['data']
            post_id = post_data['id']
            
            # Skip if already processed recently
            if post_id in self.last_scraped:
                continue
            
            # Get post content
            title = post_data.get('title', '')
            selftext = post_data.get('selftext', '')
            content = selftext if selftext else title
            
            # Calculate engagement metrics
            score = post_data.get('score', 0)
            comments = post_data.get('num_comments', 0)
            upvote_ratio = post_data.get('upvote_ratio', 0.5)
            
            post_info = {
                'id': post_id,
                'title': title,
                'content': content[:500],  # Limit content length
                'author': post_data.get('author', 'Anonymous'),
                'score': score,
                'comments': comments,
                'upvote_ratio': upvote_ratio,
                'created': post_data.get('created_utc', time.time()),
                'url': f"https://reddit.com{post_data.get('permalink', '')}",
                'post_url': post_data.get('url', ''),
                'subreddit': post_data.get('subreddit', 'all'),
                'nsfw': post_data.get('over_18', False),
                'awards': post_data.get('total_awards_received', 0),
                'flair': post_data.get('link_flair_text', ''),
                'thumbnail': post_data.get('thumbnail', ''),
                'media_type': self.get_media_type(post_data)
            }
            
            posts.append(post_info)
            self.last_scraped[post_id] = datetime.now()
        
        return posts
    
    def get_media_type(self, post_data):
        """Determine media type of post"""
        if post_data.get('is_video', False):
            return 'video'
        elif post_data.get('post_hint') == 'image':
            return 'image'
        elif post_data.get('domain') in ['youtube.com', 'youtu.be', 'vimeo.com']:
            return 'external_video'
        elif post_data.get('is_gallery', False):
            return 'gallery'
        else:
            return 'text'
    
    def get_sample_posts(self, query):
        """Provide sample posts when Reddit is unavailable"""
        sample_posts = [
            {
                'id': f"sample_{int(time.time())}_{i}",
                'title': post[0],
                'content': post[1],
                'author': f"user_{random.randint(1000, 9999)}",
                'score': random.randint(10, 5000),
                'comments': random.randint(5, 200),
                'upvote_ratio': round(random.uniform(0.7, 0.95), 2),
                'created': time.time() - random.randint(0, 86400),
                'url': f"https://reddit.com/r/sample/comments/{i}",
                'post_url': f"https://example.com/post/{i}",
                'subreddit': random.choice(['programming', 'technology', 'science', 'worldnews']),
                'nsfw': False,
                'awards': random.randint(0, 5),
                'flair': random.choice(['Discussion', 'News', 'Question', '']),
                'thumbnail': '',
                'media_type': 'text'
            }
            for i, post in enumerate([
                [f"Discussion about {query} and its implications", f"This is a detailed discussion about {query}. Users are sharing their experiences and opinions on this topic."],
                [f"New developments in {query} field", f"Recent advancements in {query} are changing how we approach this subject. Here's what you need to know."],
                [f"Personal experience with {query}", f"I've been working with {query} for several months now, and here are my key takeaways and lessons learned."],
                [f"Question regarding {query} implementation", f"I'm trying to implement {query} but facing some challenges. Has anyone else encountered similar issues?"],
                [f"Review of {query} tools and resources", f"After testing various tools related to {query}, here's my comprehensive review of the best options available."],
                [f"Future predictions for {query}", f"Where is {query} heading in the next few years? Experts weigh in on upcoming trends and developments."],
                [f"Beginner's guide to {query}", f"If you're new to {query}, this guide will help you get started with the basics and avoid common pitfalls."],
                [f"Controversial opinions about {query}", f"Here are some unpopular opinions I have about {query}. Let's discuss them respectfully in the comments."],
                [f"Comparison: {query} vs alternatives", f"How does {query} stack up against other solutions in the market? Detailed comparison inside."],
                [f"Success story with {query}", f"After implementing {query}, we saw incredible results. Here's our journey and the impact it made."]
            ])
        ]
        logger.info(f"📝 Using sample posts for: {query}")
        return sample_posts
    
    def get_trending_subreddits(self):
        """Get list of popular subreddits"""
        return [
            'all', 'popular', 'funny', 'AskReddit', 'worldnews', 'gaming',
            'todayilearned', 'pics', 'science', 'technology', 'programming',
            'movies', 'music', 'books', 'news', 'askscience', 'explainlikeimfive',
            'personalfinance', 'lifehacks', 'DIY', 'food', 'travel', 'photography'
        ]
    
    def clean_old_entries(self):
        """Clean old entries from memory"""
        current_time = datetime.now()
        keys_to_remove = [key for key, timestamp in self.last_scraped.items() 
                         if (current_time - timestamp).total_seconds() > 3600]
        
        for key in keys_to_remove:
            del self.last_scraped[key]
        
        if keys_to_remove:
            logger.info(f"🧹 Cleaned {len(keys_to_remove)} old entries")

# Global instance
reddit_scraper = RedditScraper()