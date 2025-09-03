"""
Ejemplo de uso del sistema de análisis de sentimientos.
"""
import sys
import os
import logging
from datetime import datetime, timedelta

# Agregar el directorio raíz al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_ingestion.data_collector import DataCollector
from src.etl.pipeline import ETLPipeline
from src.elasticsearch.elasticsearch_client import ElasticsearchClient
from src.elasticsearch.query_builder import QueryBuilder, QueryFilters
from src.analysis.sentiment_analyzer import SentimentAnalyzer
from src.monitoring.monitor import SystemMonitor
from config import Config

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def demo_basic_usage():
    """Demostración básica del sistema."""
    print("=== DEMO: USO BÁSICO DEL SISTEMA ===\n")
    
    # 1. Inicializar componentes
    print("1. Inicializando componentes...")
    data_collector = DataCollector()
    etl_pipeline = ETLPipeline()
    es_client = ElasticsearchClient()
    sentiment_analyzer = SentimentAnalyzer()
    
    # 2. Recopilar datos de ejemplo
    print("2. Recopilando datos de ejemplo...")
    queries = ["python programming", "artificial intelligence"]
    
    collected_data = data_collector.collect_all_data(
        queries=queries,
        max_tweets=20,  # Pequeño para demo
        max_articles=10,
        save_to_file=True
    )
    
    print(f"   - Tweets recopilados: {len(collected_data.get('tweets', []))}")
    print(f"   - Artículos recopilados: {len(collected_data.get('news', []))}")
    
    # 3. Procesar datos
    print("3. Procesando datos con ETL...")
    processed_documents = etl_pipeline.process_mixed_data(collected_data)
    
    # Mostrar estadísticas de procesamiento
    processing_stats = etl_pipeline.get_processing_stats(processed_documents)
    print(f"   - Documentos procesados: {processing_stats['total_documents']}")
    print(f"   - Distribución de sentimientos: {processing_stats['sentiment_distribution']}")
    
    # 4. Cargar a Elasticsearch
    print("4. Cargando datos a Elasticsearch...")
    load_result = etl_pipeline.load_to_elasticsearch(processed_documents)
    print(f"   - Éxito: {load_result['success']}")
    print(f"   - Documentos cargados: {load_result.get('documents_loaded', 0)}")
    
    # 5. Realizar consultas
    print("5. Realizando consultas de ejemplo...")
    query_builder = QueryBuilder()
    
    # Consulta simple
    filters = QueryFilters(sentiment="positive")
    query = query_builder.build_sentiment_query(filters, size=5)
    
    results = es_client.search_documents(Config.TWEETS_INDEX, query)
    print(f"   - Documentos positivos encontrados: {results['hits']['total']['value']}")
    
    # 6. Análisis de sentimientos directo
    print("6. Análisis de sentimientos directo...")
    test_texts = [
        "I love this new technology!",
        "This is terrible and disappointing.",
        "The weather is okay today."
    ]
    
    for text in test_texts:
        sentiment = sentiment_analyzer.analyze_text(text, method='combined')
        print(f"   - '{text}' -> {sentiment['sentiment']} (confianza: {sentiment['confidence']:.3f})")
    
    print("\n=== DEMO BÁSICO COMPLETADO ===\n")

def demo_advanced_queries():
    """Demostración de consultas avanzadas."""
    print("=== DEMO: CONSULTAS AVANZADAS ===\n")
    
    es_client = ElasticsearchClient()
    query_builder = QueryBuilder()
    
    # 1. Agregaciones de sentimientos
    print("1. Agregaciones de sentimientos...")
    filters = QueryFilters()
    sentiment_query = query_builder.build_aggregation_query(filters, "sentiment_distribution")
    
    try:
        results = es_client.search_documents(Config.TWEETS_INDEX, sentiment_query)
        if 'aggregations' in results:
            sentiment_dist = results['aggregations']['sentiment_distribution']
            print("   Distribución de sentimientos:")
            for bucket in sentiment_dist['buckets']:
                print(f"     - {bucket['key']}: {bucket['doc_count']} documentos")
    except Exception as e:
        print(f"   Error: {e}")
    
    # 2. Análisis temporal
    print("\n2. Análisis temporal...")
    time_query = query_builder.build_aggregation_query(filters, "time_series")
    
    try:
        results = es_client.search_documents(Config.TWEETS_INDEX, time_query)
        if 'aggregations' in results:
            time_series = results['aggregations']['sentiment_over_time']
            print(f"   Períodos analizados: {len(time_series['buckets'])}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # 3. Top autores
    print("\n3. Top autores...")
    author_query = query_builder.build_aggregation_query(filters, "author_stats")
    
    try:
        results = es_client.search_documents(Config.TWEETS_INDEX, author_query)
        if 'aggregations' in results:
            top_authors = results['aggregations']['top_authors']
            print("   Top 5 autores:")
            for i, bucket in enumerate(top_authors['buckets'][:5]):
                print(f"     {i+1}. {bucket['key']}: {bucket['doc_count']} documentos")
    except Exception as e:
        print(f"   Error: {e}")
    
    # 4. Búsqueda con filtros múltiples
    print("\n4. Búsqueda con filtros múltiples...")
    complex_filters = QueryFilters(
        sentiment="positive",
        source="twitter",
        text_query="python"
    )
    
    complex_query = query_builder.build_sentiment_query(complex_filters, size=3)
    
    try:
        results = es_client.search_documents(Config.TWEETS_INDEX, complex_query)
        print(f"   Documentos encontrados: {results['hits']['total']['value']}")
        
        for i, hit in enumerate(results['hits']['hits'][:2]):
            doc = hit['_source']
            print(f"     {i+1}. {doc.get('text', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   Error: {e}")
    
    # 5. Paginación con search_after
    print("\n5. Paginación eficiente...")
    pagination_query = query_builder.build_search_after_query(filters, size=5)
    
    try:
        results = es_client.search_documents(Config.TWEETS_INDEX, pagination_query)
        print(f"   Documentos en primera página: {len(results['hits']['hits'])}")
        
        if results['hits']['hits']:
            last_hit = results['hits']['hits'][-1]
            search_after = last_hit['sort']
            print(f"   Search after: {search_after}")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n=== DEMO DE CONSULTAS AVANZADAS COMPLETADO ===\n")

def demo_monitoring():
    """Demostración del sistema de monitoreo."""
    print("=== DEMO: SISTEMA DE MONITOREO ===\n")
    
    monitor = SystemMonitor()
    
    # 1. Salud del clúster
    print("1. Salud del clúster...")
    cluster_health = monitor.get_cluster_health()
    if cluster_health:
        print(f"   - Estado: {cluster_health['status']}")
        print(f"   - Nodos: {cluster_health['number_of_nodes']}")
        print(f"   - Shards activos: {cluster_health['active_shards']}")
    else:
        print("   - Error al obtener salud del clúster")
    
    # 2. Métricas del sistema
    print("\n2. Métricas del sistema...")
    system_metrics = monitor.get_system_metrics()
    if system_metrics:
        print(f"   - CPU: {system_metrics.get('cpu_percent', 0):.1f}%")
        print(f"   - Memoria: {system_metrics.get('memory_percent', 0):.1f}%")
        print(f"   - Disco: {system_metrics.get('disk_usage', 0):.1f}%")
    else:
        print("   - Error al obtener métricas del sistema")
    
    # 3. Métricas de sentimientos
    print("\n3. Métricas de sentimientos...")
    sentiment_metrics = monitor.get_sentiment_metrics()
    if sentiment_metrics:
        for index_name, metrics in sentiment_metrics.items():
            print(f"   - {index_name}: {metrics['total_docs']} documentos")
            for sentiment, count in metrics['sentiment_distribution'].items():
                print(f"     {sentiment}: {count}")
    else:
        print("   - Error al obtener métricas de sentimientos")
    
    # 4. Calidad de datos
    print("\n4. Calidad de datos...")
    data_quality = monitor.get_data_quality_metrics()
    if data_quality:
        for index_name, quality in data_quality.items():
            print(f"   - {index_name}:")
            print(f"     Cobertura de sentimientos: {quality['sentiment_coverage']:.1f}%")
            print(f"     Cobertura de texto: {quality['text_coverage']:.1f}%")
    else:
        print("   - Error al obtener métricas de calidad")
    
    # 5. Ejecutar ciclo completo de monitoreo
    print("\n5. Ejecutando ciclo completo de monitoreo...")
    monitoring_data, alerts = monitor.run_monitoring_cycle()
    
    print(f"   - Datos recopilados: {len(monitoring_data)} métricas")
    print(f"   - Alertas generadas: {len(alerts)}")
    
    if alerts:
        print("   Alertas:")
        for alert in alerts:
            print(f"     [{alert['level'].upper()}] {alert['message']}")
    
    print("\n=== DEMO DE MONITOREO COMPLETADO ===\n")

def demo_trending_analysis():
    """Demostración de análisis de temas trending."""
    print("=== DEMO: ANÁLISIS DE TEMAS TRENDING ===\n")
    
    data_collector = DataCollector()
    etl_pipeline = ETLPipeline()
    
    # 1. Recopilar datos trending
    print("1. Recopilando datos de temas trending...")
    trending_data = data_collector.collect_trending_data(
        max_tweets_per_topic=5,  # Pequeño para demo
        max_articles_per_topic=3
    )
    
    print(f"   - Tweets trending: {len(trending_data.get('tweets', []))}")
    print(f"   - Artículos trending: {len(trending_data.get('news', []))}")
    
    # 2. Procesar y analizar
    print("2. Procesando datos trending...")
    result = etl_pipeline.process_and_load(trending_data)
    
    print(f"   - Éxito: {result['success']}")
    print(f"   - Documentos procesados: {result.get('documents_processed', 0)}")
    
    print("\n=== DEMO DE ANÁLISIS TRENDING COMPLETADO ===\n")

def main():
    """Función principal del demo."""
    print("SISTEMA DE ANÁLISIS DE SENTIMIENTOS - DEMO COMPLETO")
    print("=" * 60)
    
    try:
        # Ejecutar demos
        demo_basic_usage()
        demo_advanced_queries()
        demo_monitoring()
        demo_trending_analysis()
        
        print("=" * 60)
        print("¡TODOS LOS DEMOS COMPLETADOS EXITOSAMENTE!")
        print("\nCaracterísticas demostradas:")
        print("✓ Ingesta de datos de múltiples fuentes")
        print("✓ Procesamiento ETL con análisis de sentimientos")
        print("✓ Almacenamiento en Elasticsearch")
        print("✓ Consultas avanzadas y agregaciones")
        print("✓ Paginación eficiente")
        print("✓ Monitoreo del sistema")
        print("✓ Análisis de temas trending")
        
    except Exception as e:
        logger.error(f"Error en el demo: {e}")
        print(f"\nError en el demo: {e}")
        print("Verifique que Elasticsearch esté ejecutándose y las APIs estén configuradas.")

if __name__ == "__main__":
    main()
