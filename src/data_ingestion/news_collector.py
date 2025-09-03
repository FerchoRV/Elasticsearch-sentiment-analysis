"""
Módulo para recopilar datos de noticias usando News API.
"""
import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time

from config import Config

logger = logging.getLogger(__name__)

class NewsCollector:
    """Clase para recopilar datos de noticias."""
    
    def __init__(self):
        """Inicializar el cliente de News API."""
        self.api_key = Config.NEWS_API_KEY
        self.base_url = "https://newsapi.org/v2"
        self.session = requests.Session()
        self.session.headers.update({
            'X-API-Key': self.api_key,
            'User-Agent': 'SentimentAnalysis/1.0'
        })
    
    def collect_news(self, query: str, max_articles: int = 100, 
                    language: str = 'es', sort_by: str = 'publishedAt',
                    from_date: Optional[datetime] = None,
                    to_date: Optional[datetime] = None) -> List[Dict]:
        """
        Recopilar artículos de noticias.
        
        Args:
            query: Consulta de búsqueda
            max_articles: Número máximo de artículos
            language: Idioma de los artículos
            sort_by: Criterio de ordenamiento
            from_date: Fecha de inicio
            to_date: Fecha de fin
            
        Returns:
            Lista de artículos procesados
        """
        try:
            articles = []
            page = 1
            page_size = min(100, max_articles)  # Máximo 100 por página
            
            while len(articles) < max_articles:
                params = {
                    'q': query,
                    'language': language,
                    'sortBy': sort_by,
                    'pageSize': page_size,
                    'page': page
                }
                
                if from_date:
                    params['from'] = from_date.strftime('%Y-%m-%d')
                if to_date:
                    params['to'] = to_date.strftime('%Y-%m-%d')
                
                response = self.session.get(f"{self.base_url}/everything", params=params)
                response.raise_for_status()
                
                data = response.json()
                
                if data['status'] != 'ok':
                    logger.error(f"Error en News API: {data.get('message', 'Unknown error')}")
                    break
                
                if not data.get('articles'):
                    logger.warning(f"No se encontraron artículos para la consulta: {query}")
                    break
                
                # Procesar artículos
                for article in data['articles']:
                    if len(articles) >= max_articles:
                        break
                    
                    processed_article = self._process_article(article, query)
                    articles.append(processed_article)
                
                # Verificar si hay más páginas
                if len(data['articles']) < page_size:
                    break
                
                page += 1
                time.sleep(0.1)  # Rate limiting
            
            logger.info(f"Recopilados {len(articles)} artículos para la consulta: {query}")
            return articles
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error de conexión al recopilar noticias: {e}")
            raise
        except Exception as e:
            logger.error(f"Error al recopilar noticias: {e}")
            raise
    
    def collect_top_headlines(self, country: str = 'us', category: str = None,
                             max_articles: int = 100) -> List[Dict]:
        """
        Recopilar titulares principales.
        
        Args:
            country: Código de país
            category: Categoría de noticias
            max_articles: Número máximo de artículos
            
        Returns:
            Lista de titulares
        """
        try:
            params = {
                'country': country,
                'pageSize': min(100, max_articles)
            }
            
            if category:
                params['category'] = category
            
            response = self.session.get(f"{self.base_url}/top-headlines", params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data['status'] != 'ok':
                logger.error(f"Error en News API: {data.get('message', 'Unknown error')}")
                return []
            
            articles = []
            for article in data.get('articles', []):
                processed_article = self._process_article(article, "top-headlines")
                articles.append(processed_article)
            
            logger.info(f"Recopilados {len(articles)} titulares principales")
            return articles
            
        except Exception as e:
            logger.error(f"Error al recopilar titulares: {e}")
            return []
    
    def collect_news_by_category(self, category: str, max_articles: int = 100) -> List[Dict]:
        """
        Recopilar noticias por categoría.
        
        Args:
            category: Categoría de noticias
            max_articles: Número máximo de artículos
            
        Returns:
            Lista de artículos
        """
        return self.collect_top_headlines(category=category, max_articles=max_articles)
    
    def collect_news_by_source(self, sources: List[str], max_articles: int = 100) -> List[Dict]:
        """
        Recopilar noticias de fuentes específicas.
        
        Args:
            sources: Lista de fuentes
            max_articles: Número máximo de artículos
            
        Returns:
            Lista de artículos
        """
        try:
            params = {
                'sources': ','.join(sources),
                'pageSize': min(100, max_articles)
            }
            
            response = self.session.get(f"{self.base_url}/everything", params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data['status'] != 'ok':
                logger.error(f"Error en News API: {data.get('message', 'Unknown error')}")
                return []
            
            articles = []
            for article in data.get('articles', []):
                processed_article = self._process_article(article, f"sources:{','.join(sources)}")
                articles.append(processed_article)
            
            logger.info(f"Recopilados {len(articles)} artículos de fuentes específicas")
            return articles
            
        except Exception as e:
            logger.error(f"Error al recopilar noticias por fuente: {e}")
            return []
    
    def _process_article(self, article: Dict, query: str) -> Dict:
        """
        Procesar un artículo individual.
        
        Args:
            article: Artículo de la API
            query: Consulta original
            
        Returns:
            Artículo procesado como diccionario
        """
        # Limpiar y procesar el contenido
        title = article.get('title', '')
        description = article.get('description', '')
        content = article.get('content', '')
        
        # Combinar título, descripción y contenido para análisis
        full_text = f"{title} {description} {content}".strip()
        
        # Extraer fecha de publicación
        published_at = None
        if article.get('publishedAt'):
            try:
                published_at = datetime.fromisoformat(
                    article['publishedAt'].replace('Z', '+00:00')
                ).isoformat()
            except:
                published_at = article['publishedAt']
        
        processed_article = {
            'id': article.get('url', '').split('/')[-1] or f"news_{hash(article.get('url', ''))}",
            'title': title,
            'description': description,
            'content': content,
            'full_text': full_text,
            'url': article.get('url', ''),
            'url_to_image': article.get('urlToImage', ''),
            'published_at': published_at,
            'source_id': article.get('source', {}).get('id', ''),
            'source_name': article.get('source', {}).get('name', ''),
            'author': article.get('author', ''),
            'query': query,
            'source': 'news',
            'collected_at': datetime.now().isoformat()
        }
        
        return processed_article
    
    def get_available_sources(self, category: str = None, language: str = 'es',
                             country: str = 'us') -> List[Dict]:
        """
        Obtener fuentes disponibles.
        
        Args:
            category: Categoría de fuentes
            language: Idioma
            country: País
            
        Returns:
            Lista de fuentes disponibles
        """
        try:
            params = {
                'language': language,
                'country': country
            }
            
            if category:
                params['category'] = category
            
            response = self.session.get(f"{self.base_url}/sources", params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data['status'] != 'ok':
                logger.error(f"Error en News API: {data.get('message', 'Unknown error')}")
                return []
            
            sources = []
            for source in data.get('sources', []):
                sources.append({
                    'id': source.get('id', ''),
                    'name': source.get('name', ''),
                    'description': source.get('description', ''),
                    'url': source.get('url', ''),
                    'category': source.get('category', ''),
                    'language': source.get('language', ''),
                    'country': source.get('country', '')
                })
            
            logger.info(f"Obtenidas {len(sources)} fuentes disponibles")
            return sources
            
        except Exception as e:
            logger.error(f"Error al obtener fuentes: {e}")
            return []
    
    def collect_news_by_keywords(self, keywords: List[str], max_articles: int = 100) -> List[Dict]:
        """
        Recopilar noticias por palabras clave.
        
        Args:
            keywords: Lista de palabras clave
            max_articles: Número máximo de artículos
            
        Returns:
            Lista de artículos
        """
        query = ' OR '.join(keywords)
        return self.collect_news(query, max_articles)
