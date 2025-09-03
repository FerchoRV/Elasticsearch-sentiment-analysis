"""
Constructor de consultas avanzadas para Elasticsearch.
"""
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class QueryFilters:
    """Filtros para consultas."""
    sentiment: Optional[str] = None
    source: Optional[str] = None
    author: Optional[str] = None
    date_range: Optional[Dict[str, str]] = None
    text_query: Optional[str] = None
    hashtags: Optional[List[str]] = None
    mentions: Optional[List[str]] = None
    min_confidence: Optional[float] = None
    max_confidence: Optional[float] = None

class QueryBuilder:
    """Constructor de consultas avanzadas para Elasticsearch."""
    
    def __init__(self):
        """Inicializar el constructor de consultas."""
        pass
    
    def build_sentiment_query(self, filters: QueryFilters, 
                            size: int = 10, from_: int = 0) -> Dict:
        """
        Construir consulta de análisis de sentimientos.
        
        Args:
            filters: Filtros de la consulta
            size: Número de resultados
            from_: Offset de resultados
            
        Returns:
            Consulta de Elasticsearch
        """
        query = {
            "size": size,
            "from": from_,
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            },
            "sort": [
                {"created_at": {"order": "desc"}}
            ]
        }
        
        # Agregar filtros
        self._add_sentiment_filter(query, filters.sentiment)
        self._add_source_filter(query, filters.source)
        self._add_author_filter(query, filters.author)
        self._add_date_range_filter(query, filters.date_range)
        self._add_text_query(query, filters.text_query)
        self._add_hashtag_filter(query, filters.hashtags)
        self._add_mention_filter(query, filters.mentions)
        self._add_confidence_filter(query, filters.min_confidence, filters.max_confidence)
        
        return query
    
    def build_aggregation_query(self, filters: QueryFilters,
                              aggregation_type: str = "sentiment_distribution") -> Dict:
        """
        Construir consulta con agregaciones.
        
        Args:
            filters: Filtros de la consulta
            aggregation_type: Tipo de agregación
            
        Returns:
            Consulta con agregaciones
        """
        query = {
            "size": 0,
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            },
            "aggs": {}
        }
        
        # Agregar filtros
        self._add_sentiment_filter(query, filters.sentiment)
        self._add_source_filter(query, filters.source)
        self._add_author_filter(query, filters.author)
        self._add_date_range_filter(query, filters.date_range)
        self._add_text_query(query, filters.text_query)
        
        # Agregar agregaciones
        if aggregation_type == "sentiment_distribution":
            self._add_sentiment_aggregation(query)
        elif aggregation_type == "time_series":
            self._add_time_series_aggregation(query)
        elif aggregation_type == "author_stats":
            self._add_author_aggregation(query)
        elif aggregation_type == "hashtag_analysis":
            self._add_hashtag_aggregation(query)
        elif aggregation_type == "word_cloud":
            self._add_word_cloud_aggregation(query)
        elif aggregation_type == "comprehensive":
            self._add_comprehensive_aggregations(query)
        
        return query
    
    def build_search_after_query(self, filters: QueryFilters, 
                                search_after: List[Any] = None,
                                size: int = 100) -> Dict:
        """
        Construir consulta con search_after para paginación eficiente.
        
        Args:
            filters: Filtros de la consulta
            search_after: Punto de continuación
            size: Número de resultados
            
        Returns:
            Consulta con search_after
        """
        query = {
            "size": size,
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            },
            "sort": [
                {"created_at": {"order": "desc"}},
                {"_id": {"order": "desc"}}
            ]
        }
        
        if search_after:
            query["search_after"] = search_after
        
        # Agregar filtros
        self._add_sentiment_filter(query, filters.sentiment)
        self._add_source_filter(query, filters.source)
        self._add_author_filter(query, filters.author)
        self._add_date_range_filter(query, filters.date_range)
        self._add_text_query(query, filters.text_query)
        
        return query
    
    def build_nested_query(self, filters: QueryFilters) -> Dict:
        """
        Construir consulta con nested queries.
        
        Args:
            filters: Filtros de la consulta
            
        Returns:
            Consulta con nested queries
        """
        query = {
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            }
        }
        
        # Agregar filtros básicos
        self._add_sentiment_filter(query, filters.sentiment)
        self._add_source_filter(query, filters.source)
        self._add_date_range_filter(query, filters.date_range)
        
        # Agregar nested query para hashtags
        if filters.hashtags:
            nested_query = {
                "nested": {
                    "path": "metadata.hashtags",
                    "query": {
                        "terms": {
                            "metadata.hashtags": filters.hashtags
                        }
                    }
                }
            }
            query["query"]["bool"]["must"].append(nested_query)
        
        return query
    
    def _add_sentiment_filter(self, query: Dict, sentiment: Optional[str]):
        """Agregar filtro de sentimiento."""
        if sentiment:
            filter_clause = {
                "term": {
                    "sentiment.sentiment": sentiment
                }
            }
            query["query"]["bool"]["filter"].append(filter_clause)
    
    def _add_source_filter(self, query: Dict, source: Optional[str]):
        """Agregar filtro de fuente."""
        if source:
            filter_clause = {
                "term": {
                    "source": source
                }
            }
            query["query"]["bool"]["filter"].append(filter_clause)
    
    def _add_author_filter(self, query: Dict, author: Optional[str]):
        """Agregar filtro de autor."""
        if author:
            filter_clause = {
                "term": {
                    "author": author
                }
            }
            query["query"]["bool"]["filter"].append(filter_clause)
    
    def _add_date_range_filter(self, query: Dict, date_range: Optional[Dict[str, str]]):
        """Agregar filtro de rango de fechas."""
        if date_range and 'start' in date_range and 'end' in date_range:
            filter_clause = {
                "range": {
                    "created_at": {
                        "gte": date_range['start'],
                        "lte": date_range['end']
                    }
                }
            }
            query["query"]["bool"]["filter"].append(filter_clause)
    
    def _add_text_query(self, query: Dict, text_query: Optional[str]):
        """Agregar consulta de texto."""
        if text_query:
            must_clause = {
                "multi_match": {
                    "query": text_query,
                    "fields": ["text^2", "original_text", "metadata.title"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            }
            query["query"]["bool"]["must"].append(must_clause)
    
    def _add_hashtag_filter(self, query: Dict, hashtags: Optional[List[str]]):
        """Agregar filtro de hashtags."""
        if hashtags:
            filter_clause = {
                "terms": {
                    "metadata.hashtags": hashtags
                }
            }
            query["query"]["bool"]["filter"].append(filter_clause)
    
    def _add_mention_filter(self, query: Dict, mentions: Optional[List[str]]):
        """Agregar filtro de menciones."""
        if mentions:
            filter_clause = {
                "terms": {
                    "metadata.mentions": mentions
                }
            }
            query["query"]["bool"]["filter"].append(filter_clause)
    
    def _add_confidence_filter(self, query: Dict, min_confidence: Optional[float],
                              max_confidence: Optional[float]):
        """Agregar filtro de confianza."""
        if min_confidence is not None or max_confidence is not None:
            range_clause = {"range": {"sentiment.confidence": {}}}
            
            if min_confidence is not None:
                range_clause["range"]["sentiment.confidence"]["gte"] = min_confidence
            if max_confidence is not None:
                range_clause["range"]["sentiment.confidence"]["lte"] = max_confidence
            
            query["query"]["bool"]["filter"].append(range_clause)
    
    def _add_sentiment_aggregation(self, query: Dict):
        """Agregar agregación de distribución de sentimientos."""
        query["aggs"]["sentiment_distribution"] = {
            "terms": {
                "field": "sentiment.sentiment",
                "size": 10
            }
        }
    
    def _add_time_series_aggregation(self, query: Dict):
        """Agregar agregación de series temporales."""
        query["aggs"]["sentiment_over_time"] = {
            "date_histogram": {
                "field": "created_at",
                "calendar_interval": "1h",
                "min_doc_count": 0
            },
            "aggs": {
                "sentiment_breakdown": {
                    "terms": {
                        "field": "sentiment.sentiment"
                    }
                }
            }
        }
    
    def _add_author_aggregation(self, query: Dict):
        """Agregar agregación de estadísticas de autores."""
        query["aggs"]["top_authors"] = {
            "terms": {
                "field": "author",
                "size": 20
            },
            "aggs": {
                "sentiment_breakdown": {
                    "terms": {
                        "field": "sentiment.sentiment"
                    }
                },
                "avg_confidence": {
                    "avg": {
                        "field": "sentiment.confidence"
                    }
                }
            }
        }
    
    def _add_hashtag_aggregation(self, query: Dict):
        """Agregar agregación de análisis de hashtags."""
        query["aggs"]["popular_hashtags"] = {
            "terms": {
                "field": "metadata.hashtags",
                "size": 50
            },
            "aggs": {
                "sentiment_breakdown": {
                    "terms": {
                        "field": "sentiment.sentiment"
                    }
                }
            }
        }
    
    def _add_word_cloud_aggregation(self, query: Dict):
        """Agregar agregación para nube de palabras."""
        query["aggs"]["word_cloud"] = {
            "terms": {
                "field": "text.keyword",
                "size": 100,
                "min_doc_count": 2
            }
        }
    
    def _add_comprehensive_aggregations(self, query: Dict):
        """Agregar agregaciones comprehensivas."""
        query["aggs"] = {
            "sentiment_distribution": {
                "terms": {
                    "field": "sentiment.sentiment",
                    "size": 10
                }
            },
            "sentiment_over_time": {
                "date_histogram": {
                    "field": "created_at",
                    "calendar_interval": "1h",
                    "min_doc_count": 0
                },
                "aggs": {
                    "sentiment_breakdown": {
                        "terms": {
                            "field": "sentiment.sentiment"
                        }
                    }
                }
            },
            "top_authors": {
                "terms": {
                    "field": "author",
                    "size": 10
                },
                "aggs": {
                    "sentiment_breakdown": {
                        "terms": {
                            "field": "sentiment.sentiment"
                        }
                    }
                }
            },
            "popular_hashtags": {
                "terms": {
                    "field": "metadata.hashtags",
                    "size": 20
                }
            },
            "confidence_stats": {
                "stats": {
                    "field": "sentiment.confidence"
                }
            }
        }
    
    def build_ml_query(self, text: str, model_id: str = "sentiment_model") -> Dict:
        """
        Construir consulta para análisis con ML.
        
        Args:
            text: Texto a analizar
            model_id: ID del modelo ML
            
        Returns:
            Consulta ML
        """
        return {
            "query": {
                "bool": {
                    "must": [
                        {
                            "ml.inference": {
                                "model_id": model_id,
                                "query_text": text
                            }
                        }
                    ]
                }
            }
        }
    
    def build_geo_query(self, lat: float, lon: float, distance: str = "10km") -> Dict:
        """
        Construir consulta geoespacial.
        
        Args:
            lat: Latitud
            lon: Longitud
            distance: Distancia de búsqueda
            
        Returns:
            Consulta geoespacial
        """
        return {
            "query": {
                "bool": {
                    "filter": [
                        {
                            "geo_distance": {
                                "distance": distance,
                                "location": {
                                    "lat": lat,
                                    "lon": lon
                                }
                            }
                        }
                    ]
                }
            }
        }
    
    def build_script_query(self, script: str) -> Dict:
        """
        Construir consulta con script personalizado.
        
        Args:
            script: Script de Elasticsearch
            
        Returns:
            Consulta con script
        """
        return {
            "query": {
                "script": {
                    "script": {
                        "source": script
                    }
                }
            }
        }
