"""
🚀 Procesador de Video OPTIMIZADO para Velocidad
Versión mejorada con optimizaciones de performance
"""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Callable
from datetime import datetime
import logging
import json

from core.detectors.deepface_engine import DeepFaceEngine
from core.services.stress_index import StressIndexCalculator
from core.utils.types import EmotionResult, StressEvent

logger = logging.getLogger(__name__)


class VideoProcessorFast:
    """
    Procesador de video optimizado para velocidad
    
    Optimizaciones implementadas:
    - Codec H.264 en lugar de mp4v
    - Detección de cambios para skip inteligente
    - Cache de frames sin cambios
    - Análisis solo de emoción (opcional)
    """
    
    def __init__(
        self,
        detector_backend: str = 'opencv',  # opencv por defecto (más rápido)
        frame_skip: int = 10,              # Skip mayor por defecto
        output_dir: str = 'data/outputs',
        emotion_only: bool = False         # Solo analizar emoción
    ):
        """
        Inicializa el procesador optimizado
        
        Args:
            detector_backend: Backend de detección (recomendado: opencv)
            frame_skip: Analizar 1 de cada N frames
            output_dir: Directorio para outputs
            emotion_only: Si True, solo analiza emoción (más rápido)
        """
        self.engine = DeepFaceEngine(detector_backend)
        self.calculator = StressIndexCalculator()
        self.frame_skip = frame_skip
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.emotion_only = emotion_only
        
        # Métricas del procesamiento
        self.processing_stats = {
            'total_frames': 0,
            'analyzed_frames': 0,
            'skipped_by_change': 0,  # Nuevo: frames skipped por no cambio
            'total_faces': 0,
            'processing_time': 0.0,
            'fps': 0.0
        }
        
        # Cache
        self.last_frame_gray = None
        self.last_results = []
        
        # Historial temporal
        self.frame_results: List[Dict] = []
    
    def _has_significant_change(
        self, 
        frame: np.ndarray, 
        threshold: float = 0.05
    ) -> bool:
        """
        Detecta si hay cambio significativo respecto al frame anterior
        
        Args:
            frame: Frame actual
            threshold: Umbral de cambio (0-1)
        
        Returns:
            True si hay cambio significativo
        """
        # Convertir a escala de grises
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Si es el primer frame
        if self.last_frame_gray is None:
            self.last_frame_gray = gray
            return True
        
        # Calcular diferencia
        diff = cv2.absdiff(self.last_frame_gray, gray)
        change_percent = np.mean(diff) / 255.0
        
        # Actualizar cache si hay cambio
        if change_percent > threshold:
            self.last_frame_gray = gray
            return True
        
        return False
    
    def process_video(
        self,
        video_path: str,
        output_video_path: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
        stress_threshold: float = 40.0,
        analysis_window: int = 30,
        use_smart_skip: bool = True  # Nuevo: skip inteligente
    ) -> Dict:
        """
        Procesa un video completo con optimizaciones
        
        Args:
            video_path: Ruta al video de entrada
            output_video_path: Ruta para video procesado (opcional)
            progress_callback: Función callback para progreso
            stress_threshold: Umbral de estrés
            analysis_window: Ventana para cálculo de estrés
            use_smart_skip: Si True, usa detección de cambios
        
        Returns:
            Diccionario con resultados del análisis
        """
        start_time = datetime.now()
        
        # Abrir video
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            logger.error(f"No se pudo abrir el video: {video_path}")
            raise ValueError(f"No se pudo abrir el video: {video_path}")
        
        # Propiedades del video
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        logger.info(f"Procesando video: {total_frames} frames @ {fps} FPS ({width}x{height})")
        
        # Preparar writer si se requiere video de salida
        writer = None
        if output_video_path:
            # Usar H.264 para mejor performance
            fourcc = cv2.VideoWriter_fourcc(*'avc1')
            writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
            
            # Fallback a mp4v si H.264 no está disponible
            if not writer.isOpened():
                logger.warning("Codec H.264 no disponible, usando mp4v")
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
        
        # Resetear calculadora y cache
        self.calculator.reset()
        self.frame_results = []
        self.last_frame_gray = None
        self.last_results = []
        
        frame_idx = 0
        analyzed_count = 0
        skipped_by_change = 0
        
        # Determinar acciones
        actions = ['emotion'] if self.emotion_only else ['emotion', 'age', 'gender']
        
        try:
            while True:
                ret, frame = cap.read()
                
                if not ret:
                    break
                
                frame_idx += 1
                
                # Actualizar progreso
                if progress_callback:
                    progress = (frame_idx / total_frames) * 100
                    progress_callback(progress, frame_idx, total_frames)
                
                # Variable para almacenar resultados
                results = self.last_results  # Por defecto usar cache
                should_analyze = False
                
                # Decidir si analizar este frame
                if frame_idx % self.frame_skip == 0:
                    if use_smart_skip:
                        # Skip inteligente: solo si hay cambio
                        if self._has_significant_change(frame):
                            should_analyze = True
                        else:
                            skipped_by_change += 1
                    else:
                        # Skip normal
                        should_analyze = True
                
                # Analizar frame si corresponde
                if should_analyze:
                    results = self.engine.analyze_frame(frame)
                    analyzed_count += 1
                    self.last_results = results  # Actualizar cache
                    
                    if results:
                        # Procesar cada rostro
                        frame_data = {
                            'frame_number': frame_idx,
                            'timestamp': frame_idx / fps,
                            'faces_detected': len(results),
                            'emotions': []
                        }
                        
                        for result in results:
                            emotion = result.dominant_emotion
                            
                            # Agregar a calculadora
                            self.calculator.add_emotion(emotion)
                            
                            # Guardar datos del rostro
                            frame_data['emotions'].append({
                                'emotion': emotion,
                                'emotion_es': result.emotion_es,
                                'age': result.age if not self.emotion_only else None,
                                'gender': result.gender if not self.emotion_only else None,
                                'confidence': result.confidence,
                                'is_negative': result.is_negative
                            })
                        
                        # Calcular índice de estrés
                        stress_idx = self.calculator.calculate_stress_index(analysis_window)
                        frame_data['stress_index'] = stress_idx
                        
                        # Verificar umbral
                        if stress_idx > stress_threshold:
                            self.calculator.check_stress_threshold(
                                stress_threshold,
                                analysis_window,
                                person_count=len(results)
                            )
                        
                        self.frame_results.append(frame_data)
                        
                        # Dibujar overlay solo si hay output
                        if writer:
                            frame = self.engine.draw_analysis_overlay(frame, results)
                            frame = self._add_metrics_overlay(
                                frame, 
                                len(results), 
                                stress_idx,
                                frame_idx,
                                total_frames
                            )
                
                # Escribir frame (solo si hay writer)
                if writer:
                    writer.write(frame)
        
        finally:
            cap.release()
            if writer:
                writer.release()
        
        # Calcular estadísticas finales
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        self.processing_stats = {
            'total_frames': total_frames,
            'analyzed_frames': analyzed_count,
            'skipped_by_change': skipped_by_change,
            'total_faces': self.calculator.analysis_data.total_detections,
            'processing_time': processing_time,
            'fps': fps,
            'video_duration': total_frames / fps,
            'resolution': f"{width}x{height}",
            'optimization': {
                'smart_skip_enabled': use_smart_skip,
                'emotion_only': self.emotion_only,
                'detector_backend': self.engine.detector_backend
            }
        }
        
        # Generar reporte
        report = self._generate_report(video_path)
        
        logger.info(f"Video procesado en {processing_time:.2f}s")
        logger.info(f"Smart skip ahorró {skipped_by_change} análisis")
        
        return report
    
    def _add_metrics_overlay(
        self,
        frame: np.ndarray,
        faces_count: int,
        stress_index: float,
        current_frame: int,
        total_frames: int
    ) -> np.ndarray:
        """Agrega overlay de métricas optimizado (menos operaciones)"""
        
        # Panel más simple y rápido
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 60), (0, 0, 0), -1)
        
        # Métricas básicas
        stress_color = (0, 255, 0) if stress_index < 30 else (0, 165, 255) if stress_index < 50 else (0, 0, 255)
        
        text = f"Rostros: {faces_count} | Estres: {stress_index:.1f}% | Frame: {current_frame}/{total_frames}"
        
        cv2.putText(
            frame,
            text,
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            stress_color,
            2
        )
        
        return frame
    
    def _generate_report(self, video_path: str) -> Dict:
        """Genera reporte completo del análisis"""
        report = {
            'video_info': {
                'path': video_path,
                'name': Path(video_path).name,
                'processed_at': datetime.now().isoformat(),
                **self.processing_stats
            },
            'analysis_summary': {
                'total_detections': self.calculator.analysis_data.total_detections,
                'negative_count': self.calculator.analysis_data.negative_count,
                'neutral_count': self.calculator.analysis_data.neutral_count,
                'positive_count': self.calculator.analysis_data.positive_count,
                'stress_alerts': self.calculator.analysis_data.stress_alerts,
                'negative_percentage': self.calculator.analysis_data.negative_percentage,
                'positive_percentage': self.calculator.analysis_data.positive_percentage
            },
            'emotion_distribution': self.calculator.get_emotion_distribution(),
            'stress_events': [
                {
                    'timestamp': event.timestamp,
                    'stress_index': event.stress_index,
                    'emotion': event.emotion_es,
                    'person_count': event.person_count
                }
                for event in self.calculator.stress_events
            ],
            'frame_by_frame': self.frame_results,
            'recommendation': self.calculator.get_recommendation()
        }
        
        return report
    
    def save_report(self, report: Dict, output_path: Optional[str] = None) -> str:
        """Guarda reporte en archivo JSON"""
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = self.output_dir / f"video_report_fast_{timestamp}.json"
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Reporte guardado en: {output_path}")
        
        return str(output_path)
    
    def get_stats(self) -> Dict:
        """Retorna estadísticas del procesamiento"""
        return self.processing_stats
    
    def get_emotion_timeline(self) -> List[Dict]:
        """Obtiene línea temporal de emociones"""
        timeline = []
        
        for frame_data in self.frame_results:
            timeline.append({
                'timestamp': frame_data['timestamp'],
                'frame': frame_data['frame_number'],
                'stress_index': frame_data['stress_index'],
                'faces': frame_data['faces_detected'],
                'emotions': [e['emotion_es'] for e in frame_data['emotions']]
            })
        
        return timeline

