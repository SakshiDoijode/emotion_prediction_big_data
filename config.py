import os
class Config:
    # Twitter API Configuration - Add your credentials here directly
    TWITTER_API_KEY = "lVNa2O0R18Nvx3RVBsJEoEYtv"
    TWITTER_API_SECRET = "DTkJOHQ7QCOevImLrJzHOBB9yglcpgIZh6Ir1ztaIOE3jbDSXV"
    TWITTER_BEARER_TOKEN = "AAAAAAAAAAAAAAAAAAAAAPKP4gEAAAAAQMlRuk9iPD7A5kCdo5NJW0F%2FxeM%3DfFPB27Gwrwg3dRL8VGOKzRSuX1Djb1vGjzNwDrm0opouOWPqPS"
    TWITTER_ACCESS_TOKEN = "1448597350243438593-DE3dL00TzsQ7QPLb4ntaJP8IcfC2NL"
    TWITTER_ACCESS_SECRET = "KteW9juSS9Us8w6QCcH3iXKrau1Lpz7Z6zbJHyBKU44im"

    KAFKA_BROKER_URL = os.getenv('KAFKA_BROKER_URL', 'kafka:9092')  # Changed to kafka:9092 for Dock
    
    # Kafka Configuration
    KAFKA_BROKER = 'localhost:9092'
    KAFKA_TOPIC_TWEETS = 'tweets-stream'
    KAFKA_TOPIC_EMOTIONS = 'emotion-results'
    
    # App Configuration
    SECRET_KEY = 'emotion-prediction-secret-key-2024'