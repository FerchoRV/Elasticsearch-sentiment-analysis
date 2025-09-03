"""
Script de inicio rápido para el sistema de análisis de sentimientos.
"""
import os
import sys
import logging
import subprocess
from datetime import datetime

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_requirements():
    """Verificar que los requisitos estén instalados."""
    logger.info("Verificando requisitos...")
    
    try:
        import elasticsearch
        import tweepy
        import requests
        import pandas
        import numpy
        import matplotlib
        import seaborn
        import plotly
        import dash
        import textblob
        import vaderSentiment
        logger.info("✓ Todas las dependencias están instaladas")
        return True
    except ImportError as e:
        logger.error(f"✗ Dependencia faltante: {e}")
        logger.info("Ejecute: pip install -r requirements.txt")
        return False

def check_elasticsearch():
    """Verificar que Elasticsearch esté ejecutándose."""
    logger.info("Verificando Elasticsearch...")
    
    try:
        from src.elasticsearch.elasticsearch_client import ElasticsearchClient
        client = ElasticsearchClient()
        info = client.client.info()
        logger.info(f"✓ Elasticsearch ejecutándose: {info['version']['number']}")
        return True
    except Exception as e:
        logger.error(f"✗ Elasticsearch no disponible: {e}")
        logger.info("Inicie Elasticsearch con: docker-compose up -d")
        return False

def check_config():
    """Verificar configuración."""
    logger.info("Verificando configuración...")
    
    if not os.path.exists('.env'):
        logger.warning("⚠ Archivo .env no encontrado")
        logger.info("Copie config.env.example a .env y configure sus credenciales")
        return False
    
    try:
        from config import Config
        
        # Verificar credenciales de Twitter
        if not Config.TWITTER_API_KEY:
            logger.warning("⚠ TWITTER_API_KEY no configurada")
        
        # Verificar credenciales de News API
        if not Config.NEWS_API_KEY:
            logger.warning("⚠ NEWS_API_KEY no configurada")
        
        logger.info("✓ Configuración verificada")
        return True
    except Exception as e:
        logger.error(f"✗ Error en configuración: {e}")
        return False

def start_elasticsearch():
    """Iniciar Elasticsearch y Kibana."""
    logger.info("Iniciando Elasticsearch y Kibana...")
    
    try:
        subprocess.run(["docker-compose", "up", "-d"], check=True)
        logger.info("✓ Elasticsearch y Kibana iniciados")
        return True
    except subprocess.CalledProcessError:
        logger.error("✗ Error al iniciar Docker Compose")
        return False
    except FileNotFoundError:
        logger.error("✗ Docker Compose no encontrado")
        return False

def run_demo():
    """Ejecutar demo del sistema."""
    logger.info("Ejecutando demo del sistema...")
    
    try:
        from examples.demo_usage import demo_basic_usage
        demo_basic_usage()
        logger.info("✓ Demo ejecutado exitosamente")
        return True
    except Exception as e:
        logger.error(f"✗ Error en demo: {e}")
        return False

def setup_kibana():
    """Configurar dashboards de Kibana."""
    logger.info("Configurando dashboards de Kibana...")
    
    try:
        from kibana_dashboard_setup import setup_kibana_dashboards
        if setup_kibana_dashboards():
            logger.info("✓ Dashboards de Kibana configurados")
            return True
        else:
            logger.warning("⚠ Error al configurar dashboards de Kibana")
            return False
    except Exception as e:
        logger.error(f"✗ Error al configurar Kibana: {e}")
        return False

def start_dashboard():
    """Iniciar dashboard web."""
    logger.info("Iniciando dashboard web...")
    
    try:
        from src.visualization.dashboard import create_dashboard
        dashboard = create_dashboard()
        logger.info("✓ Dashboard web iniciado en http://localhost:8050")
        dashboard.run(debug=False, port=8050)
        return True
    except Exception as e:
        logger.error(f"✗ Error al iniciar dashboard: {e}")
        return False

def main():
    """Función principal de inicio rápido."""
    print("=" * 60)
    print("SISTEMA DE ANÁLISIS DE SENTIMIENTOS - INICIO RÁPIDO")
    print("=" * 60)
    
    # Verificaciones iniciales
    if not check_requirements():
        return
    
    if not check_config():
        logger.info("Configure sus credenciales en .env antes de continuar")
        return
    
    # Verificar/iniciar Elasticsearch
    if not check_elasticsearch():
        logger.info("Intentando iniciar Elasticsearch...")
        if not start_elasticsearch():
            logger.error("No se pudo iniciar Elasticsearch. Verifique Docker.")
            return
        
        # Esperar a que Elasticsearch esté listo
        import time
        logger.info("Esperando a que Elasticsearch esté listo...")
        time.sleep(30)
        
        if not check_elasticsearch():
            logger.error("Elasticsearch no está disponible después del inicio")
            return
    
    # Menú de opciones
    while True:
        print("\n" + "=" * 40)
        print("OPCIONES DISPONIBLES:")
        print("=" * 40)
        print("1. Ejecutar demo básico")
        print("2. Configurar dashboards de Kibana")
        print("3. Iniciar dashboard web")
        print("4. Ejecutar monitoreo del sistema")
        print("5. Recopilar datos de ejemplo")
        print("6. Salir")
        print("=" * 40)
        
        choice = input("Seleccione una opción (1-6): ").strip()
        
        if choice == "1":
            run_demo()
        
        elif choice == "2":
            setup_kibana()
        
        elif choice == "3":
            start_dashboard()
        
        elif choice == "4":
            try:
                from src.monitoring.monitor import SystemMonitor
                monitor = SystemMonitor()
                monitoring_data, alerts = monitor.run_monitoring_cycle()
                print(f"Monitoreo completado - {len(alerts)} alertas generadas")
            except Exception as e:
                logger.error(f"Error en monitoreo: {e}")
        
        elif choice == "5":
            try:
                from src.data_ingestion.data_collector import DataCollector
                from src.etl.pipeline import ETLPipeline
                
                data_collector = DataCollector()
                etl_pipeline = ETLPipeline()
                
                queries = ["python programming", "artificial intelligence"]
                collected_data = data_collector.collect_all_data(
                    queries=queries,
                    max_tweets=50,
                    max_articles=25
                )
                
                result = etl_pipeline.process_and_load(collected_data)
                print(f"Recopilación completada - {result.get('documents_processed', 0)} documentos procesados")
                
            except Exception as e:
                logger.error(f"Error en recopilación: {e}")
        
        elif choice == "6":
            print("¡Hasta luego!")
            break
        
        else:
            print("Opción no válida. Intente de nuevo.")

if __name__ == "__main__":
    main()
