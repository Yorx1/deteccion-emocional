"""
🔖 Tipos, constantes y estructuras de datos compartidas
"""
from dataclasses import dataclass
from typing import Tuple, Dict, List
from collections import deque

# ═══════════════════════════════════════════════════════════
# CATEGORÍAS DE EMOCIONES
# ═══════════════════════════════════════════════════════════

NEGATIVE_EMOTIONS = ['angry', 'fear', 'sad', 'disgust']
NEUTRAL_EMOTIONS = ['neutral']
POSITIVE_EMOTIONS = ['happy', 'surprise']

# ═══════════════════════════════════════════════════════════
# ETIQUETAS Y COLORES
# ═══════════════════════════════════════════════════════════

EMOTION_LABELS_ES = {
    'angry': 'Enojado',
    'fear': 'Miedo',
    'sad': 'Triste',
    'disgust': 'Disgusto',
    'neutral': 'Neutral',
    'happy': 'Feliz',
    'surprise': 'Sorpresa'
}

EMOTION_COLORS = {
    'angry': '#dc2626',
    'fear': '#ea580c',
    'sad': '#6366f1',
    'disgust': '#7c3aed',
    'neutral': '#64748b',
    'happy': '#10b981',
    'surprise': '#f59e0b'
}

# Colores BGR para OpenCV (inverso de RGB)
EMOTION_COLORS_BGR = {
    'angry': (38, 38, 220),      # Rojo
    'fear': (12, 88, 234),       # Naranja
    'sad': (241, 102, 99),       # Azul
    'disgust': (237, 58, 124),   # Púrpura
    'neutral': (139, 116, 100),  # Gris
    'happy': (129, 185, 16),     # Verde
    'surprise': (11, 158, 245)   # Amarillo
}

# ═══════════════════════════════════════════════════════════
# DATACLASSES
# ═══════════════════════════════════════════════════════════

@dataclass
class FaceRegion:
    """Región facial detectada"""
    x: int
    y: int
    w: int
    h: int


@dataclass
class EmotionResult:
    """Resultado de análisis emocional de un rostro"""
    region: FaceRegion
    dominant_emotion: str
    emotion_scores: Dict[str, float]
    age: int
    gender: str
    confidence: float
    
    @property
    def emotion_es(self) -> str:
        """Retorna la emoción en español"""
        return EMOTION_LABELS_ES.get(self.dominant_emotion, self.dominant_emotion)
    
    @property
    def is_negative(self) -> bool:
        """Verifica si la emoción es negativa"""
        return self.dominant_emotion in NEGATIVE_EMOTIONS
    
    @property
    def is_positive(self) -> bool:
        """Verifica si la emoción es positiva"""
        return self.dominant_emotion in POSITIVE_EMOTIONS
    
    @property
    def is_neutral(self) -> bool:
        """Verifica si la emoción es neutral"""
        return self.dominant_emotion in NEUTRAL_EMOTIONS


@dataclass
class AnalysisData:
    """Datos de análisis acumulados"""
    total_detections: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    positive_count: int = 0
    stress_alerts: int = 0
    
    @property
    def negative_percentage(self) -> float:
        """Porcentaje de emociones negativas"""
        if self.total_detections == 0:
            return 0.0
        return (self.negative_count / self.total_detections) * 100
    
    @property
    def positive_percentage(self) -> float:
        """Porcentaje de emociones positivas"""
        if self.total_detections == 0:
            return 0.0
        return (self.positive_count / self.total_detections) * 100
    
    @property
    def neutral_percentage(self) -> float:
        """Porcentaje de emociones neutrales"""
        if self.total_detections == 0:
            return 0.0
        return (self.neutral_count / self.total_detections) * 100


@dataclass
class StressEvent:
    """Evento de estrés detectado"""
    timestamp: str
    stress_index: float
    emotion: str
    person_count: int = 1
    
    @property
    def emotion_es(self) -> str:
        """Retorna la emoción en español"""
        return EMOTION_LABELS_ES.get(self.emotion, self.emotion)
