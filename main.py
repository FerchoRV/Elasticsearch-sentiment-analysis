"""
Script principal para demostrar el sistema de análisis de sentimientos.
"""
import logging
import sys
from datetime import datetime, timedelta
from typing import Dict, List

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sentiment_analysis.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Función principal del sistema."""
    try:
        logger.info("Iniciando sistema de análisis de sentimientos")
        
        # Importar módulos
        from src.data_ingestion.data_collector import DataCollector
        from src.etl.pipeline import ETLPipeline
        from src.elasticsearch.elasticsearch_client import ElasticsearchClient
        from src.elasticsearch.query_builder import QueryBuilder, QueryFilters
        from config import Config
        
        # Inicializar componentes
        data_collector = DataCollector()
        etl_pipeline = ETLPipeline()
        es_client = ElasticsearchClient()
        query_builder = QueryBuilder()
        
        # Configurar consultas de ejemplo
        queries = [
            "artificial intelligence",
            "machine learning",
            "python programming",
            "data science",
            "technology news"
        ]
        
        logger.info(f"Consultas configuradas: {queries}")
        
        # 1. Recopilar datos
        logger.info("=== FASE 1: RECOPILACIÓN DE DATOS ===")
        collected_data = data_collector.collect_all_data(
            queries=queries,
            max_tweets=50,  # Reducido para demo
            max_articles=25,
            save_to_file=True
        )
        
        # Mostrar resumen de datos recopilados
        summary = data_collector.get_data_summary(collected_data)
        logger.info(f"Datos recopilados: {summary}")
        
        # 2. Procesar datos con ETL
        logger.info("=== FASE 2: PROCESAMIENTO ETL ===")
        processed_documents = etl_pipeline.process_mixed_data(collected_data)
        
        # Mostrar estadísticas de procesamiento
        processing_stats = etl_pipeline.get_processing_stats(processed_documents)
        logger.info(f"Estadísticas de procesamiento: {processing_stats}")
        
        # 3. Cargar a Elasticsearch
        logger.info("=== FASE 3: CARGA A ELASTICSEARCH ===")
        load_result = etl_pipeline.load_to_elasticsearch(processed_documents)
        logger.info(f"Resultado de carga: {load_result}")
        
        # 4. Realizar consultas avanzadas
        logger.info("=== FASE 4: CONSULTAS AVANZADAS ===")
        
        # Consulta 1: Distribución de sentimientos
        logger.info("--- Consulta 1: Distribución de sentimientos ---")
        sentiment_filters = QueryFilters()
        sentiment_query = query_builder.build_aggregation_query(
            sentiment_filters, "sentiment_distribution"
        )
        
        sentiment_results = es_client.search_documents(
            Config.TWEETS_INDEX, sentiment_query
        )
        
        if 'aggregations' in sentiment_results:
            sentiment_dist = sentiment_results['aggregations']['sentiment_distribution']
            logger.info(f"Distribución de sentimientos: {sentiment_dist}")
        
        # Consulta 2: Análisis temporal
        logger.info("--- Consulta 2: Análisis temporal ---")
        time_filters = QueryFilters()
        time_query = query_builder.build_aggregation_query(
            time_filters, "time_series"
        )
        
        time_results = es_client.search_documents(
            Config.TWEETS_INDEX, time_query
        )
        
        if 'aggregations' in time_results:
            time_series = time_results['aggregations']['sentiment_over_time']
            logger.info(f"Análisis temporal: {len(time_series['buckets'])} períodos")
        
        # Consulta 3: Top autores
        logger.info("--- Consulta 3: Top autores ---")
        author_filters = QueryFilters()
        author_query = query_builder.build_aggregation_query(
            author_filters, "author_stats"
        )
        
        author_results = es_client.search_documents(
            Config.TWEETS_INDEX, author_query
        )
        
        if 'aggregations' in author_results:
            top_authors = author_results['aggregations']['top_authors']
            logger.info(f"Top autores: {len(top_authors['buckets'])} autores")
        
        # Consulta 4: Búsqueda con filtros
        logger.info("--- Consulta 4: Búsqueda con filtros ---")
        search_filters = QueryFilters(
            sentiment="positive",
            source="twitter",
            text_query="python"
        )
        
        search_query = query_builder.build_sentiment_query(search_filters, size=5)
        search_results = es_client.search_documents(
            Config.TWEETS_INDEX, search_query
        )
        
        logger.info(f"Resultados de búsqueda: {search_results['hits']['total']['value']} documentos")
        
        # Consulta 5: Paginación con search_after
        logger.info("--- Consulta 5: Paginación eficiente ---")
        pagination_filters = QueryFilters()
        pagination_query = query_builder.build_search_after_query(
            pagination_filters, size=10
        )
        
        pagination_results = es_client.search_documents(
            Config.TWEETS_INDEX, pagination_query
        )
        
        logger.info(f"Paginación: {len(pagination_results['hits']['hits'])} documentos")
        
        # 5. Mostrar estadísticas finales
        logger.info("=== ESTADÍSTICAS FINALES ===")
        
        # Salud del clúster
        cluster_health = es_client.get_cluster_health()
        logger.info(f"Salud del clúster: {cluster_health['status']}")
        
        # Estadísticas de índices
        try:
            tweets_stats = es_client.get_index_stats(Config.TWEETS_INDEX)
            logger.info(f"Estadísticas tweets: {tweets_stats['indices'][Config.TWEETS_INDEX]['total']['docs']['count']} documentos")
        except:
            logger.warning("No se pudieron obtener estadísticas del índice de tweets")
        
        try:
            news_stats = es_client.get_index_stats(Config.NEWS_INDEX)
            logger.info(f"Estadísticas noticias: {news_stats['indices'][Config.NEWS_INDEX]['total']['docs']['count']} documentos")
        except:
            logger.warning("No se pudieron obtener estadísticas del índice de noticias")
        
        logger.info("=== SISTEMA COMPLETADO EXITOSAMENTE ===")
        
    except Exception as e:
        logger.error(f"Error en el sistema: {e}")
        raise

def demo_trending_analysis():
    """Demostración de análisis de temas trending."""
    try:
        logger.info("=== DEMO: ANÁLISIS DE TEMAS TRENDING ===")
        
        from src.data_ingestion.data_collector import DataCollector
        from src.etl.pipeline import ETLPipeline
        
        data_collector = DataCollector()
        etl_pipeline = ETLPipeline()
        
        # Recopilar datos trending
        trending_data = data_collector.collect_trending_data(
            max_tweets_per_topic=10,
            max_articles_per_topic=5
        )
        
        # Procesar y cargar
        result = etl_pipeline.process_and_load(trending_data)
        logger.info(f"Análisis trending completado: {result}")
        
    except Exception as e:
        logger.error(f"Error en análisis trending: {e}")

def demo_time_range_analysis():
    """Demostración de análisis por rango de tiempo."""
    try:
        logger.info("=== DEMO: ANÁLISIS POR RANGO DE TIEMPO ===")
        
        from src.data_ingestion.data_collector import DataCollector
        from src.etl.pipeline import ETLPipeline
        
        data_collector = DataCollector()
        etl_pipeline = ETLPipeline()
        
        # Definir rango de tiempo (últimas 24 horas)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1)
        
        queries = ["technology", "AI", "machine learning"]
        
        # Recopilar datos del período
        time_data = data_collector.collect_data_by_timeframe(
            queries=queries,
            start_date=start_date,
            end_date=end_date,
            max_tweets=30,
            max_articles=15
        )
        
        # Procesar y cargar
        result = etl_pipeline.process_and_load(time_data)
        logger.info(f"Análisis por tiempo completado: {result}")
        
    except Exception as e:
        logger.error(f"Error en análisis por tiempo: {e}")

if __name__ == "__main__":
    # Ejecutar demo principal
    main()
    
    # Ejecutar demos adicionales (opcional)
    # demo_trending_analysis()
    # demo_time_range_analysis()
