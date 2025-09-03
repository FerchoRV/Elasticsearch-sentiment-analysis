"""
Cliente de Elasticsearch para operaciones de índice y búsqueda.
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import NotFoundError, RequestError

from config import Config

logger = logging.getLogger(__name__)

class ElasticsearchClient:
    """Cliente para operaciones con Elasticsearch."""
    
    def __init__(self):
        """Inicializar el cliente de Elasticsearch."""
        self.config = Config.get_elasticsearch_config()
        self.client = Elasticsearch(**self.config)
        
        # Verificar conexión
        self._verify_connection()
    
    def _verify_connection(self):
        """Verificar la conexión con Elasticsearch."""
        try:
            info = self.client.info()
            logger.info(f"Conectado a Elasticsearch: {info['version']['number']}")
        except Exception as e:
            logger.error(f"Error al conectar con Elasticsearch: {e}")
            raise
    
    def create_index_if_not_exists(self, index_name: str, 
                                 mapping: Dict = None) -> bool:
        """
        Crear índice si no existe.
        
        Args:
            index_name: Nombre del índice
            mapping: Mapping del índice (opcional)
            
        Returns:
            True si se creó o ya existía
        """
        try:
            if self.client.indices.exists(index=index_name):
                logger.info(f"El índice {index_name} ya existe")
                return True
            
            # Usar mapping por defecto si no se proporciona
            if not mapping:
                mapping = self._get_default_mapping()
            
            # Crear índice
            self.client.indices.create(
                index=index_name,
                body=mapping
            )
            
            logger.info(f"Índice {index_name} creado exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error al crear índice {index_name}: {e}")
            raise
    
    def _get_default_mapping(self) -> Dict:
        """
        Obtener mapping por defecto para análisis de sentimientos.
        
        Returns:
            Mapping de Elasticsearch
        """
        return {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "spanish_analyzer": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": [
                                "lowercase",
                                "spanish_stop",
                                "spanish_stemmer"
                            ]
                        }
                    },
                    "filter": {
                        "spanish_stop": {
                            "type": "stop",
                            "stopwords": "_spanish_"
                        },
                        "spanish_stemmer": {
                            "type": "stemmer",
                            "language": "spanish"
                        }
                    }
                }
            },
            "mappings": {
                "properties": {
                    "id": {
                        "type": "keyword"
                    },
                    "text": {
                        "type": "text",
                        "analyzer": "spanish_analyzer",
                        "fields": {
                            "keyword": {
                                "type": "keyword",
                                "ignore_above": 256
                            }
                        }
                    },
                    "original_text": {
                        "type": "text",
                        "analyzer": "spanish_analyzer"
                    },
                    "source": {
                        "type": "keyword"
                    },
                    "created_at": {
                        "type": "date",
                        "format": "strict_date_optional_time||epoch_millis"
                    },
                    "author": {
                        "type": "keyword"
                    },
                    "metadata": {
                        "type": "object",
                        "properties": {
                            "author_id": {"type": "keyword"},
                            "author_username": {"type": "keyword"},
                            "author_name": {"type": "text"},
                            "author_verified": {"type": "boolean"},
                            "lang": {"type": "keyword"},
                            "hashtags": {
                                "type": "keyword"
                            },
                            "mentions": {
                                "type": "keyword"
                            },
                            "retweet_count": {"type": "integer"},
                            "like_count": {"type": "integer"},
                            "reply_count": {"type": "integer"},
                            "quote_count": {"type": "integer"},
                            "url": {"type": "keyword"},
                            "title": {"type": "text"},
                            "description": {"type": "text"},
                            "source_id": {"type": "keyword"},
                            "source_name": {"type": "keyword"},
                            "word_count": {"type": "integer"},
                            "char_count": {"type": "integer"}
                        }
                    },
                    "sentiment": {
                        "type": "object",
                        "properties": {
                            "sentiment": {
                                "type": "keyword"
                            },
                            "confidence": {
                                "type": "float"
                            },
                            "method": {
                                "type": "keyword"
                            },
                            "polarity": {"type": "float"},
                            "subjectivity": {"type": "float"},
                            "compound": {"type": "float"},
                            "positive": {"type": "float"},
                            "negative": {"type": "float"},
                            "neutral": {"type": "float"}
                        }
                    },
                    "processed_at": {
                        "type": "date",
                        "format": "strict_date_optional_time||epoch_millis"
                    }
                }
            }
        }
    
    def index_document(self, index_name: str, document: Dict, 
                      doc_id: str = None) -> Dict:
        """
        Indexar un documento.
        
        Args:
            index_name: Nombre del índice
            document: Documento a indexar
            doc_id: ID del documento (opcional)
            
        Returns:
            Resultado de la indexación
        """
        try:
            params = {
                'index': index_name,
                'body': document
            }
            
            if doc_id:
                params['id'] = doc_id
            
            result = self.client.index(**params)
            logger.debug(f"Documento indexado: {result['_id']}")
            return result
            
        except Exception as e:
            logger.error(f"Error al indexar documento: {e}")
            raise
    
    def bulk_index(self, documents: List[Dict]) -> Dict:
        """
        Indexar múltiples documentos en lote.
        
        Args:
            documents: Lista de documentos para indexar
            
        Returns:
            Resultado del bulk index
        """
        try:
            result = self.client.bulk(body=documents)
            
            # Verificar errores
            if result['errors']:
                error_count = sum(1 for item in result['items'] 
                                if 'index' in item and 'error' in item['index'])
                logger.warning(f"Errores en bulk index: {error_count}")
            else:
                logger.info(f"Bulk index exitoso: {len(documents)//2} documentos")
            
            return result
            
        except Exception as e:
            logger.error(f"Error en bulk index: {e}")
            raise
    
    def search_documents(self, index_name: str, query: Dict, 
                        size: int = 10, from_: int = 0) -> Dict:
        """
        Buscar documentos.
        
        Args:
            index_name: Nombre del índice
            query: Consulta de búsqueda
            size: Número de resultados
            from_: Offset de resultados
            
        Returns:
            Resultados de la búsqueda
        """
        try:
            result = self.client.search(
                index=index_name,
                body=query,
                size=size,
                from_=from_
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error en búsqueda: {e}")
            raise
    
    def get_document(self, index_name: str, doc_id: str) -> Dict:
        """
        Obtener un documento por ID.
        
        Args:
            index_name: Nombre del índice
            doc_id: ID del documento
            
        Returns:
            Documento
        """
        try:
            result = self.client.get(index=index_name, id=doc_id)
            return result
            
        except NotFoundError:
            logger.warning(f"Documento {doc_id} no encontrado en {index_name}")
            return None
        except Exception as e:
            logger.error(f"Error al obtener documento: {e}")
            raise
    
    def delete_document(self, index_name: str, doc_id: str) -> bool:
        """
        Eliminar un documento.
        
        Args:
            index_name: Nombre del índice
            doc_id: ID del documento
            
        Returns:
            True si se eliminó exitosamente
        """
        try:
            result = self.client.delete(index=index_name, id=doc_id)
            logger.info(f"Documento {doc_id} eliminado de {index_name}")
            return True
            
        except NotFoundError:
            logger.warning(f"Documento {doc_id} no encontrado en {index_name}")
            return False
        except Exception as e:
            logger.error(f"Error al eliminar documento: {e}")
            raise
    
    def delete_index(self, index_name: str) -> bool:
        """
        Eliminar un índice.
        
        Args:
            index_name: Nombre del índice
            
        Returns:
            True si se eliminó exitosamente
        """
        try:
            self.client.indices.delete(index=index_name)
            logger.info(f"Índice {index_name} eliminado")
            return True
            
        except NotFoundError:
            logger.warning(f"Índice {index_name} no encontrado")
            return False
        except Exception as e:
            logger.error(f"Error al eliminar índice: {e}")
            raise
    
    def get_index_stats(self, index_name: str) -> Dict:
        """
        Obtener estadísticas de un índice.
        
        Args:
            index_name: Nombre del índice
            
        Returns:
            Estadísticas del índice
        """
        try:
            stats = self.client.indices.stats(index=index_name)
            return stats
            
        except Exception as e:
            logger.error(f"Error al obtener estadísticas del índice: {e}")
            raise
    
    def get_cluster_health(self) -> Dict:
        """
        Obtener salud del clúster.
        
        Returns:
            Estado de salud del clúster
        """
        try:
            health = self.client.cluster.health()
            return health
            
        except Exception as e:
            logger.error(f"Error al obtener salud del clúster: {e}")
            raise
    
    def refresh_index(self, index_name: str) -> bool:
        """
        Refrescar un índice para que los cambios sean visibles.
        
        Args:
            index_name: Nombre del índice
            
        Returns:
            True si se refrescó exitosamente
        """
        try:
            self.client.indices.refresh(index=index_name)
            logger.debug(f"Índice {index_name} refrescado")
            return True
            
        except Exception as e:
            logger.error(f"Error al refrescar índice: {e}")
            raise
