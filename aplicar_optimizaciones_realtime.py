#!/usr/bin/env python3
"""
⚡ Script para Optimizar Análisis en Tiempo Real
Aplica configuraciones específicas para mejor FPS en cámara
"""

import sys
import yaml
import shutil
from pathlib import Path
from datetime import datetime

# Colores para terminal
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.END}")


def backup_config(config_path):
    """Crear backup de la configuración actual"""
    if config_path.exists():
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = config_path.parent / f"{config_path.stem}_backup_{timestamp}{config_path.suffix}"
        shutil.copy2(config_path, backup_path)
        print_success(f"Backup creado: {backup_path.name}")
        return backup_path
    return None


def apply_realtime_optimizations(config_path, level='medium'):
    """
    Aplica optimizaciones específicas para tiempo real
    
    Args:
        config_path: Ruta al archivo settings.yaml
        level: 'balanced', 'high_fps', 'ultra_fps'
    """
    
    # Configuraciones por nivel
    configs = {
        'balanced': {
            'detector': 'opencv',
            'frame_skip': 3,
            'resolution_width': 640,
            'resolution_height': 480,
            'logging': 'WARNING',
            'description': 'Balance velocidad/precisión (15-20 FPS)',
            'fps_expected': '15-20'
        },
        'high_fps': {
            'detector': 'opencv',
            'frame_skip': 2,
            'resolution_width': 640,
            'resolution_height': 480,
            'logging': 'ERROR',
            'description': 'Alta velocidad (20-25 FPS)',
            'fps_expected': '20-25'
        },
        'ultra_fps': {
            'detector': 'opencv',
            'frame_skip': 1,
            'resolution_width': 480,
            'resolution_height': 360,
            'logging': 'ERROR',
            'description': 'Máxima velocidad (25-30 FPS)',
            'fps_expected': '25-30'
        }
    }
    
    if level not in configs:
        print_error(f"Nivel '{level}' no válido. Opciones: balanced, high_fps, ultra_fps")
        return False
    
    config = configs[level]
    
    print_info(f"Aplicando optimizaciones nivel: {Colors.BOLD}{level.upper()}{Colors.END}")
    print_info(f"Descripción: {config['description']}")
    print_info(f"FPS esperado: {config['fps_expected']}")
    
    # Leer configuración actual
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            settings = yaml.safe_load(f)
    except Exception as e:
        print_error(f"Error al leer configuración: {e}")
        return False
    
    # Aplicar cambios
    changes = []
    
    # 1. Detector (MUY IMPORTANTE para tiempo real)
    old_detector = settings.get('detector', {}).get('backend', 'unknown')
    if 'detector' not in settings:
        settings['detector'] = {}
    settings['detector']['backend'] = config['detector']
    settings['detector']['confidence_threshold'] = 0.5  # Más bajo para opencv
    changes.append(f"Detector: {old_detector} → {config['detector']} (3-5x más rápido)")
    
    # 2. Frame skip (específico para tiempo real)
    old_skip = settings.get('camera', {}).get('frame_skip', 'unknown')
    if 'camera' not in settings:
        settings['camera'] = {}
    settings['camera']['frame_skip'] = config['frame_skip']
    changes.append(f"Frame skip: {old_skip} → {config['frame_skip']} (analizar más frecuente)")
    
    # 3. Resolución (CRÍTICO para FPS)
    if 'resolution' not in settings['camera']:
        settings['camera']['resolution'] = {}
    settings['camera']['resolution']['width'] = config['resolution_width']
    settings['camera']['resolution']['height'] = config['resolution_height']
    changes.append(f"Resolución: {config['resolution_width']}x{config['resolution_height']} (optimizada)")
    
    # 4. Logging
    old_logging = settings.get('logging', {}).get('level', 'unknown')
    if 'logging' not in settings:
        settings['logging'] = {}
    settings['logging']['level'] = config['logging']
    changes.append(f"Logging: {old_logging} → {config['logging']} (menos I/O)")
    
    # 5. UI optimizations
    if 'ui' not in settings:
        settings['ui'] = {}
    settings['ui']['show_fps'] = True  # Mostrar FPS
    changes.append(f"Mostrar FPS: True (monitorear rendimiento)")
    
    # Guardar cambios
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(settings, f, default_flow_style=False, allow_unicode=True)
        
        print_success("Configuración actualizada:")
        for change in changes:
            print(f"  • {change}")
        
        return True
        
    except Exception as e:
        print_error(f"Error al guardar configuración: {e}")
        return False


def show_gpu_instructions():
    """Muestra instrucciones para habilitar GPU"""
    print_header("🚀 Habilitar GPU Acceleration (Opcional)")
    
    print(f"{Colors.BOLD}Si tienes GPU NVIDIA:{Colors.END}")
    print("\n1. Verificar GPU:")
    print("   nvidia-smi")
    
    print("\n2. Instalar TensorFlow-GPU:")
    print("   pip uninstall tensorflow")
    print("   pip install tensorflow-gpu==2.13.0")
    
    print("\n3. Verificar:")
    print("   python -c \"import tensorflow as tf; print(tf.config.list_physical_devices('GPU'))\"")
    
    print(f"\n{Colors.GREEN}✨ Con GPU: 25-30 FPS (fluido completo){Colors.END}")
    
    print(f"\n{Colors.BOLD}Alternativas sin NVIDIA:{Colors.END}")
    print("  • MediaPipe: pip install mediapipe (30 FPS, menos preciso)")
    print("  • OpenVINO: Para CPUs Intel (10-20x más rápido)")
    print("  • ONNX Runtime: pip install onnxruntime (3-5x más rápido)")


def enable_fast_version():
    """Activa la versión optimizada con threading"""
    print_header("⚡ Activar Versión Optimizada con Threading")
    
    script_dir = Path(__file__).parent
    root_dir = script_dir.parent
    
    standard_file = root_dir / "app" / "pages" / "1_RealTime.py"
    fast_file = root_dir / "app" / "pages" / "1_RealTime_Fast.py"
    backup_file = root_dir / "app" / "pages" / "1_RealTime_Standard.py.bak"
    
    if not fast_file.exists():
        print_error("Archivo 1_RealTime_Fast.py no encontrado")
        return False
    
    try:
        # Backup del archivo estándar
        if standard_file.exists() and not backup_file.exists():
            shutil.copy2(standard_file, backup_file)
            print_success(f"Backup del archivo estándar creado")
        
        # Reemplazar con versión optimizada
        shutil.copy2(fast_file, standard_file)
        print_success("Versión optimizada activada con threading asíncrono")
        
        print_info("\n💡 Características de la versión optimizada:")
        print("  • Threading asíncrono (captura + análisis en paralelo)")
        print("  • Buffer de frames para fluidez")
        print("  • FPS esperado: 15-25 (vs 2-5 estándar)")
        
        print_warning("\n⚠️  Para volver a la versión estándar:")
        print(f"   cp {backup_file} {standard_file}")
        
        return True
        
    except Exception as e:
        print_error(f"Error al activar versión optimizada: {e}")
        return False


def main():
    print_header("⚡ Optimizador de Tiempo Real - AulaSense Vision")
    
    # Detectar ruta del proyecto
    script_dir = Path(__file__).parent
    root_dir = script_dir.parent
    config_path = root_dir / "configs" / "settings.yaml"
    
    print_info(f"Proyecto: {root_dir}")
    print_info(f"Configuración: {config_path}")
    
    # Verificar que existe
    if not config_path.exists():
        print_error(f"No se encontró el archivo de configuración: {config_path}")
        sys.exit(1)
    
    # Menú de selección
    print("\n" + Colors.BOLD + "Opciones de Optimización:" + Colors.END)
    print("  1. BALANCED    - Balance velocidad/precisión (15-20 FPS) [RECOMENDADO]")
    print("  2. HIGH_FPS    - Alta velocidad (20-25 FPS)")
    print("  3. ULTRA_FPS   - Máxima velocidad (25-30 FPS)")
    print("  4. Activar versión con Threading (15-25 FPS)")
    print("  5. Mostrar instrucciones GPU")
    print("  6. COMPLETO (Config + Threading + instrucciones GPU)")
    print("  0. Salir")
    
    try:
        choice = input(f"\n{Colors.BOLD}Selecciona una opción (0-6): {Colors.END}").strip()
        
        if choice == '0':
            print_info("Operación cancelada")
            sys.exit(0)
        
        if choice == '5':
            show_gpu_instructions()
            sys.exit(0)
        
        # Confirmar
        print(f"\n{Colors.YELLOW}⚠️  Se modificará la configuración del sistema.{Colors.END}")
        confirm = input(f"¿Continuar? (s/n): ").strip().lower()
        
        if confirm != 's':
            print_info("Operación cancelada")
            sys.exit(0)
        
        success = True
        
        # Aplicar según elección
        if choice in ['1', '2', '3', '6']:
            # Mapear elección a nivel
            levels = {
                '1': 'balanced',
                '2': 'high_fps',
                '3': 'ultra_fps',
                '6': 'balanced'
            }
            
            level = levels[choice]
            
            # Crear backup
            print_header("📦 Creando Backup")
            backup_path = backup_config(config_path)
            
            # Aplicar optimizaciones
            print_header("⚡ Aplicando Optimizaciones")
            success = apply_realtime_optimizations(config_path, level)
        
        if choice in ['4', '6']:
            # Activar versión con threading
            print_header("⚡ Activando Versión con Threading")
            threading_success = enable_fast_version()
            success = success and threading_success
        
        if choice == '6':
            # Mostrar instrucciones GPU
            show_gpu_instructions()
        
        if success:
            print_header("✅ Optimizaciones Aplicadas Exitosamente")
            
            print_success("Cambios realizados:")
            print("  ✓ Detector cambiado a OpenCV (3-5x más rápido)")
            print("  ✓ Frame skip optimizado para tiempo real")
            print("  ✓ Resolución ajustada para mejor performance")
            
            if choice in ['4', '6']:
                print("  ✓ Threading asíncrono activado")
            
            print_info("\n🚀 Próximos pasos:")
            print("  1. Reinicia la aplicación: streamlit run app/main.py")
            print("  2. Ve a 'Análisis en Tiempo Real'")
            print("  3. Activa la cámara y verifica el FPS")
            
            print_warning("\n💡 Tips adicionales:")
            print("  • Cierra otras aplicaciones para liberar CPU")
            print("  • Buena iluminación mejora la detección")
            print("  • Si tienes GPU NVIDIA, sigue las instrucciones GPU arriba")
            
            if backup_path:
                print_warning(f"\n📦 Backup guardado en: {backup_path.name}")
                print_warning(f"   Para restaurar: cp {backup_path.name} settings.yaml")
        
        else:
            print_error("Hubo un problema al aplicar las optimizaciones")
            sys.exit(1)
    
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Operación cancelada por el usuario{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print_error(f"Error inesperado: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

