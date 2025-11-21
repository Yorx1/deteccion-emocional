"""
🎬 Procesador de Video con Análisis Emocional
Procesa videos frame por frame y genera análisis completos
"""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Callable
from datetime import datetime, timedelta
import logging
import json

from core.detectors.deepface_engine import DeepFaceEngine
from core.services.stress_index import StressIndexCalculator
from core.utils.types import EmotionResult, StressEvent

logger = logging.getLogger(__name__)


class VideoProcessor:
    """Procesador de video con análisis emocional completo"""
    
    def __init__(
        self,
        detector_backend: str = 'retinaface',
        frame_skip: int = 5,
        output_dir: str = 'data/outputs'
    ):
        """
        Inicializa el procesador de video
        
        Args:
            detector_backend: Backend de detección facial
            frame_skip: Analizar 1 de cada N frames
            output_dir: Directorio para outputs
        """
        self.engine = DeepFaceEngine(detector_backend)
        self.calculator = StressIndexCalculator()
        self.frame_skip = frame_skip
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Métricas del procesamiento
        self.processing_stats = {
            'total_frames': 0,
            'analyzed_frames': 0,
            'total_faces': 0,
            'processing_time': 0.0,
            'fps': 0.0
        }
        
        # Historial temporal
        self.frame_results: List[Dict] = []
    
    def process_video(
        self,
        video_path: str,
        output_video_path: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
        stress_threshold: float = 40.0,
        analysis_window: int = 30
    ) -> Dict:
        """
        Procesa un video completo con análisis emocional
        
        Args:
            video_path: Ruta al video de entrada
            output_video_path: Ruta para video procesado (opcional)
            progress_callback: Función callback para progreso
            stress_threshold: Umbral de estrés
            analysis_window: Ventana para cálculo de estrés
        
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
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
        
        # Resetear calculadora
        self.calculator.reset()
        self.frame_results = []
        
        frame_idx = 0
        analyzed_count = 0
        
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
                
                # Analizar frame según frame_skip
                if frame_idx % self.frame_skip == 0:
                    results = self.engine.analyze_frame(frame)
                    analyzed_count += 1
                    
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
                                'age': result.age,
                                'gender': result.gender,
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
                        
                        # Dibujar overlay
                        frame = self.engine.draw_analysis_overlay(frame, results)
                        
                        # Agregar métricas al frame
                        frame = self._add_metrics_overlay(
                            frame, 
                            len(results), 
                            stress_idx,
                            frame_idx,
                            total_frames
                        )
                
                # Escribir frame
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
            'total_faces': self.calculator.analysis_data.total_detections,
            'processing_time': processing_time,
            'fps': fps,
            'video_duration': total_frames / fps,
            'resolution': f"{width}x{height}"
        }
        
        # Generar reporte
        report = self._generate_report(video_path)
        
        logger.info(f"Video procesado en {processing_time:.2f}s")
        
        return report
    
    def _add_metrics_overlay(
        self,
        frame: np.ndarray,
        faces_count: int,
        stress_index: float,
        current_frame: int,
        total_frames: int
    ) -> np.ndarray:
        """
        Agrega overlay de métricas al frame
        
        Args:
            frame: Frame a modificar
            faces_count: Número de rostros detectados
            stress_index: Índice de estrés actual
            current_frame: Frame actual
            total_frames: Total de frames
        
        Returns:
            Frame con overlay
        """
        overlay = frame.copy()
        
        # Panel semi-transparente en la parte superior
        cv2.rectangle(overlay, (0, 0), (frame.shape[1], 80), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)
        
        # Métricas
        y_pos = 30
        
        # Rostros detectados
        cv2.putText(
            frame,
            f"Rostros: {faces_count}",
            (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )
        
        # Índice de estrés
        stress_color = (0, 255, 0) if stress_index < 30 else (0, 165, 255) if stress_index < 50 else (0, 0, 255)
        cv2.putText(
            frame,
            f"Estres: {stress_index:.1f}%",
            (200, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            stress_color,
            2
        )
        
        # Progreso
        progress = (current_frame / total_frames) * 100
        cv2.putText(
            frame,
            f"Frame: {current_frame}/{total_frames} ({progress:.1f}%)",
            (450, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1
        )
        
        # Contadores totales
        y_pos = 60
        cv2.putText(
            frame,
            f"Total: {self.calculator.analysis_data.total_detections} | "
            f"Neg: {self.calculator.analysis_data.negative_count} | "
            f"Pos: {self.calculator.analysis_data.positive_count}",
            (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1
        )
        
        return frame
    
    def _generate_report(self, video_path: str) -> Dict:
        """
        Genera reporte completo del análisis
        
        Args:
            video_path: Ruta del video analizado
        
        Returns:
            Diccionario con reporte completo
        """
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
        """
        Guarda reporte en archivo JSON
        
        Args:
            report: Reporte a guardar
            output_path: Ruta de salida (opcional)
        
        Returns:
            Ruta del archivo guardado
        """
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = self.output_dir / f"video_report_{timestamp}.json"
        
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
        """
        Obtiene línea temporal de emociones
        
        Returns:
            Lista de puntos temporales con emociones
        """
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

