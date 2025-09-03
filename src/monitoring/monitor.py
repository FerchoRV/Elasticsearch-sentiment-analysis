"""
Módulo de monitoreo para el sistema de análisis de sentimientos.
"""
import logging
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import psutil
import requests

from ..elasticsearch.elasticsearch_client import ElasticsearchClient
from config import Config

logger = logging.getLogger(__name__)

class SystemMonitor:
    """Monitor del sistema de análisis de sentimientos."""
    
    def __init__(self):
        """Inicializar el monitor."""
        self.es_client = ElasticsearchClient()
        self.monitoring_data = []
        
    def get_cluster_health(self) -> Dict:
        """
        Obtener salud del clúster de Elasticsearch.
        
        Returns:
            Estado de salud del clúster
        """
        try:
            health = self.es_client.get_cluster_health()
            return {
                'status': health['status'],
                'number_of_nodes': health['number_of_nodes'],
                'number_of_data_nodes': health['number_of_data_nodes'],
                'active_primary_shards': health['active_primary_shards'],
                'active_shards': health['active_shards'],
                'relocating_shards': health['relocating_shards'],
                'initializing_shards': health['initializing_shards'],
                'unassigned_shards': health['unassigned_shards'],
                'delayed_unassigned_shards': health.get('delayed_unassigned_shards', 0),
                'number_of_pending_tasks': health.get('number_of_pending_tasks', 0),
                'number_of_in_flight_fetch': health.get('number_of_in_flight_fetch', 0),
                'task_max_waiting_in_queue_millis': health.get('task_max_waiting_in_queue_millis', 0),
                'active_shards_percent_as_number': health.get('active_shards_percent_as_number', 0)
            }
        except Exception as e:
            logger.error(f"Error al obtener salud del clúster: {e}")
            return {}
    
    def get_index_stats(self, index_name: str) -> Dict:
        """
        Obtener estadísticas de un índice.
        
        Args:
            index_name: Nombre del índice
            
        Returns:
            Estadísticas del índice
        """
        try:
            stats = self.es_client.get_index_stats(index_name)
            index_stats = stats['indices'][index_name]
            
            return {
                'index_name': index_name,
                'doc_count': index_stats['total']['docs']['count'],
                'store_size': index_stats['total']['store']['size_in_bytes'],
                'indexing_total': index_stats['total']['indexing']['index_total'],
                'indexing_time': index_stats['total']['indexing']['index_time_in_millis'],
                'search_total': index_stats['total']['search']['query_total'],
                'search_time': index_stats['total']['search']['query_time_in_millis'],
                'get_total': index_stats['total']['get']['total'],
                'get_time': index_stats['total']['get']['time_in_millis']
            }
        except Exception as e:
            logger.error(f"Error al obtener estadísticas del índice {index_name}: {e}")
            return {}
    
    def get_system_metrics(self) -> Dict:
        """
        Obtener métricas del sistema.
        
        Returns:
            Métricas del sistema
        """
        try:
            return {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'memory_available': psutil.virtual_memory().available,
                'memory_total': psutil.virtual_memory().total,
                'disk_usage': psutil.disk_usage('/').percent,
                'disk_free': psutil.disk_usage('/').free,
                'disk_total': psutil.disk_usage('/').total,
                'network_io': psutil.net_io_counters()._asdict(),
                'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0, 0, 0]
            }
        except Exception as e:
            logger.error(f"Error al obtener métricas del sistema: {e}")
            return {}
    
    def get_sentiment_metrics(self) -> Dict:
        """
        Obtener métricas de análisis de sentimientos.
        
        Returns:
            Métricas de sentimientos
        """
        try:
            from ..elasticsearch.query_builder import QueryBuilder, QueryFilters
            
            query_builder = QueryBuilder()
            filters = QueryFilters()
            
            # Consulta para distribución de sentimientos
            sentiment_query = query_builder.build_aggregation_query(
                filters, "sentiment_distribution"
            )
            
            sentiment_metrics = {}
            
            for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                try:
                    results = self.es_client.search_documents(index_name, sentiment_query)
                    
                    if 'aggregations' in results:
                        sentiment_dist = results['aggregations']['sentiment_distribution']
                        
                        index_metrics = {
                            'total_docs': results['hits']['total']['value'],
                            'sentiment_distribution': {}
                        }
                        
                        for bucket in sentiment_dist['buckets']:
                            index_metrics['sentiment_distribution'][bucket['key']] = bucket['doc_count']
                        
                        sentiment_metrics[index_name] = index_metrics
                        
                except Exception as e:
                    logger.warning(f"Error al obtener métricas de sentimientos para {index_name}: {e}")
                    continue
            
            return sentiment_metrics
            
        except Exception as e:
            logger.error(f"Error al obtener métricas de sentimientos: {e}")
            return {}
    
    def get_data_quality_metrics(self) -> Dict:
        """
        Obtener métricas de calidad de datos.
        
        Returns:
            Métricas de calidad
        """
        try:
            quality_metrics = {}
            
            for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                try:
                    # Consulta para documentos con sentimiento
                    query = {
                        "size": 0,
                        "query": {
                            "bool": {
                                "must": [
                                    {"exists": {"field": "sentiment"}},
                                    {"exists": {"field": "sentiment.sentiment"}},
                                    {"exists": {"field": "sentiment.confidence"}}
                                ]
                            }
                        }
                    }
                    
                    results = self.es_client.search_documents(index_name, query)
                    total_with_sentiment = results['hits']['total']['value']
                    
                    # Consulta para total de documentos
                    total_query = {"size": 0, "query": {"match_all": {}}}
                    total_results = self.es_client.search_documents(index_name, total_query)
                    total_docs = total_results['hits']['total']['value']
                    
                    # Consulta para documentos con texto
                    text_query = {
                        "size": 0,
                        "query": {
                            "bool": {
                                "must": [
                                    {"exists": {"field": "text"}},
                                    {"range": {"text.keyword": {"gte": 10}}}
                                ]
                            }
                        }
                    }
                    
                    text_results = self.es_client.search_documents(index_name, text_query)
                    docs_with_text = text_results['hits']['total']['value']
                    
                    quality_metrics[index_name] = {
                        'total_documents': total_docs,
                        'documents_with_sentiment': total_with_sentiment,
                        'documents_with_text': docs_with_text,
                        'sentiment_coverage': (total_with_sentiment / total_docs * 100) if total_docs > 0 else 0,
                        'text_coverage': (docs_with_text / total_docs * 100) if total_docs > 0 else 0
                    }
                    
                except Exception as e:
                    logger.warning(f"Error al obtener métricas de calidad para {index_name}: {e}")
                    continue
            
            return quality_metrics
            
        except Exception as e:
            logger.error(f"Error al obtener métricas de calidad: {e}")
            return {}
    
    def collect_monitoring_data(self) -> Dict:
        """
        Recopilar todos los datos de monitoreo.
        
        Returns:
            Datos completos de monitoreo
        """
        timestamp = datetime.now().isoformat()
        
        monitoring_data = {
            'timestamp': timestamp,
            'cluster_health': self.get_cluster_health(),
            'system_metrics': self.get_system_metrics(),
            'sentiment_metrics': self.get_sentiment_metrics(),
            'data_quality': self.get_data_quality_metrics(),
            'index_stats': {}
        }
        
        # Obtener estadísticas de índices
        for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
            try:
                monitoring_data['index_stats'][index_name] = self.get_index_stats(index_name)
            except:
                continue
        
        return monitoring_data
    
    def check_alerts(self, monitoring_data: Dict) -> List[Dict]:
        """
        Verificar alertas basadas en los datos de monitoreo.
        
        Args:
            monitoring_data: Datos de monitoreo
            
        Returns:
            Lista de alertas
        """
        alerts = []
        
        # Verificar salud del clúster
        cluster_health = monitoring_data.get('cluster_health', {})
        if cluster_health.get('status') == 'red':
            alerts.append({
                'level': 'critical',
                'type': 'cluster_health',
                'message': 'Clúster de Elasticsearch en estado crítico (RED)',
                'timestamp': monitoring_data['timestamp']
            })
        elif cluster_health.get('status') == 'yellow':
            alerts.append({
                'level': 'warning',
                'type': 'cluster_health',
                'message': 'Clúster de Elasticsearch en estado de advertencia (YELLOW)',
                'timestamp': monitoring_data['timestamp']
            })
        
        # Verificar métricas del sistema
        system_metrics = monitoring_data.get('system_metrics', {})
        if system_metrics.get('cpu_percent', 0) > 80:
            alerts.append({
                'level': 'warning',
                'type': 'high_cpu',
                'message': f'Uso de CPU alto: {system_metrics.get("cpu_percent", 0):.1f}%',
                'timestamp': monitoring_data['timestamp']
            })
        
        if system_metrics.get('memory_percent', 0) > 85:
            alerts.append({
                'level': 'warning',
                'type': 'high_memory',
                'message': f'Uso de memoria alto: {system_metrics.get("memory_percent", 0):.1f}%',
                'timestamp': monitoring_data['timestamp']
            })
        
        if system_metrics.get('disk_usage', 0) > 90:
            alerts.append({
                'level': 'critical',
                'type': 'low_disk_space',
                'message': f'Espacio en disco bajo: {system_metrics.get("disk_usage", 0):.1f}%',
                'timestamp': monitoring_data['timestamp']
            })
        
        # Verificar calidad de datos
        data_quality = monitoring_data.get('data_quality', {})
        for index_name, quality_metrics in data_quality.items():
            sentiment_coverage = quality_metrics.get('sentiment_coverage', 0)
            if sentiment_coverage < 80:
                alerts.append({
                    'level': 'warning',
                    'type': 'low_sentiment_coverage',
                    'message': f'Cobertura de análisis de sentimientos baja en {index_name}: {sentiment_coverage:.1f}%',
                    'timestamp': monitoring_data['timestamp']
                })
        
        return alerts
    
    def save_monitoring_data(self, monitoring_data: Dict, alerts: List[Dict]):
        """
        Guardar datos de monitoreo.
        
        Args:
            monitoring_data: Datos de monitoreo
            alerts: Lista de alertas
        """
        try:
            # Agregar alertas a los datos de monitoreo
            monitoring_data['alerts'] = alerts
            
            # Guardar en archivo JSON
            filename = f"monitoring_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w') as f:
                json.dump(monitoring_data, f, indent=2)
            
            logger.info(f"Datos de monitoreo guardados en {filename}")
            
            # Log de alertas
            if alerts:
                for alert in alerts:
                    if alert['level'] == 'critical':
                        logger.critical(f"ALERTA CRÍTICA: {alert['message']}")
                    elif alert['level'] == 'warning':
                        logger.warning(f"ALERTA: {alert['message']}")
            
        except Exception as e:
            logger.error(f"Error al guardar datos de monitoreo: {e}")
    
    def run_monitoring_cycle(self):
        """Ejecutar un ciclo completo de monitoreo."""
        try:
            logger.info("Iniciando ciclo de monitoreo")
            
            # Recopilar datos
            monitoring_data = self.collect_monitoring_data()
            
            # Verificar alertas
            alerts = self.check_alerts(monitoring_data)
            
            # Guardar datos
            self.save_monitoring_data(monitoring_data, alerts)
            
            # Mostrar resumen
            logger.info(f"Ciclo de monitoreo completado - {len(alerts)} alertas generadas")
            
            return monitoring_data, alerts
            
        except Exception as e:
            logger.error(f"Error en ciclo de monitoreo: {e}")
            return {}, []
    
    def start_continuous_monitoring(self, interval: int = 300):
        """
        Iniciar monitoreo continuo.
        
        Args:
            interval: Intervalo en segundos entre ciclos
        """
        logger.info(f"Iniciando monitoreo continuo con intervalo de {interval} segundos")
        
        try:
            while True:
                self.run_monitoring_cycle()
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("Monitoreo continuo detenido por el usuario")
        except Exception as e:
            logger.error(f"Error en monitoreo continuo: {e}")

def run_monitoring():
    """Ejecutar monitoreo del sistema."""
    monitor = SystemMonitor()
    return monitor.run_monitoring_cycle()

if __name__ == "__main__":
    # Ejecutar un ciclo de monitoreo
    monitoring_data, alerts = run_monitoring()
    
    print(f"Datos de monitoreo recopilados: {len(monitoring_data)} métricas")
    print(f"Alertas generadas: {len(alerts)}")
    
    if alerts:
        print("\nAlertas:")
        for alert in alerts:
            print(f"  [{alert['level'].upper()}] {alert['message']}")
