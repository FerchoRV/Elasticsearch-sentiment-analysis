"""
Configuration module for the sentiment analysis project.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the application."""
    
    # Twitter API Configuration
    TWITTER_API_KEY = os.getenv('TWITTER_API_KEY')
    TWITTER_API_SECRET = os.getenv('TWITTER_API_SECRET')
    TWITTER_ACCESS_TOKEN = os.getenv('TWITTER_ACCESS_TOKEN')
    TWITTER_ACCESS_TOKEN_SECRET = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
    TWITTER_BEARER_TOKEN = os.getenv('TWITTER_BEARER_TOKEN')
    
    # News API Configuration
    NEWS_API_KEY = os.getenv('NEWS_API_KEY')
    
    # Elasticsearch Configuration
    ELASTICSEARCH_HOST = os.getenv('ELASTICSEARCH_HOST', 'localhost')
    ELASTICSEARCH_PORT = int(os.getenv('ELASTICSEARCH_PORT', 9200))
    ELASTICSEARCH_USERNAME = os.getenv('ELASTICSEARCH_USERNAME', 'elastic')
    ELASTICSEARCH_PASSWORD = os.getenv('ELASTICSEARCH_PASSWORD')
    ELASTICSEARCH_USE_SSL = os.getenv('ELASTICSEARCH_USE_SSL', 'False').lower() == 'true'
    
    # Application Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    BATCH_SIZE = int(os.getenv('BATCH_SIZE', 100))
    MAX_TWEETS = int(os.getenv('MAX_TWEETS', 1000))
    MAX_NEWS_ARTICLES = int(os.getenv('MAX_NEWS_ARTICLES', 500))
    
    # Elasticsearch Index Names
    TWEETS_INDEX = 'sentiment_tweets'
    NEWS_INDEX = 'sentiment_news'
    
    @classmethod
    def get_elasticsearch_config(cls):
        """Get Elasticsearch connection configuration."""
        config = {
            'hosts': [f"{cls.ELASTICSEARCH_HOST}:{cls.ELASTICSEARCH_PORT}"],
            'verify_certs': cls.ELASTICSEARCH_USE_SSL,
            'use_ssl': cls.ELASTICSEARCH_USE_SSL
        }
        
        if cls.ELASTICSEARCH_USERNAME and cls.ELASTICSEARCH_PASSWORD:
            config['basic_auth'] = (cls.ELASTICSEARCH_USERNAME, cls.ELASTICSEARCH_PASSWORD)
            
        return config
