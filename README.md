# Sistema de Análisis de Sentimiento en Redes Sociales con Elasticsearch

Este proyecto implementa un sistema completo de análisis de sentimientos que recopila datos de redes sociales y noticias, los procesa mediante un pipeline ETL, y los almacena en Elasticsearch para análisis avanzado y visualización.

## Características Principales

- **Ingesta de Datos**: Recopilación de datos de Twitter y News API
- **Procesamiento ETL**: Transformación y limpieza de datos
- **Análisis de Sentimientos**: Clasificación automática usando TextBlob y VaderSentiment
- **Almacenamiento**: Elasticsearch con mappings optimizados
- **Consultas Avanzadas**: Filtros, agregaciones y paginación eficiente
- **Visualización**: Dashboards en Kibana y aplicaciones web

## Estructura del Proyecto

```
├── config.py                 # Configuración de la aplicación
├── config.env.example        # Variables de entorno de ejemplo
├── requirements.txt          # Dependencias de Python
├── src/
│   ├── data_ingestion/       # Módulos de ingesta de datos
│   ├── etl/                  # Pipeline ETL
│   ├── elasticsearch/        # Configuración y operaciones de ES
│   ├── analysis/             # Análisis de sentimientos
│   └── visualization/        # Dashboards y visualizaciones
├── notebooks/                # Jupyter notebooks para análisis
├── docker-compose.yml        # Configuración de Docker para ES y Kibana
└── README.md
```

## Instalación

### Opción 1: Inicio Rápido (Recomendado)

1. **Clonar el repositorio**:
   ```bash
   git clone <repository-url>
   cd analisis_sentimientos_elasticsearch
   ```

2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno**:
   ```bash
   cp config.env.example .env
   # Editar .env con tus credenciales de API
   ```

4. **Ejecutar inicio rápido**:
   ```bash
   python quick_start.py
   ```

### Opción 2: Instalación Manual

1. **Clonar el repositorio**:
   ```bash
   git clone <repository-url>
   cd analisis_sentimientos_elasticsearch
   ```

2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno**:
   ```bash
   cp config.env.example .env
   # Editar .env con tus credenciales de API
   ```

4. **Iniciar Elasticsearch y Kibana**:
   ```bash
   docker-compose up -d
   ```

5. **Verificar instalación**:
   ```bash
   python main.py
   ```

## Uso

### Inicio Rápido

```bash
# Ejecutar el sistema completo
python quick_start.py

# O ejecutar demo específico
python examples/demo_usage.py
```

### 1. Ingesta de Datos

```python
from src.data_ingestion.data_collector import DataCollector

# Recopilar datos de múltiples fuentes
collector = DataCollector()
data = collector.collect_all_data(
    queries=["python programming", "AI news"],
    max_tweets=100,
    max_articles=50
)
```

### 2. Procesamiento ETL

```python
from src.etl.pipeline import ETLPipeline

pipeline = ETLPipeline()
result = pipeline.process_and_load(data)
print(f"Documentos procesados: {result['documents_processed']}")
```

### 3. Análisis de Sentimientos

```python
from src.analysis.sentiment_analyzer import SentimentAnalyzer

analyzer = SentimentAnalyzer()
sentiment = analyzer.analyze_text("I love this new technology!", method='combined')
print(sentiment)  # {'sentiment': 'positive', 'confidence': 0.8}
```

### 4. Consultas Avanzadas

```python
from src.elasticsearch.query_builder import QueryBuilder, QueryFilters

query_builder = QueryBuilder()
filters = QueryFilters(
    sentiment="positive",
    source="twitter",
    date_range={"start": "2024-01-01", "end": "2024-01-31"}
)
results = query_builder.build_sentiment_query(filters)
```

### 5. Dashboard Web

```python
from src.visualization.dashboard import create_dashboard

dashboard = create_dashboard()
dashboard.run(port=8050)  # Disponible en http://localhost:8050
```

### 6. Monitoreo del Sistema

```python
from src.monitoring.monitor import SystemMonitor

monitor = SystemMonitor()
monitoring_data, alerts = monitor.run_monitoring_cycle()
print(f"Alertas: {len(alerts)}")
```

## APIs Requeridas

- **Twitter API**: Para recopilar tweets
- **News API**: Para recopilar artículos de noticias
- **Elasticsearch**: Para almacenamiento y búsqueda

## Configuración de Elasticsearch

El proyecto incluye mappings optimizados para:
- Búsqueda de texto completo
- Análisis de sentimientos
- Filtros por fecha y usuario
- Agregaciones complejas

## Visualización

- **Kibana Dashboards**: Para análisis exploratorio (http://localhost:5601)
- **Aplicación Web**: Dashboard interactivo con Dash/Plotly (http://localhost:8050)
- **Jupyter Notebooks**: Para análisis ad-hoc (`notebooks/sentiment_analysis_demo.ipynb`)

## Monitoreo

El sistema incluye:
- Logging estructurado
- Métricas de rendimiento del sistema
- Alertas de salud del clúster de Elasticsearch
- Monitoreo de la calidad de datos
- Dashboard de métricas en tiempo real

## Características Técnicas Demostradas

### Ingesta de Datos
- ✅ Integración con múltiples fuentes (Twitter API, News API)
- ✅ Manejo de rate limiting y errores
- ✅ Almacenamiento temporal de datos

### Procesamiento ETL
- ✅ Limpieza y normalización de texto
- ✅ Análisis de sentimientos con múltiples métodos (TextBlob, VADER, Español)
- ✅ Transformación de datos para Elasticsearch

### Elasticsearch
- ✅ Diseño de mappings optimizados
- ✅ Configuración de analizadores para español
- ✅ Índices especializados por tipo de contenido

### Consultas Avanzadas
- ✅ Filtros de rango para fechas
- ✅ Paginación eficiente con search_after
- ✅ Agregaciones complejas (distribución, temporal, autores)
- ✅ Consultas nested para hashtags y menciones

### Visualización
- ✅ Dashboards interactivos en Kibana
- ✅ Aplicación web con Dash/Plotly
- ✅ Notebooks de Jupyter para análisis exploratorio

### Monitoreo
- ✅ Salud del clúster de Elasticsearch
- ✅ Métricas del sistema (CPU, memoria, disco)
- ✅ Calidad de datos y cobertura de análisis
- ✅ Sistema de alertas automáticas

## Contribución

1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## Licencia

Este proyecto está bajo la Licencia MIT.
