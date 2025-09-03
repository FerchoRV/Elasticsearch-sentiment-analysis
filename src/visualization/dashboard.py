"""
Dashboard web interactivo para análisis de sentimientos.
"""
import dash
from dash import dcc, html, Input, Output, callback
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

from ..elasticsearch.elasticsearch_client import ElasticsearchClient
from ..elasticsearch.query_builder import QueryBuilder, QueryFilters
from config import Config

class SentimentDashboard:
    """Dashboard web para análisis de sentimientos."""
    
    def __init__(self):
        """Inicializar el dashboard."""
        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
        self.es_client = ElasticsearchClient()
        self.query_builder = QueryBuilder()
        
        self.setup_layout()
        self.setup_callbacks()
    
    def setup_layout(self):
        """Configurar el layout del dashboard."""
        self.app.layout = dbc.Container([
            # Header
            dbc.Row([
                dbc.Col([
                    html.H1("Sistema de Análisis de Sentimientos", 
                           className="text-center mb-4"),
                    html.P("Dashboard interactivo para análisis de sentimientos en redes sociales",
                          className="text-center text-muted mb-4")
                ])
            ]),
            
            # Filtros
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Filtros"),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Fuente:"),
                                    dcc.Dropdown(
                                        id='source-filter',
                                        options=[
                                            {'label': 'Todas', 'value': 'all'},
                                            {'label': 'Twitter', 'value': 'twitter'},
                                            {'label': 'Noticias', 'value': 'news'}
                                        ],
                                        value='all'
                                    )
                                ], width=6),
                                dbc.Col([
                                    html.Label("Sentimiento:"),
                                    dcc.Dropdown(
                                        id='sentiment-filter',
                                        options=[
                                            {'label': 'Todos', 'value': 'all'},
                                            {'label': 'Positivo', 'value': 'positive'},
                                            {'label': 'Negativo', 'value': 'negative'},
                                            {'label': 'Neutral', 'value': 'neutral'}
                                        ],
                                        value='all'
                                    )
                                ], width=6)
                            ], className="mb-3"),
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Rango de fechas:"),
                                    dcc.DatePickerRange(
                                        id='date-range',
                                        start_date=datetime.now() - timedelta(days=7),
                                        end_date=datetime.now(),
                                        display_format='YYYY-MM-DD'
                                    )
                                ], width=6),
                                dbc.Col([
                                    html.Label("Búsqueda de texto:"),
                                    dbc.Input(
                                        id='text-search',
                                        placeholder="Buscar en el texto...",
                                        type="text"
                                    )
                                ], width=6)
                            ])
                        ])
                    ])
                ], width=12)
            ], className="mb-4"),
            
            # Métricas principales
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(id="total-docs", className="card-title"),
                            html.P("Total Documentos", className="card-text")
                        ])
                    ])
                ], width=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(id="positive-docs", className="card-title text-success"),
                            html.P("Positivos", className="card-text")
                        ])
                    ])
                ], width=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(id="negative-docs", className="card-title text-danger"),
                            html.P("Negativos", className="card-text")
                        ])
                    ])
                ], width=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(id="neutral-docs", className="card-title text-warning"),
                            html.P("Neutrales", className="card-text")
                        ])
                    ])
                ], width=3)
            ], className="mb-4"),
            
            # Gráficos principales
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Distribución de Sentimientos"),
                        dbc.CardBody([
                            dcc.Graph(id='sentiment-pie-chart')
                        ])
                    ])
                ], width=6),
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Sentimientos por Fuente"),
                        dbc.CardBody([
                            dcc.Graph(id='sentiment-by-source')
                        ])
                    ])
                ], width=6)
            ], className="mb-4"),
            
            # Análisis temporal
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Análisis Temporal"),
                        dbc.CardBody([
                            dcc.Graph(id='time-series-chart')
                        ])
                    ])
                ], width=12)
            ], className="mb-4"),
            
            # Top autores y hashtags
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Top Autores"),
                        dbc.CardBody([
                            dcc.Graph(id='top-authors-chart')
                        ])
                    ])
                ], width=6),
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Hashtags Populares"),
                        dbc.CardBody([
                            dcc.Graph(id='hashtags-chart')
                        ])
                    ])
                ], width=6)
            ], className="mb-4"),
            
            # Tabla de resultados
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Resultados Recientes"),
                        dbc.CardBody([
                            html.Div(id='results-table')
                        ])
                    ])
                ], width=12)
            ])
            
        ], fluid=True)
    
    def setup_callbacks(self):
        """Configurar callbacks del dashboard."""
        
        @self.app.callback(
            [Output('total-docs', 'children'),
             Output('positive-docs', 'children'),
             Output('negative-docs', 'children'),
             Output('neutral-docs', 'children')],
            [Input('source-filter', 'value'),
             Input('sentiment-filter', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('text-search', 'value')]
        )
        def update_metrics(source, sentiment, start_date, end_date, text_search):
            """Actualizar métricas principales."""
            try:
                # Construir filtros
                filters = QueryFilters()
                if source != 'all':
                    filters.source = source
                if sentiment != 'all':
                    filters.sentiment = sentiment
                if start_date and end_date:
                    filters.date_range = {
                        'start': start_date,
                        'end': end_date
                    }
                if text_search:
                    filters.text_query = text_search
                
                # Obtener agregaciones
                query = self.query_builder.build_aggregation_query(
                    filters, "comprehensive"
                )
                
                # Buscar en ambos índices
                total_docs = 0
                sentiment_counts = {'positive': 0, 'negative': 0, 'neutral': 0}
                
                for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                    try:
                        results = self.es_client.search_documents(index_name, query)
                        
                        if 'aggregations' in results:
                            # Contar total
                            total_docs += results['hits']['total']['value']
                            
                            # Contar sentimientos
                            if 'sentiment_distribution' in results['aggregations']:
                                for bucket in results['aggregations']['sentiment_distribution']['buckets']:
                                    sentiment_type = bucket['key']
                                    count = bucket['doc_count']
                                    if sentiment_type in sentiment_counts:
                                        sentiment_counts[sentiment_type] += count
                    except:
                        continue
                
                return (
                    f"{total_docs:,}",
                    f"{sentiment_counts['positive']:,}",
                    f"{sentiment_counts['negative']:,}",
                    f"{sentiment_counts['neutral']:,}"
                )
                
            except Exception as e:
                return "Error", "Error", "Error", "Error"
        
        @self.app.callback(
            Output('sentiment-pie-chart', 'figure'),
            [Input('source-filter', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date')]
        )
        def update_sentiment_pie(source, start_date, end_date):
            """Actualizar gráfico de pastel de sentimientos."""
            try:
                filters = QueryFilters()
                if source != 'all':
                    filters.source = source
                if start_date and end_date:
                    filters.date_range = {'start': start_date, 'end': end_date}
                
                query = self.query_builder.build_aggregation_query(
                    filters, "sentiment_distribution"
                )
                
                sentiment_data = []
                for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                    try:
                        results = self.es_client.search_documents(index_name, query)
                        if 'aggregations' in results:
                            for bucket in results['aggregations']['sentiment_distribution']['buckets']:
                                sentiment_data.append({
                                    'sentiment': bucket['key'],
                                    'count': bucket['doc_count']
                                })
                    except:
                        continue
                
                if sentiment_data:
                    df = pd.DataFrame(sentiment_data)
                    df = df.groupby('sentiment')['count'].sum().reset_index()
                    
                    colors = {'positive': '#28a745', 'negative': '#dc3545', 'neutral': '#ffc107'}
                    fig = px.pie(df, values='count', names='sentiment', 
                                title='Distribución de Sentimientos',
                                color='sentiment',
                                color_discrete_map=colors)
                    return fig
                else:
                    return go.Figure()
                    
            except Exception as e:
                return go.Figure()
        
        @self.app.callback(
            Output('sentiment-by-source', 'figure'),
            [Input('date-range', 'start_date'),
             Input('date-range', 'end_date')]
        )
        def update_sentiment_by_source(start_date, end_date):
            """Actualizar gráfico de sentimientos por fuente."""
            try:
                filters = QueryFilters()
                if start_date and end_date:
                    filters.date_range = {'start': start_date, 'end': end_date}
                
                query = self.query_builder.build_aggregation_query(
                    filters, "sentiment_distribution"
                )
                
                data = []
                for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                    source_name = 'Twitter' if 'tweets' in index_name else 'Noticias'
                    try:
                        results = self.es_client.search_documents(index_name, query)
                        if 'aggregations' in results:
                            for bucket in results['aggregations']['sentiment_distribution']['buckets']:
                                data.append({
                                    'source': source_name,
                                    'sentiment': bucket['key'],
                                    'count': bucket['doc_count']
                                })
                    except:
                        continue
                
                if data:
                    df = pd.DataFrame(data)
                    fig = px.bar(df, x='sentiment', y='count', color='source',
                               title='Sentimientos por Fuente',
                               barmode='group')
                    return fig
                else:
                    return go.Figure()
                    
            except Exception as e:
                return go.Figure()
        
        @self.app.callback(
            Output('time-series-chart', 'figure'),
            [Input('source-filter', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date')]
        )
        def update_time_series(source, start_date, end_date):
            """Actualizar gráfico de series temporales."""
            try:
                filters = QueryFilters()
                if source != 'all':
                    filters.source = source
                if start_date and end_date:
                    filters.date_range = {'start': start_date, 'end': end_date}
                
                query = self.query_builder.build_aggregation_query(
                    filters, "time_series"
                )
                
                time_data = []
                for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                    try:
                        results = self.es_client.search_documents(index_name, query)
                        if 'aggregations' in results and 'sentiment_over_time' in results['aggregations']:
                            for bucket in results['aggregations']['sentiment_over_time']['buckets']:
                                timestamp = bucket['key_as_string']
                                for sentiment_bucket in bucket['sentiment_breakdown']['buckets']:
                                    time_data.append({
                                        'timestamp': timestamp,
                                        'sentiment': sentiment_bucket['key'],
                                        'count': sentiment_bucket['doc_count']
                                    })
                    except:
                        continue
                
                if time_data:
                    df = pd.DataFrame(time_data)
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                    
                    fig = px.line(df, x='timestamp', y='count', color='sentiment',
                                 title='Evolución de Sentimientos en el Tiempo')
                    return fig
                else:
                    return go.Figure()
                    
            except Exception as e:
                return go.Figure()
        
        @self.app.callback(
            Output('top-authors-chart', 'figure'),
            [Input('source-filter', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date')]
        )
        def update_top_authors(source, start_date, end_date):
            """Actualizar gráfico de top autores."""
            try:
                filters = QueryFilters()
                if source != 'all':
                    filters.source = source
                if start_date and end_date:
                    filters.date_range = {'start': start_date, 'end': end_date}
                
                query = self.query_builder.build_aggregation_query(
                    filters, "author_stats"
                )
                
                author_data = []
                for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                    try:
                        results = self.es_client.search_documents(index_name, query)
                        if 'aggregations' in results and 'top_authors' in results['aggregations']:
                            for bucket in results['aggregations']['top_authors']['buckets'][:10]:
                                author_data.append({
                                    'author': bucket['key'],
                                    'count': bucket['doc_count']
                                })
                    except:
                        continue
                
                if author_data:
                    df = pd.DataFrame(author_data)
                    df = df.groupby('author')['count'].sum().reset_index()
                    df = df.sort_values('count', ascending=True).tail(10)
                    
                    fig = px.bar(df, x='count', y='author', orientation='h',
                               title='Top 10 Autores')
                    return fig
                else:
                    return go.Figure()
                    
            except Exception as e:
                return go.Figure()
        
        @self.app.callback(
            Output('hashtags-chart', 'figure'),
            [Input('date-range', 'start_date'),
             Input('date-range', 'end_date')]
        )
        def update_hashtags(start_date, end_date):
            """Actualizar gráfico de hashtags."""
            try:
                filters = QueryFilters()
                if start_date and end_date:
                    filters.date_range = {'start': start_date, 'end': end_date}
                
                query = self.query_builder.build_aggregation_query(
                    filters, "hashtag_analysis"
                )
                
                hashtag_data = []
                try:
                    results = self.es_client.search_documents(Config.TWEETS_INDEX, query)
                    if 'aggregations' in results and 'popular_hashtags' in results['aggregations']:
                        for bucket in results['aggregations']['popular_hashtags']['buckets'][:15]:
                            hashtag_data.append({
                                'hashtag': bucket['key'],
                                'count': bucket['doc_count']
                            })
                except:
                    pass
                
                if hashtag_data:
                    df = pd.DataFrame(hashtag_data)
                    fig = px.bar(df, x='count', y='hashtag', orientation='h',
                               title='Top 15 Hashtags')
                    return fig
                else:
                    return go.Figure()
                    
            except Exception as e:
                return go.Figure()
        
        @self.app.callback(
            Output('results-table', 'children'),
            [Input('source-filter', 'value'),
             Input('sentiment-filter', 'value'),
             Input('text-search', 'value')]
        )
        def update_results_table(source, sentiment, text_search):
            """Actualizar tabla de resultados."""
            try:
                filters = QueryFilters()
                if source != 'all':
                    filters.source = source
                if sentiment != 'all':
                    filters.sentiment = sentiment
                if text_search:
                    filters.text_query = text_search
                
                query = self.query_builder.build_sentiment_query(filters, size=10)
                
                results_data = []
                for index_name in [Config.TWEETS_INDEX, Config.NEWS_INDEX]:
                    try:
                        results = self.es_client.search_documents(index_name, query)
                        for hit in results['hits']['hits']:
                            doc = hit['_source']
                            results_data.append({
                                'id': doc.get('id', 'N/A'),
                                'text': doc.get('text', 'N/A')[:100] + '...',
                                'author': doc.get('author', 'N/A'),
                                'source': doc.get('source', 'N/A'),
                                'sentiment': doc.get('sentiment', {}).get('sentiment', 'N/A'),
                                'confidence': f"{doc.get('sentiment', {}).get('confidence', 0):.3f}",
                                'created_at': doc.get('created_at', 'N/A')[:10]
                            })
                    except:
                        continue
                
                if results_data:
                    df = pd.DataFrame(results_data)
                    table = dbc.Table.from_dataframe(
                        df, striped=True, bordered=True, hover=True, size='sm'
                    )
                    return table
                else:
                    return html.P("No se encontraron resultados")
                    
            except Exception as e:
                return html.P(f"Error: {str(e)}")
    
    def run(self, debug=True, port=8050):
        """Ejecutar el dashboard."""
        self.app.run_server(debug=debug, port=port)

def create_dashboard():
    """Crear y ejecutar el dashboard."""
    dashboard = SentimentDashboard()
    return dashboard

if __name__ == "__main__":
    dashboard = create_dashboard()
    dashboard.run()
