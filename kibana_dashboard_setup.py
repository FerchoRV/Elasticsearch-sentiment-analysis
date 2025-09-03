"""
Script para configurar dashboards de Kibana.
"""
import json
import requests
import logging
from typing import Dict, List
from config import Config

logger = logging.getLogger(__name__)

class KibanaDashboardSetup:
    """Configurador de dashboards de Kibana."""
    
    def __init__(self):
        """Inicializar el configurador."""
        self.kibana_url = f"http://{Config.ELASTICSEARCH_HOST}:5601"
        self.headers = {
            'Content-Type': 'application/json',
            'kbn-xsrf': 'true'
        }
    
    def create_index_pattern(self, index_name: str) -> bool:
        """
        Crear patrón de índice en Kibana.
        
        Args:
            index_name: Nombre del índice
            
        Returns:
            True si se creó exitosamente
        """
        try:
            pattern_data = {
                "attributes": {
                    "title": f"{index_name}*",
                    "timeFieldName": "created_at"
                }
            }
            
            response = requests.post(
                f"{self.kibana_url}/api/saved_objects/index-pattern/{index_name}",
                headers=self.headers,
                json=pattern_data
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Patrón de índice creado: {index_name}")
                return True
            else:
                logger.error(f"Error al crear patrón de índice: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error al crear patrón de índice {index_name}: {e}")
            return False
    
    def create_visualization(self, viz_config: Dict) -> bool:
        """
        Crear visualización en Kibana.
        
        Args:
            viz_config: Configuración de la visualización
            
        Returns:
            True si se creó exitosamente
        """
        try:
            response = requests.post(
                f"{self.kibana_url}/api/saved_objects/visualization/{viz_config['id']}",
                headers=self.headers,
                json=viz_config
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Visualización creada: {viz_config['id']}")
                return True
            else:
                logger.error(f"Error al crear visualización: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error al crear visualización {viz_config['id']}: {e}")
            return False
    
    def create_dashboard(self, dashboard_config: Dict) -> bool:
        """
        Crear dashboard en Kibana.
        
        Args:
            dashboard_config: Configuración del dashboard
            
        Returns:
            True si se creó exitosamente
        """
        try:
            response = requests.post(
                f"{self.kibana_url}/api/saved_objects/dashboard/{dashboard_config['id']}",
                headers=self.headers,
                json=dashboard_config
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Dashboard creado: {dashboard_config['id']}")
                return True
            else:
                logger.error(f"Error al crear dashboard: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error al crear dashboard {dashboard_config['id']}: {e}")
            return False
    
    def setup_sentiment_dashboard(self) -> bool:
        """
        Configurar dashboard completo de análisis de sentimientos.
        
        Returns:
            True si se configuró exitosamente
        """
        try:
            # Crear patrones de índice
            self.create_index_pattern(Config.TWEETS_INDEX)
            self.create_index_pattern(Config.NEWS_INDEX)
            
            # Crear visualizaciones
            visualizations = self._get_sentiment_visualizations()
            for viz in visualizations:
                self.create_visualization(viz)
            
            # Crear dashboard
            dashboard = self._get_sentiment_dashboard()
            self.create_dashboard(dashboard)
            
            logger.info("Dashboard de análisis de sentimientos configurado exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error al configurar dashboard: {e}")
            return False
    
    def _get_sentiment_visualizations(self) -> List[Dict]:
        """Obtener configuraciones de visualizaciones."""
        return [
            {
                "id": "sentiment-distribution-pie",
                "type": "visualization",
                "attributes": {
                    "title": "Distribución de Sentimientos",
                    "visState": json.dumps({
                        "title": "Distribución de Sentimientos",
                        "type": "pie",
                        "params": {
                            "addTooltip": True,
                            "addLegend": True,
                            "legendPosition": "right",
                            "isDonut": True,
                            "labels": {
                                "show": True,
                                "values": True,
                                "last_level": True,
                                "truncate": 100
                            }
                        },
                        "aggs": [
                            {
                                "id": "1",
                                "type": "count",
                                "schema": "metric",
                                "params": {}
                            },
                            {
                                "id": "2",
                                "type": "terms",
                                "schema": "segment",
                                "params": {
                                    "field": "sentiment.sentiment",
                                    "size": 5,
                                    "order": "desc",
                                    "orderBy": "1"
                                }
                            }
                        ]
                    }),
                    "uiStateJSON": "{}",
                    "description": "Distribución de sentimientos en los datos",
                    "version": 1,
                    "kibanaSavedObjectMeta": {
                        "searchSourceJSON": json.dumps({
                            "index": Config.TWEETS_INDEX,
                            "query": {"match_all": {}},
                            "filter": []
                        })
                    }
                }
            },
            {
                "id": "sentiment-over-time",
                "type": "visualization",
                "attributes": {
                    "title": "Sentimientos en el Tiempo",
                    "visState": json.dumps({
                        "title": "Sentimientos en el Tiempo",
                        "type": "histogram",
                        "params": {
                            "grid": {"categoryLines": False, "style": {"color": "#eee"}},
                            "categoryAxes": [
                                {
                                    "id": "CategoryAxis-1",
                                    "type": "category",
                                    "position": "bottom",
                                    "show": True,
                                    "style": {},
                                    "scale": {"type": "linear"},
                                    "labels": {"show": True, "truncate": 100},
                                    "title": {}
                                }
                            ],
                            "valueAxes": [
                                {
                                    "id": "ValueAxis-1",
                                    "name": "LeftAxis-1",
                                    "type": "value",
                                    "position": "left",
                                    "show": True,
                                    "style": {},
                                    "scale": {"type": "linear", "mode": "normal"},
                                    "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 100},
                                    "title": {"text": "Count"}
                                }
                            ],
                            "seriesParams": [
                                {
                                    "show": True,
                                    "type": "histogram",
                                    "mode": "stacked",
                                    "data": {"label": "Count", "id": "1"},
                                    "valueAxis": "ValueAxis-1",
                                    "drawLinesBetweenPoints": True,
                                    "showCircles": True
                                }
                            ],
                            "addTooltip": True,
                            "addLegend": True,
                            "legendPosition": "right",
                            "times": [],
                            "addTimeMarker": False
                        },
                        "aggs": [
                            {
                                "id": "1",
                                "type": "count",
                                "schema": "metric",
                                "params": {}
                            },
                            {
                                "id": "2",
                                "type": "date_histogram",
                                "schema": "segment",
                                "params": {
                                    "field": "created_at",
                                    "interval": "auto",
                                    "customInterval": "2h",
                                    "min_doc_count": 1,
                                    "extended_bounds": {}
                                }
                            },
                            {
                                "id": "3",
                                "type": "terms",
                                "schema": "group",
                                "params": {
                                    "field": "sentiment.sentiment",
                                    "size": 5,
                                    "order": "desc",
                                    "orderBy": "1"
                                }
                            }
                        ]
                    }),
                    "uiStateJSON": "{}",
                    "description": "Evolución de sentimientos en el tiempo",
                    "version": 1,
                    "kibanaSavedObjectMeta": {
                        "searchSourceJSON": json.dumps({
                            "index": Config.TWEETS_INDEX,
                            "query": {"match_all": {}},
                            "filter": []
                        })
                    }
                }
            },
            {
                "id": "top-authors",
                "type": "visualization",
                "attributes": {
                    "title": "Top Autores",
                    "visState": json.dumps({
                        "title": "Top Autores",
                        "type": "histogram",
                        "params": {
                            "grid": {"categoryLines": False, "style": {"color": "#eee"}},
                            "categoryAxes": [
                                {
                                    "id": "CategoryAxis-1",
                                    "type": "category",
                                    "position": "bottom",
                                    "show": True,
                                    "style": {},
                                    "scale": {"type": "linear"},
                                    "labels": {"show": True, "truncate": 100},
                                    "title": {}
                                }
                            ],
                            "valueAxes": [
                                {
                                    "id": "ValueAxis-1",
                                    "name": "LeftAxis-1",
                                    "type": "value",
                                    "position": "left",
                                    "show": True,
                                    "style": {},
                                    "scale": {"type": "linear", "mode": "normal"},
                                    "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 100},
                                    "title": {"text": "Count"}
                                }
                            ],
                            "seriesParams": [
                                {
                                    "show": True,
                                    "type": "histogram",
                                    "mode": "normal",
                                    "data": {"label": "Count", "id": "1"},
                                    "valueAxis": "ValueAxis-1",
                                    "drawLinesBetweenPoints": True,
                                    "showCircles": True
                                }
                            ],
                            "addTooltip": True,
                            "addLegend": True,
                            "legendPosition": "right",
                            "times": [],
                            "addTimeMarker": False
                        },
                        "aggs": [
                            {
                                "id": "1",
                                "type": "count",
                                "schema": "metric",
                                "params": {}
                            },
                            {
                                "id": "2",
                                "type": "terms",
                                "schema": "segment",
                                "params": {
                                    "field": "author",
                                    "size": 10,
                                    "order": "desc",
                                    "orderBy": "1"
                                }
                            }
                        ]
                    }),
                    "uiStateJSON": "{}",
                    "description": "Autores más activos",
                    "version": 1,
                    "kibanaSavedObjectMeta": {
                        "searchSourceJSON": json.dumps({
                            "index": Config.TWEETS_INDEX,
                            "query": {"match_all": {}},
                            "filter": []
                        })
                    }
                }
            },
            {
                "id": "confidence-distribution",
                "type": "visualization",
                "attributes": {
                    "title": "Distribución de Confianza",
                    "visState": json.dumps({
                        "title": "Distribución de Confianza",
                        "type": "histogram",
                        "params": {
                            "grid": {"categoryLines": False, "style": {"color": "#eee"}},
                            "categoryAxes": [
                                {
                                    "id": "CategoryAxis-1",
                                    "type": "category",
                                    "position": "bottom",
                                    "show": True,
                                    "style": {},
                                    "scale": {"type": "linear"},
                                    "labels": {"show": True, "truncate": 100},
                                    "title": {}
                                }
                            ],
                            "valueAxes": [
                                {
                                    "id": "ValueAxis-1",
                                    "name": "LeftAxis-1",
                                    "type": "value",
                                    "position": "left",
                                    "show": True,
                                    "style": {},
                                    "scale": {"type": "linear", "mode": "normal"},
                                    "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 100},
                                    "title": {"text": "Count"}
                                }
                            ],
                            "seriesParams": [
                                {
                                    "show": True,
                                    "type": "histogram",
                                    "mode": "normal",
                                    "data": {"label": "Count", "id": "1"},
                                    "valueAxis": "ValueAxis-1",
                                    "drawLinesBetweenPoints": True,
                                    "showCircles": True
                                }
                            ],
                            "addTooltip": True,
                            "addLegend": True,
                            "legendPosition": "right",
                            "times": [],
                            "addTimeMarker": False
                        },
                        "aggs": [
                            {
                                "id": "1",
                                "type": "count",
                                "schema": "metric",
                                "params": {}
                            },
                            {
                                "id": "2",
                                "type": "histogram",
                                "schema": "segment",
                                "params": {
                                    "field": "sentiment.confidence",
                                    "interval": 0.1,
                                    "min_doc_count": 1,
                                    "extended_bounds": {}
                                }
                            }
                        ]
                    }),
                    "uiStateJSON": "{}",
                    "description": "Distribución de confianza en análisis",
                    "version": 1,
                    "kibanaSavedObjectMeta": {
                        "searchSourceJSON": json.dumps({
                            "index": Config.TWEETS_INDEX,
                            "query": {"match_all": {}},
                            "filter": []
                        })
                    }
                }
            }
        ]
    
    def _get_sentiment_dashboard(self) -> Dict:
        """Obtener configuración del dashboard principal."""
        return {
            "id": "sentiment-analysis-dashboard",
            "type": "dashboard",
            "attributes": {
                "title": "Dashboard de Análisis de Sentimientos",
                "description": "Dashboard completo para análisis de sentimientos en redes sociales",
                "panelsJSON": json.dumps([
                    {
                        "version": "7.15.0",
                        "type": "visualization",
                        "gridData": {
                            "x": 0,
                            "y": 0,
                            "w": 24,
                            "h": 15,
                            "i": "1"
                        },
                        "panelIndex": "1",
                        "embeddableConfig": {},
                        "panelRefName": "panel_1"
                    },
                    {
                        "version": "7.15.0",
                        "type": "visualization",
                        "gridData": {
                            "x": 24,
                            "y": 0,
                            "w": 24,
                            "h": 15,
                            "i": "2"
                        },
                        "panelIndex": "2",
                        "embeddableConfig": {},
                        "panelRefName": "panel_2"
                    },
                    {
                        "version": "7.15.0",
                        "type": "visualization",
                        "gridData": {
                            "x": 0,
                            "y": 15,
                            "w": 48,
                            "h": 15,
                            "i": "3"
                        },
                        "panelIndex": "3",
                        "embeddableConfig": {},
                        "panelRefName": "panel_3"
                    },
                    {
                        "version": "7.15.0",
                        "type": "visualization",
                        "gridData": {
                            "x": 0,
                            "y": 30,
                            "w": 24,
                            "h": 15,
                            "i": "4"
                        },
                        "panelIndex": "4",
                        "embeddableConfig": {},
                        "panelRefName": "panel_4"
                    },
                    {
                        "version": "7.15.0",
                        "type": "visualization",
                        "gridData": {
                            "x": 24,
                            "y": 30,
                            "w": 24,
                            "h": 15,
                            "i": "5"
                        },
                        "panelIndex": "5",
                        "embeddableConfig": {},
                        "panelRefName": "panel_5"
                    }
                ]),
                "optionsJSON": json.dumps({
                    "darkTheme": False,
                    "useMargins": True,
                    "syncColors": False,
                    "hidePanelTitles": False
                }),
                "version": 1,
                "timeRestore": False,
                "kibanaSavedObjectMeta": {
                    "searchSourceJSON": json.dumps({
                        "query": {"match_all": {}},
                        "filter": []
                    })
                }
            }
        }

def setup_kibana_dashboards():
    """Configurar dashboards de Kibana."""
    setup = KibanaDashboardSetup()
    return setup.setup_sentiment_dashboard()

if __name__ == "__main__":
    setup_kibana_dashboards()
