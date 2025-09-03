"""
Pipeline ETL para procesamiento de datos de redes sociales y noticias.
"""
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime
import json
import re
import string
from dataclasses import dataclass

from ..analysis.sentiment_analyzer import SentimentAnalyzer
from ..elasticsearch.elasticsearch_client import ElasticsearchClient
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class ProcessedDocument:
    """Clase para documentos procesados."""
    id: str
    text: str
    original_text: str
    source: str
    created_at: str
    author: Optional[str] = None
    metadata: Optional[Dict] = None
    sentiment: Optional[Dict] = None
    processed_at: str = None

class ETLPipeline:
    """Pipeline ETL para procesamiento de datos."""
    
    def __init__(self):
        """Inicializar el pipeline ETL."""
        self.sentiment_analyzer = SentimentAnalyzer()
        self.es_client = ElasticsearchClient()
        
        # Configuración de procesamiento
        self.batch_size = Config.BATCH_SIZE
        
        # Patrones de limpieza
        self.url_pattern = re.compile(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+')
        self.mention_pattern = re.compile(r'@\w+')
        self.hashtag_pattern = re.compile(r'#(\w+)')
        self.emoji_pattern = re.compile(r'[^\w\s]')
    
    def process_tweets(self, tweets: List[Dict]) -> List[ProcessedDocument]:
        """
        Procesar tweets.
        
        Args:
            tweets: Lista de tweets sin procesar
            
        Returns:
            Lista de tweets procesados
        """
        processed_tweets = []
        
        for tweet in tweets:
            try:
                processed_tweet = self._process_tweet(tweet)
                processed_tweets.append(processed_tweet)
            except Exception as e:
                logger.error(f"Error al procesar tweet {tweet.get('id', 'unknown')}: {e}")
                continue
        
        logger.info(f"Procesados {len(processed_tweets)} tweets de {len(tweets)}")
        return processed_tweets
    
    def process_news(self, articles: List[Dict]) -> List[ProcessedDocument]:
        """
        Procesar artículos de noticias.
        
        Args:
            articles: Lista de artículos sin procesar
            
        Returns:
            Lista de artículos procesados
        """
        processed_articles = []
        
        for article in articles:
            try:
                processed_article = self._process_article(article)
                processed_articles.append(processed_article)
            except Exception as e:
                logger.error(f"Error al procesar artículo {article.get('id', 'unknown')}: {e}")
                continue
        
        logger.info(f"Procesados {len(processed_articles)} artículos de {len(articles)}")
        return processed_articles
    
    def process_mixed_data(self, data: Dict[str, List[Dict]]) -> List[ProcessedDocument]:
        """
        Procesar datos mixtos (tweets y noticias).
        
        Args:
            data: Diccionario con tweets y noticias
            
        Returns:
            Lista de documentos procesados
        """
        all_processed = []
        
        # Procesar tweets
        if 'tweets' in data and data['tweets']:
            processed_tweets = self.process_tweets(data['tweets'])
            all_processed.extend(processed_tweets)
        
        # Procesar noticias
        if 'news' in data and data['news']:
            processed_articles = self.process_news(data['news'])
            all_processed.extend(processed_articles)
        
        logger.info(f"Procesados {len(all_processed)} documentos en total")
        return all_processed
    
    def _process_tweet(self, tweet: Dict) -> ProcessedDocument:
        """
        Procesar un tweet individual.
        
        Args:
            tweet: Tweet sin procesar
            
        Returns:
            Tweet procesado
        """
        # Extraer texto
        original_text = tweet.get('text', '')
        cleaned_text = self._clean_text(original_text)
        
        # Extraer metadatos
        metadata = {
            'author_id': tweet.get('author_id'),
            'author_username': tweet.get('author_username'),
            'author_name': tweet.get('author_name'),
            'author_verified': tweet.get('author_verified', False),
            'lang': tweet.get('lang'),
            'hashtags': tweet.get('hashtags', []),
            'mentions': tweet.get('mentions', []),
            'retweet_count': tweet.get('retweet_count', 0),
            'like_count': tweet.get('like_count', 0),
            'reply_count': tweet.get('reply_count', 0),
            'quote_count': tweet.get('quote_count', 0),
            'url': f"https://twitter.com/{tweet.get('author_username', 'user')}/status/{tweet.get('id')}"
        }
        
        # Analizar sentimiento
        sentiment = self.sentiment_analyzer.analyze_text(cleaned_text, method='combined')
        
        return ProcessedDocument(
            id=f"tweet_{tweet.get('id')}",
            text=cleaned_text,
            original_text=original_text,
            source='twitter',
            created_at=tweet.get('created_at', datetime.now().isoformat()),
            author=tweet.get('author_username'),
            metadata=metadata,
            sentiment=sentiment,
            processed_at=datetime.now().isoformat()
        )
    
    def _process_article(self, article: Dict) -> ProcessedDocument:
        """
        Procesar un artículo de noticias individual.
        
        Args:
            article: Artículo sin procesar
            
        Returns:
            Artículo procesado
        """
        # Combinar título, descripción y contenido
        title = article.get('title', '')
        description = article.get('description', '')
        content = article.get('content', '')
        
        original_text = f"{title} {description} {content}".strip()
        cleaned_text = self._clean_text(original_text)
        
        # Extraer metadatos
        metadata = {
            'title': title,
            'description': description,
            'url': article.get('url', ''),
            'url_to_image': article.get('url_to_image', ''),
            'source_id': article.get('source_id', ''),
            'source_name': article.get('source_name', ''),
            'author': article.get('author', ''),
            'query': article.get('query', ''),
            'word_count': len(cleaned_text.split()),
            'char_count': len(cleaned_text)
        }
        
        # Analizar sentimiento
        sentiment = self.sentiment_analyzer.analyze_text(cleaned_text, method='combined')
        
        return ProcessedDocument(
            id=f"news_{article.get('id')}",
            text=cleaned_text,
            original_text=original_text,
            source='news',
            created_at=article.get('published_at', datetime.now().isoformat()),
            author=article.get('author'),
            metadata=metadata,
            sentiment=sentiment,
            processed_at=datetime.now().isoformat()
        )
    
    def _clean_text(self, text: str) -> str:
        """
        Limpiar texto para análisis.
        
        Args:
            text: Texto original
            
        Returns:
            Texto limpio
        """
        if not text:
            return ""
        
        # Convertir a minúsculas
        text = text.lower()
        
        # Remover URLs
        text = self.url_pattern.sub('', text)
        
        # Remover menciones de usuario
        text = self.mention_pattern.sub('', text)
        
        # Procesar hashtags (mantener el texto, remover #)
        text = self.hashtag_pattern.sub(r'\1', text)
        
        # Remover caracteres especiales excesivos
        text = self.emoji_pattern.sub(' ', text)
        
        # Remover espacios múltiples
        text = re.sub(r'\s+', ' ', text)
        
        # Remover puntuación al inicio y final
        text = text.strip(string.punctuation + string.whitespace)
        
        return text
    
    def load_to_elasticsearch(self, documents: List[ProcessedDocument], 
                            index_name: str = None) -> Dict[str, Any]:
        """
        Cargar documentos procesados a Elasticsearch.
        
        Args:
            documents: Lista de documentos procesados
            index_name: Nombre del índice (opcional)
            
        Returns:
            Resultado de la carga
        """
        if not documents:
            logger.warning("No hay documentos para cargar")
            return {'success': False, 'message': 'No documents to load'}
        
        # Determinar índice basado en el tipo de documento
        if not index_name:
            source_type = documents[0].source
            if source_type == 'twitter':
                index_name = Config.TWEETS_INDEX
            elif source_type == 'news':
                index_name = Config.NEWS_INDEX
            else:
                index_name = 'sentiment_documents'
        
        try:
            # Crear índice si no existe
            self.es_client.create_index_if_not_exists(index_name)
            
            # Preparar documentos para bulk insert
            bulk_data = []
            for doc in documents:
                # Convertir a diccionario
                doc_dict = {
                    'id': doc.id,
                    'text': doc.text,
                    'original_text': doc.original_text,
                    'source': doc.source,
                    'created_at': doc.created_at,
                    'author': doc.author,
                    'metadata': doc.metadata,
                    'sentiment': doc.sentiment,
                    'processed_at': doc.processed_at
                }
                
                # Agregar acción de índice
                bulk_data.append({
                    'index': {
                        '_index': index_name,
                        '_id': doc.id
                    }
                })
                bulk_data.append(doc_dict)
            
            # Realizar bulk insert
            result = self.es_client.bulk_index(bulk_data)
            
            logger.info(f"Cargados {len(documents)} documentos al índice {index_name}")
            return {
                'success': True,
                'index_name': index_name,
                'documents_loaded': len(documents),
                'result': result
            }
            
        except Exception as e:
            logger.error(f"Error al cargar documentos a Elasticsearch: {e}")
            return {
                'success': False,
                'error': str(e),
                'index_name': index_name,
                'documents_attempted': len(documents)
            }
    
    def process_and_load(self, data: Dict[str, List[Dict]], 
                        index_name: str = None) -> Dict[str, Any]:
        """
        Procesar datos y cargarlos a Elasticsearch en un solo paso.
        
        Args:
            data: Datos sin procesar
            index_name: Nombre del índice
            
        Returns:
            Resultado del procesamiento y carga
        """
        try:
            # Procesar datos
            processed_documents = self.process_mixed_data(data)
            
            if not processed_documents:
                return {
                    'success': False,
                    'message': 'No documents processed'
                }
            
            # Cargar a Elasticsearch
            load_result = self.load_to_elasticsearch(processed_documents, index_name)
            
            return {
                'success': load_result['success'],
                'documents_processed': len(processed_documents),
                'load_result': load_result
            }
            
        except Exception as e:
            logger.error(f"Error en procesamiento y carga: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_processing_stats(self, documents: List[ProcessedDocument]) -> Dict[str, Any]:
        """
        Obtener estadísticas del procesamiento.
        
        Args:
            documents: Lista de documentos procesados
            
        Returns:
            Estadísticas del procesamiento
        """
        if not documents:
            return {}
        
        # Estadísticas por fuente
        source_stats = {}
        sentiment_stats = {}
        
        for doc in documents:
            # Estadísticas por fuente
            source = doc.source
            if source not in source_stats:
                source_stats[source] = 0
            source_stats[source] += 1
            
            # Estadísticas de sentimiento
            if doc.sentiment:
                sentiment = doc.sentiment['sentiment']
                if sentiment not in sentiment_stats:
                    sentiment_stats[sentiment] = 0
                sentiment_stats[sentiment] += 1
        
        # Estadísticas de texto
        text_lengths = [len(doc.text) for doc in documents]
        word_counts = [len(doc.text.split()) for doc in documents]
        
        return {
            'total_documents': len(documents),
            'source_distribution': source_stats,
            'sentiment_distribution': sentiment_stats,
            'text_stats': {
                'avg_length': sum(text_lengths) / len(text_lengths) if text_lengths else 0,
                'min_length': min(text_lengths) if text_lengths else 0,
                'max_length': max(text_lengths) if text_lengths else 0,
                'avg_words': sum(word_counts) / len(word_counts) if word_counts else 0,
                'min_words': min(word_counts) if word_counts else 0,
                'max_words': max(word_counts) if word_counts else 0
            }
        }
