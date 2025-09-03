"""
Módulo principal para coordinar la recopilación de datos de múltiples fuentes.
"""
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import json
import os

from .twitter_collector import TwitterCollector
from .news_collector import NewsCollector
from config import Config

logger = logging.getLogger(__name__)

class DataCollector:
    """Clase principal para coordinar la recopilación de datos."""
    
    def __init__(self):
        """Inicializar los colectores de datos."""
        self.twitter_collector = TwitterCollector()
        self.news_collector = NewsCollector()
        
        # Crear directorio de datos si no existe
        self.data_dir = "data"
        os.makedirs(self.data_dir, exist_ok=True)
    
    def collect_all_data(self, queries: List[str], 
                        max_tweets: int = 100,
                        max_articles: int = 100,
                        save_to_file: bool = True) -> Dict[str, List[Dict]]:
        """
        Recopilar datos de todas las fuentes.
        
        Args:
            queries: Lista de consultas de búsqueda
            max_tweets: Máximo tweets por consulta
            max_articles: Máximo artículos por consulta
            save_to_file: Si guardar los datos en archivos
            
        Returns:
            Diccionario con datos de todas las fuentes
        """
        all_data = {
            'tweets': [],
            'news': [],
            'metadata': {
                'queries': queries,
                'collected_at': datetime.now().isoformat(),
                'total_tweets': 0,
                'total_articles': 0
            }
        }
        
        try:
            for query in queries:
                logger.info(f"Recopilando datos para la consulta: {query}")
                
                # Recopilar tweets
                try:
                    tweets = self.twitter_collector.collect_tweets(query, max_tweets)
                    all_data['tweets'].extend(tweets)
                    logger.info(f"Recopilados {len(tweets)} tweets para '{query}'")
                except Exception as e:
                    logger.error(f"Error al recopilar tweets para '{query}': {e}")
                
                # Recopilar noticias
                try:
                    articles = self.news_collector.collect_news(query, max_articles)
                    all_data['news'].extend(articles)
                    logger.info(f"Recopilados {len(articles)} artículos para '{query}'")
                except Exception as e:
                    logger.error(f"Error al recopilar noticias para '{query}': {e}")
            
            # Actualizar metadatos
            all_data['metadata']['total_tweets'] = len(all_data['tweets'])
            all_data['metadata']['total_articles'] = len(all_data['news'])
            
            # Guardar en archivo si se solicita
            if save_to_file:
                self._save_data_to_file(all_data)
            
            logger.info(f"Recopilación completa: {all_data['metadata']['total_tweets']} tweets, "
                       f"{all_data['metadata']['total_articles']} artículos")
            
            return all_data
            
        except Exception as e:
            logger.error(f"Error en la recopilación de datos: {e}")
            raise
    
    def collect_trending_data(self, max_tweets_per_topic: int = 20,
                             max_articles_per_topic: int = 10) -> Dict[str, List[Dict]]:
        """
        Recopilar datos de temas trending.
        
        Args:
            max_tweets_per_topic: Máximo tweets por tema trending
            max_articles_per_topic: Máximo artículos por tema trending
            
        Returns:
            Diccionario con datos trending
        """
        all_data = {
            'tweets': [],
            'news': [],
            'metadata': {
                'type': 'trending',
                'collected_at': datetime.now().isoformat(),
                'total_tweets': 0,
                'total_articles': 0
            }
        }
        
        try:
            # Recopilar tweets de temas trending
            trending_tweets = self.twitter_collector.collect_tweets_from_trending(
                max_tweets_per_topic
            )
            all_data['tweets'].extend(trending_tweets)
            
            # Recopilar noticias de temas trending
            trending_topics = self.twitter_collector.get_trending_topics()
            for topic in trending_topics[:5]:  # Top 5 temas
                try:
                    articles = self.news_collector.collect_news(
                        topic['name'], 
                        max_articles_per_topic
                    )
                    all_data['news'].extend(articles)
                except Exception as e:
                    logger.warning(f"Error al recopilar noticias para trending topic '{topic['name']}': {e}")
            
            # Actualizar metadatos
            all_data['metadata']['total_tweets'] = len(all_data['tweets'])
            all_data['metadata']['total_articles'] = len(all_data['news'])
            
            # Guardar en archivo
            self._save_data_to_file(all_data, filename="trending_data.json")
            
            logger.info(f"Recopilación trending completa: {all_data['metadata']['total_tweets']} tweets, "
                       f"{all_data['metadata']['total_articles']} artículos")
            
            return all_data
            
        except Exception as e:
            logger.error(f"Error en la recopilación de datos trending: {e}")
            raise
    
    def collect_data_by_timeframe(self, queries: List[str],
                                 start_date: datetime,
                                 end_date: datetime,
                                 max_tweets: int = 100,
                                 max_articles: int = 100) -> Dict[str, List[Dict]]:
        """
        Recopilar datos en un rango de tiempo específico.
        
        Args:
            queries: Lista de consultas
            start_date: Fecha de inicio
            end_date: Fecha de fin
            max_tweets: Máximo tweets por consulta
            max_articles: Máximo artículos por consulta
            
        Returns:
            Diccionario con datos del período
        """
        all_data = {
            'tweets': [],
            'news': [],
            'metadata': {
                'queries': queries,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'collected_at': datetime.now().isoformat(),
                'total_tweets': 0,
                'total_articles': 0
            }
        }
        
        try:
            for query in queries:
                logger.info(f"Recopilando datos para '{query}' entre {start_date} y {end_date}")
                
                # Recopilar tweets con filtro de tiempo
                try:
                    tweets = self.twitter_collector.collect_tweets(
                        query, max_tweets, start_date, end_date
                    )
                    all_data['tweets'].extend(tweets)
                except Exception as e:
                    logger.error(f"Error al recopilar tweets para '{query}': {e}")
                
                # Recopilar noticias con filtro de tiempo
                try:
                    articles = self.news_collector.collect_news(
                        query, max_articles, from_date=start_date, to_date=end_date
                    )
                    all_data['news'].extend(articles)
                except Exception as e:
                    logger.error(f"Error al recopilar noticias para '{query}': {e}")
            
            # Actualizar metadatos
            all_data['metadata']['total_tweets'] = len(all_data['tweets'])
            all_data['metadata']['total_articles'] = len(all_data['news'])
            
            # Guardar en archivo
            filename = f"data_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.json"
            self._save_data_to_file(all_data, filename)
            
            return all_data
            
        except Exception as e:
            logger.error(f"Error en la recopilación de datos por tiempo: {e}")
            raise
    
    def _save_data_to_file(self, data: Dict, filename: str = None) -> str:
        """
        Guardar datos en archivo JSON.
        
        Args:
            data: Datos a guardar
            filename: Nombre del archivo (opcional)
            
        Returns:
            Ruta del archivo guardado
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"collected_data_{timestamp}.json"
        
        filepath = os.path.join(self.data_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Datos guardados en: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error al guardar datos en archivo: {e}")
            raise
    
    def load_data_from_file(self, filename: str) -> Dict:
        """
        Cargar datos desde archivo JSON.
        
        Args:
            filename: Nombre del archivo
            
        Returns:
            Datos cargados
        """
        filepath = os.path.join(self.data_dir, filename)
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Datos cargados desde: {filepath}")
            return data
            
        except Exception as e:
            logger.error(f"Error al cargar datos desde archivo: {e}")
            raise
    
    def get_data_summary(self, data: Dict) -> Dict:
        """
        Obtener resumen de los datos recopilados.
        
        Args:
            data: Datos recopilados
            
        Returns:
            Resumen de los datos
        """
        summary = {
            'total_tweets': len(data.get('tweets', [])),
            'total_articles': len(data.get('news', [])),
            'total_items': len(data.get('tweets', [])) + len(data.get('news', [])),
            'metadata': data.get('metadata', {}),
            'date_ranges': {
                'tweets': self._get_date_range(data.get('tweets', [])),
                'news': self._get_date_range(data.get('news', []))
            }
        }
        
        return summary
    
    def _get_date_range(self, items: List[Dict]) -> Dict:
        """
        Obtener rango de fechas de una lista de elementos.
        
        Args:
            items: Lista de elementos con fechas
            
        Returns:
            Diccionario con fechas mínima y máxima
        """
        if not items:
            return {'min_date': None, 'max_date': None}
        
        dates = []
        for item in items:
            date_field = item.get('created_at') or item.get('published_at')
            if date_field:
                try:
                    dates.append(datetime.fromisoformat(date_field.replace('Z', '+00:00')))
                except:
                    continue
        
        if not dates:
            return {'min_date': None, 'max_date': None}
        
        return {
            'min_date': min(dates).isoformat(),
            'max_date': max(dates).isoformat()
        }
