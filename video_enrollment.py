"""
👤 Sistema de Enrollment Automático desde Video
Extrae frames de cada persona detectada y genera embeddings para registro
"""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import logging
from datetime import datetime
import json

from core.detectors.deepface_engine import DeepFaceEngine

logger = logging.getLogger(__name__)


class VideoEnrollmentExtractor:
    """Extractor de rostros desde video para enrollment"""
    
    def __init__(
        self,
        detector_backend: str = 'retinaface',
        min_frames_per_person: int = 20,
        max_frames_per_person: int = 50,
        frame_skip: int = 3,
        output_dir: str = 'data/enrollments/temp'
    ):
        """
        Inicializa el extractor
        
        Args:
            detector_backend: Backend de detección
            min_frames_per_person: Mínimo de frames por persona
            max_frames_per_person: Máximo de frames por persona
            frame_skip: Frames a saltar entre capturas
            output_dir: Directorio para guardar frames
        """
        self.engine = DeepFaceEngine(detector_backend)
        self.min_frames = min_frames_per_person
        self.max_frames = max_frames_per_person
        self.frame_skip = frame_skip
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Tracking de personas detectadas
        self.people_frames: Dict[int, List[Dict]] = defaultdict(list)
        self.people_embeddings: Dict[int, List[np.ndarray]] = defaultdict(list)
        self.next_person_id = 0
        
        # Umbral de similitud para agrupar rostros de la misma persona
        self.similarity_threshold = 0.6
    
    def extract_from_video(
        self,
        video_path: str,
        progress_callback: Optional[callable] = None
    ) -> Dict[int, Dict]:
        """
        Extrae rostros de todas las personas del video
        
        Args:
            video_path: Ruta al video
            progress_callback: Función para reportar progreso
        
        Returns:
            Diccionario con datos de cada persona detectada
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            logger.error(f"No se pudo abrir el video: {video_path}")
            raise ValueError(f"No se pudo abrir el video: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        
        logger.info(f"Extrayendo rostros de video: {total_frames} frames @ {fps} FPS")
        
        frame_idx = 0
        processed_frames = 0
        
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
                
                # Procesar solo cada N frames
                if frame_idx % self.frame_skip != 0:
                    continue
                
                processed_frames += 1
                
                # Detectar rostros
                results = self.engine.analyze_frame(frame)
                
                if not results:
                    continue
                
                # Procesar cada rostro detectado
                for result in results:
                    # Extraer región facial
                    region = result.region
                    x, y, w, h = region.x, region.y, region.w, region.h
                    
                    # Validar coordenadas
                    if x < 0 or y < 0 or w <= 0 or h <= 0:
                        continue
                    
                    x2 = min(x + w, frame.shape[1])
                    y2 = min(y + h, frame.shape[0])
                    
                    face_img = frame[y:y2, x:x2]
                    
                    if face_img.size == 0:
                        continue
                    
                    # Generar embedding simple (usando región como aproximación)
                    # En producción, aquí usarías FaceNet
                    face_embedding = self._generate_simple_embedding(face_img)
                    
                    # Asignar a persona existente o crear nueva
                    person_id = self._assign_person_id(face_embedding)
                    
                    # Verificar si ya tenemos suficientes frames de esta persona
                    if len(self.people_frames[person_id]) >= self.max_frames:
                        continue
                    
                    # Guardar frame y datos
                    frame_data = {
                        'frame_number': frame_idx,
                        'timestamp': frame_idx / fps,
                        'face_image': face_img.copy(),
                        'embedding': face_embedding,
                        'emotion': result.dominant_emotion,
                        'age': result.age,
                        'gender': result.gender,
                        'bbox': (x, y, w, h)
                    }
                    
                    self.people_frames[person_id].append(frame_data)
                    self.people_embeddings[person_id].append(face_embedding)
        
        finally:
            cap.release()
        
        logger.info(f"Procesados {processed_frames} frames, detectadas {len(self.people_frames)} personas")
        
        # Filtrar personas con suficientes frames
        valid_people = {}
        
        for person_id, frames in self.people_frames.items():
            if len(frames) >= self.min_frames:
                valid_people[person_id] = self._prepare_person_data(person_id, frames)
                logger.info(f"Persona {person_id}: {len(frames)} frames válidos")
            else:
                logger.warning(f"Persona {person_id}: solo {len(frames)} frames (mínimo: {self.min_frames})")
        
        return valid_people
    
    def _generate_simple_embedding(self, face_img: np.ndarray) -> np.ndarray:
        """
        Genera un embedding simple de 128 dimensiones
        En producción, usar FaceNet (512 dims)
        
        Args:
            face_img: Imagen del rostro
        
        Returns:
            Embedding normalizado
        """
        # Redimensionar a tamaño fijo
        face_resized = cv2.resize(face_img, (64, 64))
        
        # Convertir a escala de grises
        if len(face_resized.shape) == 3:
            face_gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
        else:
            face_gray = face_resized
        
        # Calcular histograma como embedding simple
        hist = cv2.calcHist([face_gray], [0], None, [128], [0, 256])
        
        # Normalizar
        embedding = hist.flatten()
        embedding = embedding / (np.linalg.norm(embedding) + 1e-7)
        
        return embedding
    
    def _assign_person_id(self, embedding: np.ndarray) -> int:
        """
        Asigna ID de persona basado en similitud de embedding
        
        Args:
            embedding: Embedding del rostro actual
        
        Returns:
            ID de la persona
        """
        if not self.people_embeddings:
            # Primera persona detectada
            person_id = self.next_person_id
            self.next_person_id += 1
            return person_id
        
        # Comparar con embeddings existentes
        best_similarity = -1
        best_person_id = None
        
        for person_id, embeddings_list in self.people_embeddings.items():
            if not embeddings_list:
                continue
            
            # Calcular similitud con embedding promedio de esa persona
            avg_embedding = np.mean(embeddings_list, axis=0)
            similarity = self._cosine_similarity(embedding, avg_embedding)
            
            if similarity > best_similarity:
                best_similarity = similarity
                best_person_id = person_id
        
        # Si la similitud es alta, es la misma persona
        if best_similarity > self.similarity_threshold:
            return best_person_id
        
        # Nueva persona
        person_id = self.next_person_id
        self.next_person_id += 1
        return person_id
    
    def _cosine_similarity(self, emb1: np.ndarray, emb2: np.ndarray) -> float:
        """Calcula similitud coseno entre dos embeddings"""
        dot_product = np.dot(emb1, emb2)
        norm1 = np.linalg.norm(emb1)
        norm2 = np.linalg.norm(emb2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _prepare_person_data(self, person_id: int, frames: List[Dict]) -> Dict:
        """
        Prepara datos de una persona para enrollment
        
        Args:
            person_id: ID de la persona
            frames: Lista de frames de la persona
        
        Returns:
            Diccionario con datos preparados
        """
        # Calcular embedding promedio
        embeddings = [f['embedding'] for f in frames]
        mean_embedding = np.mean(embeddings, axis=0)
        std_embedding = np.std(embeddings, axis=0)
        
        # Calcular calidad (consistencia)
        quality = self._calculate_quality(embeddings)
        
        # Obtener mejor frame (más centrado y de mejor calidad)
        best_frame_idx = len(frames) // 2  # Frame del medio como aproximación
        best_frame = frames[best_frame_idx]['face_image']
        
        # Estadísticas de edad y género
        ages = [f['age'] for f in frames]
        genders = [f['gender'] for f in frames]
        emotions = [f['emotion'] for f in frames]
        
        from collections import Counter
        most_common_gender = Counter(genders).most_common(1)[0][0] if genders else "Unknown"
        most_common_emotion = Counter(emotions).most_common(1)[0][0] if emotions else "neutral"
        
        # Guardar frames como imágenes
        person_dir = self.output_dir / f"person_{person_id}"
        person_dir.mkdir(exist_ok=True)
        
        saved_frames = []
        for idx, frame_data in enumerate(frames[:self.max_frames]):
            frame_path = person_dir / f"frame_{idx:03d}.jpg"
            cv2.imwrite(str(frame_path), frame_data['face_image'])
            saved_frames.append(str(frame_path))
        
        # Guardar thumbnail (mejor frame)
        thumbnail_path = person_dir / "thumbnail.jpg"
        cv2.imwrite(str(thumbnail_path), best_frame)
        
        return {
            'person_id': person_id,
            'num_frames': len(frames),
            'mean_embedding': mean_embedding.tolist(),
            'std_embedding': std_embedding.tolist(),
            'quality_score': float(quality),
            'estimated_age': int(np.mean(ages)),
            'estimated_gender': most_common_gender,
            'common_emotion': most_common_emotion,
            'thumbnail_path': str(thumbnail_path),
            'saved_frames': saved_frames,
            'frame_indices': [f['frame_number'] for f in frames],
            'timestamps': [f['timestamp'] for f in frames],
            'best_frame_image': best_frame,
            'extracted_at': datetime.now().isoformat()
        }
    
    def _calculate_quality(self, embeddings: List[np.ndarray]) -> float:
        """
        Calcula score de calidad basado en consistencia
        
        Args:
            embeddings: Lista de embeddings
        
        Returns:
            Score de calidad (0-1)
        """
        if len(embeddings) < 2:
            return 0.5
        
        similarities = []
        n = len(embeddings)
        
        for i in range(n):
            for j in range(i+1, n):
                sim = self._cosine_similarity(embeddings[i], embeddings[j])
                similarities.append(sim)
        
        if not similarities:
            return 0.0
        
        return float(np.mean(similarities))
    
    def save_extraction_report(self, people_data: Dict, output_path: Optional[str] = None) -> str:
        """
        Guarda reporte de extracción
        
        Args:
            people_data: Datos de personas extraídas
            output_path: Ruta de salida (opcional)
        
        Returns:
            Ruta del archivo guardado
        """
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = self.output_dir / f"extraction_report_{timestamp}.json"
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Preparar datos para JSON (sin numpy arrays ni imágenes)
        report_data = {}
        
        for person_id, data in people_data.items():
            report_data[str(person_id)] = {
                'person_id': data['person_id'],
                'num_frames': data['num_frames'],
                'quality_score': data['quality_score'],
                'estimated_age': data['estimated_age'],
                'estimated_gender': data['estimated_gender'],
                'common_emotion': data['common_emotion'],
                'thumbnail_path': data['thumbnail_path'],
                'saved_frames': data['saved_frames'],
                'frame_indices': data['frame_indices'],
                'timestamps': data['timestamps'],
                'extracted_at': data['extracted_at']
            }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Reporte guardado en: {output_path}")
        
        return str(output_path)
    
    def get_stats(self) -> Dict:
        """Retorna estadísticas de la extracción"""
        return {
            'total_people_detected': len(self.people_frames),
            'people_with_enough_frames': sum(
                1 for frames in self.people_frames.values() 
                if len(frames) >= self.min_frames
            ),
            'total_frames_captured': sum(
                len(frames) for frames in self.people_frames.values()
            ),
            'average_frames_per_person': np.mean([
                len(frames) for frames in self.people_frames.values()
            ]) if self.people_frames else 0
        }

