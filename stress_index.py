"""
📊 Servicio de cálculo de índice de estrés y análisis de patrones
"""
from collections import deque
from typing import List, Dict
from datetime import datetime
import logging

from core.utils.types import (
    NEGATIVE_EMOTIONS,
    NEUTRAL_EMOTIONS,
    POSITIVE_EMOTIONS,
    AnalysisData,
    StressEvent
)

logger = logging.getLogger(__name__)


class StressIndexCalculator:
    """Calculadora de índice de estrés basado en historial de emociones"""
    
    def __init__(self, max_history: int = 100):
        """
        Inicializa el calculador
        
        Args:
            max_history: Máximo número de emociones a mantener en historial
        """
        self.emotion_history = deque(maxlen=max_history)
        self.stress_events: List[StressEvent] = []
        self.analysis_data = AnalysisData()
    
    def add_emotion(self, emotion: str) -> None:
        """
        Agrega una emoción al historial y actualiza contadores
        
        Args:
            emotion: Emoción detectada
        """
        self.emotion_history.append(emotion)
        self.analysis_data.total_detections += 1
        
        if emotion in NEGATIVE_EMOTIONS:
            self.analysis_data.negative_count += 1
        elif emotion in NEUTRAL_EMOTIONS:
            self.analysis_data.neutral_count += 1
        elif emotion in POSITIVE_EMOTIONS:
            self.analysis_data.positive_count += 1
    
    def calculate_stress_index(self, window: int = 30) -> float:
        """
        Calcula el índice de estrés basado en ventana temporal
        
        Args:
            window: Tamaño de ventana (número de emociones a considerar)
        
        Returns:
            Índice de estrés (0-100)
        """
        if len(self.emotion_history) < 5:
            return 0.0
        
        # Tomar las últimas N emociones
        recent_emotions = list(self.emotion_history)[-window:]
        
        # Contar emociones negativas
        negative_count = sum(1 for e in recent_emotions if e in NEGATIVE_EMOTIONS)
        
        # Calcular índice
        stress_index = (negative_count / len(recent_emotions)) * 100
        
        return stress_index
    
    def check_stress_threshold(
        self, 
        threshold: float, 
        window: int = 30,
        person_count: int = 1
    ) -> bool:
        """
        Verifica si se superó el umbral de estrés y registra evento
        
        Args:
            threshold: Umbral de estrés (0-100)
            window: Ventana de análisis
            person_count: Número de personas en el frame
        
        Returns:
            True si se superó el umbral
        """
        stress_idx = self.calculate_stress_index(window)
        
        if stress_idx > threshold:
            self.analysis_data.stress_alerts += 1
            
            # Registrar evento
            event = StressEvent(
                timestamp=datetime.now().isoformat(),
                stress_index=stress_idx,
                emotion=self.emotion_history[-1] if self.emotion_history else 'unknown',
                person_count=person_count
            )
            self.stress_events.append(event)
            
            logger.warning(
                f"Umbral de estrés superado: {stress_idx:.1f}% (umbral: {threshold}%)"
            )
            
            return True
        
        return False
    
    def get_emotion_distribution(self) -> Dict[str, int]:
        """
        Obtiene distribución de emociones del historial completo
        
        Returns:
            Diccionario con conteo de cada emoción
        """
        distribution = {}
        for emotion in self.emotion_history:
            distribution[emotion] = distribution.get(emotion, 0) + 1
        return distribution
    
    def get_recent_emotions(self, count: int = 30) -> List[str]:
        """
        Obtiene las últimas N emociones
        
        Args:
            count: Número de emociones a retornar
        
        Returns:
            Lista de emociones recientes
        """
        return list(self.emotion_history)[-count:]
    
    def reset(self) -> None:
        """Reinicia todos los datos"""
        self.emotion_history.clear()
        self.stress_events.clear()
        self.analysis_data = AnalysisData()
        logger.info("Datos de análisis reiniciados")
    
    def get_recommendation(self) -> Dict[str, str]:
        """
        Genera recomendación basada en el análisis actual
        
        Returns:
            Diccionario con nivel y mensaje de recomendación
        """
        negative_pct = self.analysis_data.negative_percentage
        
        if negative_pct > 50:
            return {
                'level': 'critical',
                'message': (
                    "🚨 **Alerta Crítica:** Más del 50% de emociones negativas "
                    "detectadas. Se recomienda intervención inmediata de RRHH."
                )
            }
        elif negative_pct > 30:
            return {
                'level': 'warning',
                'message': (
                    "⚠️ **Precaución:** Niveles elevados de emociones negativas. "
                    "Considerar implementar pausas activas y seguimiento."
                )
            }
        else:
            return {
                'level': 'normal',
                'message': (
                    "✅ **Estado Normal:** Los niveles de estrés se encuentran "
                    "dentro de parámetros aceptables."
                )
            }
