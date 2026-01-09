import pickle
import numpy as np
import re
import logging
import time

logger = logging.getLogger(__name__)

class EmotionPredictor:
    def __init__(self, model_path='fast_ga_model_0.2088.pkl'):
        self.model = None
        self.emotion_labels = [
            'anger', 'anticipation', 'disgust', 'fear', 'joy', 
            'love', 'optimism', 'pessimism', 'sadness', 'surprise', 'trust'
        ]
        self.emotion_icons = {
            'anger': '😠',
            'anticipation': '📅',
            'disgust': '🤢',
            'fear': '😨',
            'joy': '😄',
            'love': '❤️',
            'optimism': '😊',
            'pessimism': '😔',
            'sadness': '😢',
            'surprise': '😲',
            'trust': '🤝'
        }
        self.emotion_colors = {
            'anger': '#ff6b6b',
            'anticipation': '#ffd93d',
            'disgust': '#6bcf7f',
            'fear': '#4ecdc4',
            'joy': '#ffd93d',
            'love': '#ff6b9d',
            'optimism': '#45b7d1',
            'pessimism': '#96ceb4',
            'sadness': '#4ecdc4',
            'surprise': '#f0e6ef',
            'trust': '#6bcf7f'
        }
        self.load_model(model_path)
    
    def load_model(self, model_path):
        """Load the trained emotion prediction model"""
        try:
            with open(model_path, 'rb') as f:
                self.model = pickle.load(f)
            logger.info("✅ Model loaded successfully")
        except Exception as e:
            logger.error(f"❌ Error loading model: {e}")
            self.model = None
    
    def preprocess_text(self, text):
        """Preprocess text for prediction"""
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        # Remove special characters and digits but keep basic punctuation
        text = re.sub(r'[^a-zA-Z\s\.\!\?]', '', text)
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text
    
    def predict_emotion(self, text):
        """Predict emotion from text"""
        if not self.model:
            logger.error("Model not loaded")
            return {"error": "Model not loaded"}
        
        processed_text = self.preprocess_text(text)
        
        if not processed_text:
            logger.warning("Text is empty after preprocessing")
            return {"error": "Text is empty after preprocessing"}
        
        try:
            # Make prediction
            prediction = self.model.predict([processed_text])
            emotion_idx = prediction[0]
            
            # Get emotion label
            if emotion_idx < len(self.emotion_labels):
                emotion = self.emotion_labels[emotion_idx]
            else:
                emotion = f"emotion_{emotion_idx}"
            
            # Get probabilities if available
            result = {
                'emotion': emotion,
                'emotion_icon': self.emotion_icons.get(emotion, '❓'),
                'emotion_color': self.emotion_colors.get(emotion, '#666666'),
                'emotion_idx': int(emotion_idx),
                'text': text,
                'processed_text': processed_text,
                'confidence': None,
                'top_emotions': []
            }
            
            try:
                probabilities = self.model.predict_proba([processed_text])[0]
                confidence = float(probabilities[emotion_idx])
                result['confidence'] = confidence
                
                # Get top 3 emotions
                top_indices = np.argsort(probabilities)[-3:][::-1]
                
                for idx in top_indices:
                    emotion_name = self.emotion_labels[idx] if idx < len(self.emotion_labels) else f"emotion_{idx}"
                    result['top_emotions'].append({
                        'emotion': emotion_name,
                        'icon': self.emotion_icons.get(emotion_name, '❓'),
                        'color': self.emotion_colors.get(emotion_name, '#666666'),
                        'probability': float(probabilities[idx]),
                        'percentage': float(probabilities[idx] * 100)
                    })
                
            except AttributeError:
                # If predict_proba is not available, create dummy top emotions
                result['top_emotions'] = [{
                    'emotion': emotion,
                    'icon': self.emotion_icons.get(emotion, '❓'),
                    'color': self.emotion_colors.get(emotion, '#666666'),
                    'probability': 1.0,
                    'percentage': 100.0
                }]
            
            logger.debug(f"Predicted emotion: {emotion} with confidence: {result['confidence']}")
            return result
            
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return {"error": f"Prediction error: {str(e)}"}
    
    def analyze_content_batch(self, contents):
        """Analyze multiple content items"""
        results = []
        for content in contents:
            if 'error' not in content:
                # Use title + content for analysis
                analysis_text = f"{content.get('title', '')} {content.get('content', '')}"
                emotion_result = self.predict_emotion(analysis_text)
                
                if 'error' not in emotion_result:
                    # Merge content with emotion results
                    analyzed_content = {**content, **emotion_result}
                    results.append(analyzed_content)
                else:
                    logger.warning(f"Emotion prediction failed for content: {content.get('title', 'Unknown')}")
        
        return results

# Global instance
emotion_predictor = EmotionPredictor()