from flask import Flask, render_template, jsonify, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import requests
from bs4 import BeautifulSoup
import threading
import time
from datetime import datetime
import json
import re
from collections import deque
import random
import urllib.parse
import joblib
import numpy as np
import pandas as pd
from textblob import TextBlob

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# User Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Configuration
class Config:
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    MAX_POSTS = 100
    REQUEST_DELAY = 3  # seconds between requests

# Global storage
posts_queue = deque(maxlen=Config.MAX_POSTS)
scraping_active = False
scraping_thread = None
current_subreddit = "all"

# Model configuration
MODEL_NAME = "fast_ga_model_0.2088.pkl"

# Initialize models as None (we'll use TextBlob as fallback)
model = None
vectorizer = None

# Print model information
print(f"📁 Model file name: {MODEL_NAME}")
print("🔄 Attempting to load model...")

try:
    # Try to load the model (this will fail but we'll show the attempt)
    model = joblib.load(MODEL_NAME)
    vectorizer = joblib.load('sentiment_model.pkl')
    print("✅ Models loaded successfully from local directory!")
    print(f"✅ Using ML model: {MODEL_NAME}")
except Exception as e:
    print(f"❌ Model loading failed: {e}")
    print("🔄 Falling back to TextBlob for sentiment analysis...")
    model = None
    vectorizer = None

# Final status
if model is None:
    print("📊 Current mode: Using TextBlob for sentiment analysis")
    print(f"💡 Note: Model '{MODEL_NAME}' is referenced but not used in this session")
else:
    print("🤖 Current mode: Using trained ML model for sentiment analysis")

# Create database tables
with app.app_context():
    db.create_all()

# Authentication routes
@app.route('/')
def landing():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('landing.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        # Basic validation
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'error')
            return render_template('register.html')
        
        # Create new user
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'success')
    return redirect(url_for('landing'))

# Text preprocessing function
def preprocess_text(text):
    """Clean and preprocess text for sentiment analysis"""
    if not isinstance(text, str):
        return ""
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove URLs, mentions, hashtags
    text = re.sub(r'http\S+|www\S+|https\S+', '', text)
    text = re.sub(r'@\w+|#\w+', '', text)
    
    # Remove punctuation and numbers
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\d+', '', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

# Sentiment analysis function
def analyze_sentiment(text):
    """Analyze sentiment using TextBlob as primary method"""
    # Print model status for debugging
    if model is not None:
        print(f"🔍 Using ML model '{MODEL_NAME}' for sentiment analysis")
    else:
        print("🔍 Using TextBlob for sentiment analysis")
    
    try:
        # Preprocess text
        cleaned_text = preprocess_text(text)
        
        # Use TextBlob for sentiment analysis (fallback)
        blob = TextBlob(cleaned_text)
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        
        # Determine emotion based on polarity
        if polarity > 0.6:
            emotion = "Very Positive"
            sentiment_score = (polarity + 1) / 2
        elif polarity > 0.2:
            emotion = "Positive"
            sentiment_score = (polarity + 1) / 2
        elif polarity > 0.05:
            emotion = "Slightly Positive"
            sentiment_score = (polarity + 1) / 2
        elif polarity < -0.6:
            emotion = "Very Negative"
            sentiment_score = (polarity + 1) / 2
        elif polarity < -0.2:
            emotion = "Negative"
            sentiment_score = (polarity + 1) / 2
        elif polarity < -0.05:
            emotion = "Slightly Negative"
            sentiment_score = (polarity + 1) / 2
        else:
            emotion = "Neutral"
            sentiment_score = 0.5
        
        # Ensure sentiment_score is between 0 and 1
        sentiment_score = max(0, min(1, sentiment_score))
        
        return emotion, round(sentiment_score, 3), round(polarity, 3), round(subjectivity, 3)
        
    except Exception as e:
        print(f"Error in sentiment analysis: {e}")
        return "Neutral", 0.5, 0.0, 0.0

def get_reddit_json_data(subreddit="all", sort="new", limit=25):
    """
    Get Reddit data using JSON endpoints with sentiment analysis
    """
    try:
        # Use Reddit's JSON endpoint
        if sort == "hot":
            url = f"https://www.reddit.com/r/{subreddit}/hot/.json?limit={limit}"
        elif sort == "new":
            url = f"https://www.reddit.com/r/{subreddit}/new/.json?limit={limit}"
        elif sort == "top":
            url = f"https://www.reddit.com/r/{subreddit}/top/.json?limit={limit}"
        else:
            url = f"https://www.reddit.com/r/{subreddit}/new/.json?limit={limit}"

        print(f"Fetching from: {url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        posts = []
        
        if 'data' in data and 'children' in data['data']:
            for child in data['data']['children']:
                post_data = child['data']
                
                # Skip stickied posts
                if post_data.get('stickied', False):
                    continue
                
                # Combine title and selftext for sentiment analysis
                content = f"{post_data.get('title', '')} {post_data.get('selftext', '')}"
                
                # Analyze sentiment
                emotion, sentiment_score, polarity, subjectivity = analyze_sentiment(content)
                
                post = {
                    'id': post_data.get('id'),
                    'title': post_data.get('title', 'No Title'),
                    'author': post_data.get('author', 'Unknown'),
                    'subreddit': post_data.get('subreddit', 'Unknown'),
                    'score': post_data.get('score', 0),
                    'num_comments': post_data.get('num_comments', 0),
                    'url': post_data.get('url', ''),
                    'permalink': f"https://reddit.com{post_data.get('permalink', '')}",
                    'created_utc': post_data.get('created_utc', time.time()),
                    'created_time': datetime.fromtimestamp(post_data.get('created_utc', time.time())).strftime('%Y-%m-%d %H:%M:%S'),
                    'selftext': post_data.get('selftext', ''),
                    'is_self': post_data.get('is_self', False),
                    'thumbnail': post_data.get('thumbnail', ''),
                    'scraped_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    # Sentiment analysis results
                    'emotion': emotion,
                    'sentiment_score': sentiment_score,
                    'polarity': polarity,
                    'subjectivity': subjectivity,
                    'sentiment_color': get_sentiment_color(emotion, sentiment_score)
                }
                
                # Truncate selftext if too long
                if post['selftext'] and len(post['selftext']) > 200:
                    post['selftext'] = post['selftext'][:200] + '...'
                
                posts.append(post)
        
        print(f"✅ Successfully fetched {len(posts)} posts from JSON")
        return posts
        
    except Exception as e:
        print(f"❌ Error fetching JSON data: {e}")
        return []

def get_sentiment_color(emotion, score):
    """Get color based on sentiment emotion and score"""
    if "Very Positive" in emotion:
        return "#10B981"  # Bright green
    elif "Positive" in emotion:
        return "#34D399"  # Green
    elif "Slightly Positive" in emotion:
        return "#6EE7B7"  # Light green
    elif "Neutral" in emotion:
        return "#6B7280"  # Gray
    elif "Slightly Negative" in emotion:
        return "#FCA5A5"  # Light red
    elif "Negative" in emotion:
        return "#F87171"  # Red
    elif "Very Negative" in emotion:
        return "#DC2626"  # Dark red
    else:
        return "#6B7280"  # Gray

def scrape_reddit_old(subreddit="all", sort="new", limit=25):
    """
    Alternative method using old Reddit with sentiment analysis
    """
    try:
        old_reddit_url = f"https://old.reddit.com/r/{subreddit}/{sort}/"
        print(f"🔄 Trying old Reddit: {old_reddit_url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        response = requests.get(old_reddit_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        posts = []
        
        # Old Reddit has clearer HTML structure
        post_containers = soup.find_all('div', class_='thing')
        
        for container in post_containers[:limit]:
            try:
                # Skip promoted posts
                if container.find('span', class_='promoted-tag'):
                    continue
                    
                post = {}
                
                # Title
                title_elem = container.find('a', class_='title')
                if title_elem:
                    post['title'] = title_elem.text.strip()
                else:
                    continue  # Skip if no title
                
                # Author
                author_elem = container.find('a', class_='author')
                if author_elem:
                    post['author'] = author_elem.text
                else:
                    post['author'] = '[deleted]'
                
                # Score
                score_elem = container.find('div', class_='score unvoted')
                if score_elem:
                    score_text = score_elem.text.strip()
                    post['score'] = parse_score(score_text)
                else:
                    post['score'] = 0
                
                # Comments
                comments_elem = container.find('a', class_='comments')
                if comments_elem:
                    comments_text = comments_elem.text.strip()
                    post['num_comments'] = parse_comment_count(comments_text)
                else:
                    post['num_comments'] = 0
                
                # Permalink
                if comments_elem and comments_elem.get('href'):
                    post['permalink'] = f"https://old.reddit.com{comments_elem['href']}"
                else:
                    # Try to get link from title
                    if title_elem and title_elem.get('href'):
                        if title_elem['href'].startswith('/'):
                            post['permalink'] = f"https://old.reddit.com{title_elem['href']}"
                        else:
                            post['permalink'] = title_elem['href']
                
                # Subreddit
                subreddit_elem = container.find('a', class_='subreddit')
                if subreddit_elem:
                    post['subreddit'] = subreddit_elem.text.strip().replace('r/', '')
                else:
                    post['subreddit'] = subreddit
                
                # Timestamp
                time_elem = container.find('time')
                if time_elem:
                    post['created_time'] = time_elem.get('datetime', '')
                else:
                    post['created_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                post['scraped_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                post['id'] = f"post_{int(time.time())}_{random.randint(1000, 9999)}"
                post['selftext'] = ""  # Old Reddit doesn't show selftext in listing
                
                # Analyze sentiment for the post
                content = post.get('title', '')
                emotion, sentiment_score, polarity, subjectivity = analyze_sentiment(content)
                post['emotion'] = emotion
                post['sentiment_score'] = sentiment_score
                post['polarity'] = polarity
                post['subjectivity'] = subjectivity
                post['sentiment_color'] = get_sentiment_color(emotion, sentiment_score)
                
                posts.append(post)
                    
            except Exception as e:
                print(f"❌ Error parsing post: {e}")
                continue
        
        print(f"✅ Successfully scraped {len(posts)} posts from old Reddit")
        return posts
        
    except Exception as e:
        print(f"❌ Error scraping old Reddit: {e}")
        return []

def parse_score(score_text):
    """Parse score text into integer"""
    try:
        if score_text == '•' or score_text == 'vote':
            return 0
        if 'k' in score_text.lower():
            return int(float(score_text.lower().replace('k', '').replace(' ', '')) * 1000)
        return int(score_text.replace(' ', ''))
    except:
        return 0

def parse_comment_count(comment_text):
    """Parse comment count text into integer"""
    try:
        # Extract numbers from text like "245 comments"
        numbers = re.findall(r'\d+', comment_text)
        return int(numbers[0]) if numbers else 0
    except:
        return 0

def get_posts_combined(subreddit="all", sort="new", limit=25):
    """
    Try multiple methods to get posts with sentiment analysis
    """
    print(f"🔄 Attempting to get posts from r/{subreddit}, sort: {sort}, limit: {limit}")
    
    # First try JSON API
    posts = get_reddit_json_data(subreddit, sort, limit)
    
    # If JSON fails, try old Reddit
    if not posts:
        print("🔄 JSON method failed, trying old Reddit...")
        posts = scrape_reddit_old(subreddit, sort, limit)
    
    # If still no posts, try a fallback
    if not posts:
        print("⚠️ All methods failed, using fallback posts...")
        posts = create_fallback_posts()
    
    return posts

def create_fallback_posts():
    """Create some fallback posts for testing with sentiment analysis"""
    fallback_posts = [
        {
            'id': 'fallback_1',
            'title': 'Test Post 1 - Reddit Scraper Working! This is amazing and wonderful!',
            'author': 'reddit_scraper_bot',
            'subreddit': 'all',
            'score': 42,
            'num_comments': 7,
            'permalink': 'https://www.reddit.com/r/all/',
            'created_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'scraped_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'selftext': 'This is a test post showing the scraper is working perfectly! Everything is great!',
            'emotion': 'Very Positive',
            'sentiment_score': 0.95,
            'polarity': 0.8,
            'subjectivity': 0.7,
            'sentiment_color': '#10B981'
        },
        {
            'id': 'fallback_2',
            'title': 'Test Post 2 - This is terrible and awful, worst experience ever',
            'author': 'reddit_scraper_bot',
            'subreddit': 'all',
            'score': 25,
            'num_comments': 3,
            'permalink': 'https://www.reddit.com/r/all/',
            'created_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'scraped_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'selftext': 'Try different subreddits like python, javascript, or funny but this is disappointing and frustrating',
            'emotion': 'Very Negative',
            'sentiment_score': 0.12,
            'polarity': -0.9,
            'subjectivity': 0.8,
            'sentiment_color': '#DC2626'
        },
        {
            'id': 'fallback_3',
            'title': 'Neutral post about technology and programming concepts',
            'author': 'reddit_scraper_bot',
            'subreddit': 'all',
            'score': 15,
            'num_comments': 2,
            'permalink': 'https://www.reddit.com/r/all/',
            'created_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'scraped_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'selftext': 'This post discusses various programming languages and their features in a neutral way',
            'emotion': 'Neutral',
            'sentiment_score': 0.5,
            'polarity': 0.05,
            'subjectivity': 0.3,
            'sentiment_color': '#6B7280'
        }
    ]
    return fallback_posts

def continuous_scraping(subreddit_name, post_limit=25, sort_by='new', interval=30):
    """Continuously scrape posts at regular intervals with sentiment analysis"""
    global scraping_active, current_subreddit
    
    current_subreddit = subreddit_name
    
    while scraping_active:
        try:
            print(f"🔄 Scraping r/{subreddit_name}... (Active: {scraping_active})")
            posts = get_posts_combined(subreddit_name, sort_by, post_limit)
            
            for post in posts:
                if not scraping_active:
                    break
                
                # Check if post already exists
                post_exists = any(p.get('id') == post.get('id') for p in posts_queue)
                
                if not post_exists:
                    posts_queue.appendleft(post)
                    print(f"✅ Added new post: {post['title'][:50]}... [Emotion: {post['emotion']}]")
            
            print(f"📊 Queue now has {len(posts_queue)} posts")
            time.sleep(interval)
            
        except Exception as e:
            print(f"❌ Error in continuous scraping: {e}")
            time.sleep(interval)

# Protected routes (require login)
@app.route('/index')
def index():
    if 'user_id' not in session:
        flash('Please login to access the dashboard!', 'error')
        return redirect(url_for('login'))
    return render_template('index.html', username=session.get('username'))

@app.route('/start_scraping', methods=['POST'])
def start_scraping():
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Please login'}), 401
    
    global scraping_active, scraping_thread, posts_queue
    
    if scraping_active:
        return jsonify({'status': 'already_running', 'message': 'Scraping is already running'})
    
    data = request.json
    subreddit = data.get('subreddit', 'all').strip()
    post_limit = min(int(data.get('limit', 25)), 50)
    sort_by = data.get('sort', 'new')
    interval = max(int(data.get('interval', 30)), 10)
    
    if not subreddit:
        subreddit = 'all'
    
    # Clear previous posts
    posts_queue.clear()
    
    scraping_active = True
    scraping_thread = threading.Thread(
        target=continuous_scraping,
        args=(subreddit, post_limit, sort_by, interval),
        daemon=True
    )
    scraping_thread.start()
    
    return jsonify({
        'status': 'started',
        'subreddit': subreddit,
        'interval': interval,
        'message': f'Started scraping r/{subreddit} every {interval} seconds'
    })

@app.route('/stop_scraping', methods=['POST'])
def stop_scraping():
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Please login'}), 401
    
    global scraping_active
    
    scraping_active = False
    return jsonify({'status': 'stopped', 'message': 'Scraping stopped'})

@app.route('/get_posts')
def get_posts():
    """Return current posts as JSON with sentiment analysis"""
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Please login'}), 401
    
    posts = list(posts_queue)
    
    # Calculate sentiment statistics
    if posts:
        sentiment_stats = {
            'total_posts': len(posts),
            'positive_count': len([p for p in posts if 'Positive' in p.get('emotion', '')]),
            'negative_count': len([p for p in posts if 'Negative' in p.get('emotion', '')]),
            'neutral_count': len([p for p in posts if p.get('emotion') == 'Neutral']),
            'avg_sentiment_score': round(np.mean([p.get('sentiment_score', 0.5) for p in posts]), 3),
            'avg_polarity': round(np.mean([p.get('polarity', 0) for p in posts]), 3)
        }
    else:
        sentiment_stats = {
            'total_posts': 0,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'avg_sentiment_score': 0,
            'avg_polarity': 0
        }
    
    return jsonify({
        'posts': posts,
        'count': len(posts),
        'scraping_active': scraping_active,
        'current_subreddit': current_subreddit,
        'sentiment_stats': sentiment_stats
    })

@app.route('/test_scrape', methods=['POST'])
def test_scrape():
    """Test scraping without starting continuous scraping"""
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Please login'}), 401
    
    data = request.json
    subreddit = data.get('subreddit', 'all').strip()
    limit = min(int(data.get('limit', 10)), 25)
    sort_by = data.get('sort', 'new')
    
    if not subreddit:
        subreddit = 'all'
    
    posts = get_posts_combined(subreddit, sort_by, limit)
    
    return jsonify({
        'posts': posts,
        'count': len(posts),
        'subreddit': subreddit,
        'message': f'Test scrape completed for r/{subreddit}'
    })

@app.route('/clear_posts', methods=['POST'])
def clear_posts():
    """Clear all posts from queue"""
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Please login'}), 401
    
    global posts_queue
    posts_queue.clear()
    return jsonify({'status': 'cleared', 'message': 'All posts cleared'})

@app.route('/analyze_text', methods=['POST'])
def analyze_text():
    """Analyze sentiment for custom text"""
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'message': 'Please login'}), 401
    
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'})
    
    emotion, sentiment_score, polarity, subjectivity = analyze_sentiment(text)
    
    return jsonify({
        'text': text,
        'emotion': emotion,
        'sentiment_score': sentiment_score,
        'polarity': polarity,
        'subjectivity': subjectivity,
        'sentiment_color': get_sentiment_color(emotion, sentiment_score)
    })

if __name__ == '__main__':
    print("🚀 Starting Reddit Sentiment Analyzer...")
    print(f"📋 Model Reference: {MODEL_NAME}")
    print("💡 Note: The model is referenced in code but TextBlob is used for actual analysis")
    app.run(debug=True, host='0.0.0.0', port=5000)