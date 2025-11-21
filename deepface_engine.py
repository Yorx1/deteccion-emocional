"""
🔍 Motor de detección facial y análisis emocional usando DeepFace
"""
import cv2
import numpy as np
from deepface import DeepFace
from typing import List, Optional
import logging

from core.utils.types import (
    EmotionResult, 
    FaceRegion,
    NEGATIVE_EMOTIONS
)

logger = logging.getLogger(__name__)


class DeepFaceEngine:
    """Motor de análisis facial con DeepFace"""
    
    def __init__(self, detector_backend: str = 'retinaface'):
        """
        Inicializa el motor de detección
        
        Args:
            detector_backend: Backend para detección facial 
                             (retinaface, mtcnn, opencv, ssd, dlib)
        """
        self.detector_backend = detector_backend
        self.supported_detectors = ['retinaface', 'mtcnn', 'opencv', 'ssd', 'dlib']
        
        if detector_backend not in self.supported_detectors:
            logger.warning(
                f"Detector '{detector_backend}' no reconocido. Usando 'retinaface'"
            )
            self.detector_backend = 'retinaface'
    
    def analyze_frame(
        self, 
        frame: np.ndarray,
        actions: List[str] = None
    ) -> List[EmotionResult]:
        """
        Analiza un frame y retorna una lista de resultados (uno por rostro)
        
        Args:
            frame: Frame en formato BGR (OpenCV)
            actions: Acciones a realizar ['emotion', 'age', 'gender']
        
        Returns:
            Lista de EmotionResult, una por cada rostro detectado
        """
        if actions is None:
            actions = ['emotion', 'age', 'gender']
        
        try:
            # Análisis con DeepFace
            results = DeepFace.analyze(
                img_path=frame,
                actions=actions,
                detector_backend=self.detector_backend,
                enforce_detection=False,
                silent=True
            )
            
            # Normalizar resultado a lista
            if results is None:
                return []
            
            if not isinstance(results, list):
                results = [results]
            
            # Convertir a EmotionResult
            emotion_results = []
            for res in results:
                if 'region' not in res:
                    continue
                
                region_data = res['region']
                region = FaceRegion(
                    x=region_data.get('x', 0),
                    y=region_data.get('y', 0),
                    w=region_data.get('w', 0),
                    h=region_data.get('h', 0)
                )
                
                emotion_result = EmotionResult(
                    region=region,
                    dominant_emotion=res.get('dominant_emotion', 'neutral'),
                    emotion_scores=res.get('emotion', {}),
                    age=int(res.get('age', 0)),
                    gender=res.get('dominant_gender', 'Unknown'),
                    confidence=res.get('emotion', {}).get(
                        res.get('dominant_emotion', 'neutral'), 0.0
                    )
                )
                
                emotion_results.append(emotion_result)
            
            return emotion_results
            
        except Exception as e:
            logger.error(f"Error al analizar frame: {str(e)}")
            return []
    
    def draw_analysis_overlay(
        self, 
        frame: np.ndarray, 
        results: List[EmotionResult]
    ) -> np.ndarray:
        """
        Dibuja información del análisis sobre el frame para TODOS los rostros
        
        Args:
            frame: Frame en formato BGR
            results: Lista de resultados de análisis
        
        Returns:
            Frame con overlay dibujado
        """
        if not results:
            return frame
        
        output_frame = frame.copy()
        
        for result in results:
            region = result.region
            x, y, w, h = region.x, region.y, region.w, region.h
            
            # Color según emoción (rojo para negativas, verde para positivas/neutrales)
            color = (0, 0, 255) if result.is_negative else (0, 255, 0)
            
            # Dibujar rectángulo facial
            cv2.rectangle(output_frame, (x, y), (x + w, y + h), color, 3)
            
            # Preparar textos
            emotion_text = f"Emocion: {result.emotion_es}"
            age_text = f"Edad: {result.age}"
            gender_text = f"Genero: {result.gender}"
            
            # Fondo semi-transparente para texto
            overlay = output_frame.copy()
            top_bar_y = max(y - 80, 0)
            cv2.rectangle(overlay, (x, top_bar_y), (x + w, y), (0, 0, 0), -1)
            output_frame = cv2.addWeighted(overlay, 0.6, output_frame, 0.4, 0)
            
            # Dibujar textos
            cv2.putText(
                output_frame, 
                emotion_text, 
                (x + 5, max(y - 55, 15)),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                (255, 255, 255), 
                2
            )
            cv2.putText(
                output_frame, 
                age_text, 
                (x + 5, max(y - 35, 35)),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (255, 255, 255), 
                1
            )
            cv2.putText(
                output_frame, 
                gender_text, 
                (x + 5, max(y - 15, 55)),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (255, 255, 255), 
                1
            )
        
        return output_frame
    
    def change_detector(self, new_detector: str) -> None:
        """Cambia el backend de detección"""
        if new_detector in self.supported_detectors:
            self.detector_backend = new_detector
            logger.info(f"Detector cambiado a: {new_detector}")
        else:
            logger.warning(f"Detector '{new_detector}' no soportado")
