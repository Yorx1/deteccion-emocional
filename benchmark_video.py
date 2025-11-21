#!/usr/bin/env python3
"""
🔬 Script de Benchmark para Procesamiento de Video
Compara diferentes configuraciones de velocidad
"""

import sys
from pathlib import Path
import time
import argparse

# Agregar directorio raíz al path
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from core import VideoProcessor


def benchmark_config(video_path: str, detector: str, frame_skip: int, 
                     generate_output: bool = False):
    """
    Ejecuta benchmark con una configuración específica
    
    Args:
        video_path: Ruta al video de prueba
        detector: Backend de detección
        frame_skip: Frames a saltar
        generate_output: Si generar video de salida
    
    Returns:
        Tiempo de procesamiento en segundos
    """
    print(f"\n{'='*60}")
    print(f"📊 Configuración: {detector} | skip={frame_skip} | output={generate_output}")
    print(f"{'='*60}")
    
    # Crear procesador
    processor = VideoProcessor(
        detector_backend=detector,
        frame_skip=frame_skip
    )
    
    # Preparar output path
    output_path = None
    if generate_output:
        output_path = str(root_dir / "data/outputs/benchmark_output.mp4")
    
    # Procesar
    start_time = time.time()
    
    try:
        results = processor.process_video(
            video_path=video_path,
            output_video_path=output_path,
            stress_threshold=40.0
        )
        
        elapsed = time.time() - start_time
        
        # Mostrar resultados
        stats = results['video_info']
        analysis = results['analysis_summary']
        
        print(f"\n✅ COMPLETADO")
        print(f"   Tiempo total: {elapsed:.2f}s")
        print(f"   Frames totales: {stats['total_frames']}")
        print(f"   Frames analizados: {stats['analyzed_frames']}")
        print(f"   Rostros detectados: {analysis['total_detections']}")
        print(f"   FPS de proceso: {stats['analyzed_frames']/elapsed:.2f}")
        print(f"   Velocidad: {stats['video_duration']/elapsed:.2f}x tiempo real")
        
        return elapsed
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description='Benchmark de procesamiento de video'
    )
    parser.add_argument(
        'video_path',
        type=str,
        help='Ruta al video de prueba'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Ejecutar todos los benchmarks'
    )
    parser.add_argument(
        '--detector',
        type=str,
        choices=['opencv', 'retinaface', 'mtcnn', 'ssd'],
        default='opencv',
        help='Backend de detección'
    )
    parser.add_argument(
        '--frame-skip',
        type=int,
        default=10,
        help='Frames a saltar'
    )
    
    args = parser.parse_args()
    
    # Verificar que el video existe
    video_path = Path(args.video_path)
    if not video_path.exists():
        print(f"❌ Error: Video no encontrado: {video_path}")
        sys.exit(1)
    
    print(f"\n🎬 Video: {video_path.name}")
    print(f"   Tamaño: {video_path.stat().st_size / (1024*1024):.2f} MB")
    
    if args.all:
        # Ejecutar múltiples configuraciones
        configs = [
            ('opencv', 15, False),    # Muy rápido
            ('opencv', 10, False),    # Rápido
            ('opencv', 5, False),     # Balanceado
            ('retinaface', 10, False), # Preciso
            ('opencv', 10, True),     # Con output
        ]
        
        results = {}
        
        for detector, frame_skip, gen_output in configs:
            config_name = f"{detector}_skip{frame_skip}{'_output' if gen_output else ''}"
            elapsed = benchmark_config(
                str(video_path),
                detector,
                frame_skip,
                gen_output
            )
            
            if elapsed:
                results[config_name] = elapsed
        
        # Resumen comparativo
        print(f"\n{'='*60}")
        print("📊 RESUMEN COMPARATIVO")
        print(f"{'='*60}")
        print(f"{'Configuración':<30} | {'Tiempo':<10} | {'Speedup':<10}")
        print(f"{'-'*60}")
        
        # Ordenar por tiempo
        sorted_results = sorted(results.items(), key=lambda x: x[1])
        baseline = sorted_results[-1][1] if sorted_results else 1
        
        for config, elapsed in sorted_results:
            speedup = baseline / elapsed
            print(f"{config:<30} | {elapsed:>8.2f}s | {speedup:>8.2f}x")
        
        # Recomendación
        fastest = sorted_results[0]
        print(f"\n💡 RECOMENDACIÓN:")
        print(f"   Configuración más rápida: {fastest[0]}")
        print(f"   Tiempo: {fastest[1]:.2f}s")
        print(f"   {baseline/fastest[1]:.1f}x más rápido que la más lenta")
        
    else:
        # Ejecutar solo una configuración
        benchmark_config(
            str(video_path),
            args.detector,
            args.frame_skip,
            False
        )
    
    print(f"\n{'='*60}")
    print("✅ Benchmark completado")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()

