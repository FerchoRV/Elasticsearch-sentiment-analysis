"""
Módulo para recopilar datos de Twitter usando la API de Twitter.
"""
import tweepy
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time
import json

from config import Config

logger = logging.getLogger(__name__)

class TwitterCollector:
    """Clase para recopilar datos de Twitter."""
    
    def __init__(self):
        """Inicializar el cliente de Twitter."""
        self.api_key = Config.TWITTER_API_KEY
        self.api_secret = Config.TWITTER_API_SECRET
        self.access_token = Config.TWITTER_ACCESS_TOKEN
        self.access_token_secret = Config.TWITTER_ACCESS_TOKEN_SECRET
        self.bearer_token = Config.TWITTER_BEARER_TOKEN
        
        self.client = None
        self.api = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Inicializar los clientes de Twitter."""
        try:
            # Cliente v2 para búsquedas
            self.client = tweepy.Client(
                bearer_token=self.bearer_token,
                consumer_key=self.api_key,
                consumer_secret=self.api_secret,
                access_token=self.access_token,
                access_token_secret=self.access_token_secret,
                wait_on_rate_limit=True
            )
            
            # API v1.1 para funcionalidades adicionales
            auth = tweepy.OAuth1UserHandler(
                self.api_key,
                self.api_secret,
                self.access_token,
                self.access_token_secret
            )
            self.api = tweepy.API(auth, wait_on_rate_limit=True)
            
            logger.info("Clientes de Twitter inicializados correctamente")
            
        except Exception as e:
            logger.error(f"Error al inicializar clientes de Twitter: {e}")
            raise
    
    def collect_tweets(self, query: str, max_tweets: int = 100, 
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None) -> List[Dict]:
        """
        Recopilar tweets basados en una consulta.
        
        Args:
            query: Consulta de búsqueda
            max_tweets: Número máximo de tweets a recopilar
            start_time: Fecha de inicio (opcional)
            end_time: Fecha de fin (opcional)
            
        Returns:
            Lista de tweets procesados
        """
        try:
            tweets = []
            
            # Configurar parámetros de búsqueda
            search_params = {
                'query': query,
                'max_results': min(100, max_tweets),  # Máximo 100 por request
                'tweet_fields': [
                    'created_at', 'author_id', 'public_metrics', 
                    'context_annotations', 'entities', 'lang'
                ],
                'user_fields': ['username', 'name', 'verified', 'public_metrics'],
                'expansions': ['author_id']
            }
            
            if start_time:
                search_params['start_time'] = start_time.isoformat()
            if end_time:
                search_params['end_time'] = end_time.isoformat()
            
            # Realizar búsqueda
            response = self.client.search_recent_tweets(**search_params)
            
            if not response.data:
                logger.warning(f"No se encontraron tweets para la consulta: {query}")
                return tweets
            
            # Procesar tweets
            users = {user.id: user for user in response.includes.get('users', [])}
            
            for tweet in response.data:
                tweet_data = self._process_tweet(tweet, users)
                tweets.append(tweet_data)
                
                if len(tweets) >= max_tweets:
                    break
            
            logger.info(f"Recopilados {len(tweets)} tweets para la consulta: {query}")
            return tweets
            
        except Exception as e:
            logger.error(f"Error al recopilar tweets: {e}")
            raise
    
    def collect_tweets_by_hashtag(self, hashtag: str, max_tweets: int = 100) -> List[Dict]:
        """
        Recopilar tweets por hashtag.
        
        Args:
            hashtag: Hashtag a buscar (con o sin #)
            max_tweets: Número máximo de tweets
            
        Returns:
            Lista de tweets
        """
        if not hashtag.startswith('#'):
            hashtag = f"#{hashtag}"
        
        return self.collect_tweets(hashtag, max_tweets)
    
    def collect_tweets_by_user(self, username: str, max_tweets: int = 100) -> List[Dict]:
        """
        Recopilar tweets de un usuario específico.
        
        Args:
            username: Nombre de usuario (con o sin @)
            max_tweets: Número máximo de tweets
            
        Returns:
            Lista de tweets
        """
        if not username.startswith('@'):
            username = f"@{username}"
        
        return self.collect_tweets(f"from:{username}", max_tweets)
    
    def _process_tweet(self, tweet, users: Dict) -> Dict:
        """
        Procesar un tweet individual.
        
        Args:
            tweet: Objeto tweet de la API
            users: Diccionario de usuarios
            
        Returns:
            Tweet procesado como diccionario
        """
        user = users.get(tweet.author_id)
        
        # Extraer hashtags y menciones
        hashtags = []
        mentions = []
        
        if tweet.entities:
            if 'hashtags' in tweet.entities:
                hashtags = [tag['tag'] for tag in tweet.entities['hashtags']]
            if 'mentions' in tweet.entities:
                mentions = [mention['username'] for mention in tweet.entities['mentions']]
        
        # Extraer métricas
        metrics = tweet.public_metrics if tweet.public_metrics else {}
        
        processed_tweet = {
            'id': tweet.id,
            'text': tweet.text,
            'created_at': tweet.created_at.isoformat() if tweet.created_at else None,
            'author_id': tweet.author_id,
            'author_username': user.username if user else None,
            'author_name': user.name if user else None,
            'author_verified': user.verified if user else False,
            'lang': tweet.lang,
            'hashtags': hashtags,
            'mentions': mentions,
            'retweet_count': metrics.get('retweet_count', 0),
            'like_count': metrics.get('like_count', 0),
            'reply_count': metrics.get('reply_count', 0),
            'quote_count': metrics.get('quote_count', 0),
            'source': 'twitter',
            'collected_at': datetime.now().isoformat()
        }
        
        return processed_tweet
    
    def get_trending_topics(self, woeid: int = 1) -> List[Dict]:
        """
        Obtener temas trending.
        
        Args:
            woeid: Where On Earth ID (1 = Mundial)
            
        Returns:
            Lista de temas trending
        """
        try:
            trends = self.api.get_place_trends(woeid)
            trending_topics = []
            
            for trend in trends[0]['trends']:
                trending_topics.append({
                    'name': trend['name'],
                    'url': trend['url'],
                    'promoted_content': trend.get('promoted_content'),
                    'query': trend['query'],
                    'tweet_volume': trend.get('tweet_volume'),
                    'woeid': woeid,
                    'collected_at': datetime.now().isoformat()
                })
            
            logger.info(f"Recopilados {len(trending_topics)} temas trending")
            return trending_topics
            
        except Exception as e:
            logger.error(f"Error al obtener temas trending: {e}")
            return []
    
    def collect_tweets_from_trending(self, max_tweets_per_topic: int = 10) -> List[Dict]:
        """
        Recopilar tweets de temas trending.
        
        Args:
            max_tweets_per_topic: Máximo tweets por tema trending
            
        Returns:
            Lista de tweets de temas trending
        """
        try:
            trending_topics = self.get_trending_topics()
            all_tweets = []
            
            for topic in trending_topics[:5]:  # Top 5 temas trending
                try:
                    tweets = self.collect_tweets(
                        topic['name'], 
                        max_tweets_per_topic
                    )
                    all_tweets.extend(tweets)
                    time.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    logger.warning(f"Error al recopilar tweets para {topic['name']}: {e}")
                    continue
            
            logger.info(f"Recopilados {len(all_tweets)} tweets de temas trending")
            return all_tweets
            
        except Exception as e:
            logger.error(f"Error al recopilar tweets de trending: {e}")
            return []
