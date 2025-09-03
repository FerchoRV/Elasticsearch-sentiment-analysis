"""
Módulo para análisis de sentimientos usando múltiples librerías.
"""
import logging
from typing import Dict, List, Optional, Tuple
import re
import string
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    """Clase para análisis de sentimientos usando múltiples métodos."""
    
    def __init__(self):
        """Inicializar los analizadores de sentimientos."""
        self.vader_analyzer = SentimentIntensityAnalyzer()
        
        # Configurar VADER para español (parcial)
        self._configure_vader_for_spanish()
        
        # Palabras de sentimiento en español
        self.spanish_positive_words = {
            'bueno', 'excelente', 'fantástico', 'maravilloso', 'increíble', 'genial',
            'perfecto', 'hermoso', 'bonito', 'lindo', 'agradable', 'positivo',
            'feliz', 'contento', 'alegre', 'satisfecho', 'orgulloso', 'emocionado',
            'amor', 'adoro', 'me gusta', 'encanta', 'fascina', 'impresiona',
            'recomiendo', 'apoyo', 'felicito', 'felicitaciones', 'éxito', 'triunfo',
            'victoria', 'ganancia', 'progreso', 'mejora', 'avance', 'desarrollo'
        }
        
        self.spanish_negative_words = {
            'malo', 'terrible', 'horrible', 'pésimo', 'desastroso', 'catastrófico',
            'odio', 'detesto', 'desagrada', 'molesta', 'irrita', 'enfada',
            'triste', 'deprimido', 'angustiado', 'preocupado', 'nervioso', 'ansioso',
            'miedo', 'terror', 'pánico', 'desesperación', 'frustración', 'ira',
            'problema', 'error', 'fallo', 'fracaso', 'pérdida', 'decepción',
            'crítico', 'negativo', 'mal', 'peor', 'terrible', 'horroroso'
        }
    
    def _configure_vader_for_spanish(self):
        """Configurar VADER para mejor detección en español."""
        # Agregar palabras en español al léxico de VADER
        spanish_lexicon = {
            'bueno': 2.0, 'excelente': 3.0, 'fantástico': 3.0, 'maravilloso': 3.0,
            'increíble': 3.0, 'genial': 2.5, 'perfecto': 3.0, 'hermoso': 2.5,
            'malo': -2.0, 'terrible': -3.0, 'horrible': -3.0, 'pésimo': -3.0,
            'odio': -3.0, 'detesto': -2.5, 'triste': -2.0, 'deprimido': -2.5,
            'feliz': 2.5, 'contento': 2.0, 'alegre': 2.0, 'satisfecho': 2.0,
            'amor': 3.0, 'adoro': 2.5, 'encanta': 2.5, 'fascina': 2.0
        }
        
        for word, score in spanish_lexicon.items():
            self.vader_analyzer.lexicon[word] = score
    
    def analyze_text(self, text: str, method: str = 'combined') -> Dict:
        """
        Analizar el sentimiento de un texto.
        
        Args:
            text: Texto a analizar
            method: Método de análisis ('textblob', 'vader', 'combined', 'spanish')
            
        Returns:
            Diccionario con resultados del análisis
        """
        if not text or not text.strip():
            return self._get_neutral_result()
        
        # Limpiar texto
        cleaned_text = self._clean_text(text)
        
        if method == 'textblob':
            return self._analyze_with_textblob(cleaned_text)
        elif method == 'vader':
            return self._analyze_with_vader(cleaned_text)
        elif method == 'spanish':
            return self._analyze_spanish_sentiment(cleaned_text)
        elif method == 'combined':
            return self._analyze_combined(cleaned_text)
        else:
            raise ValueError(f"Método no válido: {method}")
    
    def _clean_text(self, text: str) -> str:
        """
        Limpiar texto para análisis.
        
        Args:
            text: Texto original
            
        Returns:
            Texto limpio
        """
        # Convertir a minúsculas
        text = text.lower()
        
        # Remover URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remover menciones de usuario
        text = re.sub(r'@\w+', '', text)
        
        # Remover hashtags (pero mantener el texto)
        text = re.sub(r'#(\w+)', r'\1', text)
        
        # Remover caracteres especiales excesivos
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Remover espacios múltiples
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def _analyze_with_textblob(self, text: str) -> Dict:
        """
        Analizar sentimiento usando TextBlob.
        
        Args:
            text: Texto limpio
            
        Returns:
            Resultado del análisis
        """
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity
            subjectivity = blob.sentiment.subjectivity
            
            # Clasificar sentimiento
            if polarity > 0.1:
                sentiment = 'positive'
            elif polarity < -0.1:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
            
            return {
                'sentiment': sentiment,
                'polarity': polarity,
                'subjectivity': subjectivity,
                'confidence': abs(polarity),
                'method': 'textblob'
            }
            
        except Exception as e:
            logger.error(f"Error en análisis TextBlob: {e}")
            return self._get_neutral_result()
    
    def _analyze_with_vader(self, text: str) -> Dict:
        """
        Analizar sentimiento usando VADER.
        
        Args:
            text: Texto limpio
            
        Returns:
            Resultado del análisis
        """
        try:
            scores = self.vader_analyzer.polarity_scores(text)
            
            # Clasificar sentimiento
            if scores['compound'] >= 0.05:
                sentiment = 'positive'
            elif scores['compound'] <= -0.05:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
            
            return {
                'sentiment': sentiment,
                'compound': scores['compound'],
                'positive': scores['pos'],
                'negative': scores['neg'],
                'neutral': scores['neu'],
                'confidence': abs(scores['compound']),
                'method': 'vader'
            }
            
        except Exception as e:
            logger.error(f"Error en análisis VADER: {e}")
            return self._get_neutral_result()
    
    def _analyze_spanish_sentiment(self, text: str) -> Dict:
        """
        Analizar sentimiento específico para español.
        
        Args:
            text: Texto limpio
            
        Returns:
            Resultado del análisis
        """
        try:
            words = text.split()
            positive_count = 0
            negative_count = 0
            
            for word in words:
                if word in self.spanish_positive_words:
                    positive_count += 1
                elif word in self.spanish_negative_words:
                    negative_count += 1
            
            total_sentiment_words = positive_count + negative_count
            
            if total_sentiment_words == 0:
                return self._get_neutral_result()
            
            positive_ratio = positive_count / total_sentiment_words
            negative_ratio = negative_count / total_sentiment_words
            
            if positive_ratio > negative_ratio:
                sentiment = 'positive'
                confidence = positive_ratio
            elif negative_ratio > positive_ratio:
                sentiment = 'negative'
                confidence = negative_ratio
            else:
                sentiment = 'neutral'
                confidence = 0.5
            
            return {
                'sentiment': sentiment,
                'positive_count': positive_count,
                'negative_count': negative_count,
                'positive_ratio': positive_ratio,
                'negative_ratio': negative_ratio,
                'confidence': confidence,
                'method': 'spanish'
            }
            
        except Exception as e:
            logger.error(f"Error en análisis español: {e}")
            return self._get_neutral_result()
    
    def _analyze_combined(self, text: str) -> Dict:
        """
        Análisis combinado usando múltiples métodos.
        
        Args:
            text: Texto limpio
            
        Returns:
            Resultado del análisis combinado
        """
        try:
            # Obtener análisis de cada método
            textblob_result = self._analyze_with_textblob(text)
            vader_result = self._analyze_with_vader(text)
            spanish_result = self._analyze_spanish_sentiment(text)
            
            # Ponderar resultados
            sentiments = []
            confidences = []
            
            # TextBlob (peso 0.3)
            sentiments.append(textblob_result['sentiment'])
            confidences.append(textblob_result['confidence'] * 0.3)
            
            # VADER (peso 0.4)
            sentiments.append(vader_result['sentiment'])
            confidences.append(vader_result['confidence'] * 0.4)
            
            # Español (peso 0.3)
            sentiments.append(spanish_result['sentiment'])
            confidences.append(spanish_result['confidence'] * 0.3)
            
            # Determinar sentimiento final
            positive_votes = sentiments.count('positive')
            negative_votes = sentiments.count('negative')
            neutral_votes = sentiments.count('neutral')
            
            if positive_votes > negative_votes and positive_votes > neutral_votes:
                final_sentiment = 'positive'
            elif negative_votes > positive_votes and negative_votes > neutral_votes:
                final_sentiment = 'negative'
            else:
                final_sentiment = 'neutral'
            
            # Calcular confianza promedio ponderada
            final_confidence = sum(confidences) / len(confidences)
            
            return {
                'sentiment': final_sentiment,
                'confidence': final_confidence,
                'method': 'combined',
                'textblob': textblob_result,
                'vader': vader_result,
                'spanish': spanish_result,
                'votes': {
                    'positive': positive_votes,
                    'negative': negative_votes,
                    'neutral': neutral_votes
                }
            }
            
        except Exception as e:
            logger.error(f"Error en análisis combinado: {e}")
            return self._get_neutral_result()
    
    def _get_neutral_result(self) -> Dict:
        """Obtener resultado neutral por defecto."""
        return {
            'sentiment': 'neutral',
            'confidence': 0.0,
            'method': 'default'
        }
    
    def analyze_batch(self, texts: List[str], method: str = 'combined') -> List[Dict]:
        """
        Analizar múltiples textos en lote.
        
        Args:
            texts: Lista de textos
            method: Método de análisis
            
        Returns:
            Lista de resultados
        """
        results = []
        for text in texts:
            result = self.analyze_text(text, method)
            results.append(result)
        
        return results
    
    def get_sentiment_distribution(self, results: List[Dict]) -> Dict:
        """
        Obtener distribución de sentimientos.
        
        Args:
            results: Lista de resultados de análisis
            
        Returns:
            Distribución de sentimientos
        """
        sentiments = [result['sentiment'] for result in results]
        
        distribution = {
            'positive': sentiments.count('positive'),
            'negative': sentiments.count('negative'),
            'neutral': sentiments.count('neutral'),
            'total': len(sentiments)
        }
        
        # Calcular porcentajes
        if distribution['total'] > 0:
            distribution['positive_percentage'] = (distribution['positive'] / distribution['total']) * 100
            distribution['negative_percentage'] = (distribution['negative'] / distribution['total']) * 100
            distribution['neutral_percentage'] = (distribution['neutral'] / distribution['total']) * 100
        
        return distribution
    
    def get_confidence_stats(self, results: List[Dict]) -> Dict:
        """
        Obtener estadísticas de confianza.
        
        Args:
            results: Lista de resultados de análisis
            
        Returns:
            Estadísticas de confianza
        """
        confidences = [result['confidence'] for result in results]
        
        if not confidences:
            return {}
        
        return {
            'mean': np.mean(confidences),
            'median': np.median(confidences),
            'std': np.std(confidences),
            'min': np.min(confidences),
            'max': np.max(confidences)
        }
