#!/usr/bin/env python3
"""
🚀 Script para Aplicar Optimizaciones Automáticamente
Aplica cambios de configuración para mejorar velocidad de procesamiento
"""

import sys
import yaml
from pathlib import Path
import shutil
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


def apply_speed_optimizations(config_path, level='medium'):
    """
    Aplica optimizaciones de velocidad al archivo de configuración
    
    Args:
        config_path: Ruta al archivo settings.yaml
        level: 'low', 'medium', 'high', 'ultra'
    """
    
    # Configuraciones por nivel
    configs = {
        'low': {
            'detector': 'opencv',
            'frame_skip': 7,
            'actions': ['emotion', 'age', 'gender'],
            'logging': 'INFO',
            'description': 'Ligera mejora (2-3x más rápido)'
        },
        'medium': {
            'detector': 'opencv',
            'frame_skip': 10,
            'actions': ['emotion', 'age', 'gender'],
            'logging': 'WARNING',
            'description': 'Balance velocidad/precisión (5-7x más rápido)'
        },
        'high': {
            'detector': 'opencv',
            'frame_skip': 15,
            'actions': ['emotion'],
            'logging': 'WARNING',
            'description': 'Alta velocidad (10-12x más rápido)'
        },
        'ultra': {
            'detector': 'opencv',
            'frame_skip': 20,
            'actions': ['emotion'],
            'logging': 'ERROR',
            'description': 'Máxima velocidad (15-20x más rápido)'
        }
    }
    
    if level not in configs:
        print_error(f"Nivel '{level}' no válido. Opciones: low, medium, high, ultra")
        return False
    
    config = configs[level]
    
    print_info(f"Aplicando optimizaciones nivel: {Colors.BOLD}{level.upper()}{Colors.END}")
    print_info(f"Descripción: {config['description']}")
    
    # Leer configuración actual
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            settings = yaml.safe_load(f)
    except Exception as e:
        print_error(f"Error al leer configuración: {e}")
        return False
    
    # Aplicar cambios
    changes = []
    
    # 1. Detector
    old_detector = settings.get('detector', {}).get('backend', 'unknown')
    if 'detector' not in settings:
        settings['detector'] = {}
    settings['detector']['backend'] = config['detector']
    changes.append(f"Detector: {old_detector} → {config['detector']}")
    
    # 2. Frame skip
    old_skip = settings.get('camera', {}).get('frame_skip', 'unknown')
    if 'camera' not in settings:
        settings['camera'] = {}
    settings['camera']['frame_skip'] = config['frame_skip']
    changes.append(f"Frame skip: {old_skip} → {config['frame_skip']}")
    
    # 3. Logging
    old_logging = settings.get('logging', {}).get('level', 'unknown')
    if 'logging' not in settings:
        settings['logging'] = {}
    settings['logging']['level'] = config['logging']
    changes.append(f"Logging: {old_logging} → {config['logging']}")
    
    # 4. Output
    if 'output' not in settings:
        settings['output'] = {}
    settings['output']['save_annotated_images'] = False
    changes.append(f"Save annotated images: False")
    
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


def show_recommendations():
    """Muestra recomendaciones adicionales"""
    print_header("💡 Recomendaciones Adicionales")
    
    print("1. En la interfaz web:")
    print("   • Aumenta 'Analizar 1 de cada N frames' según necesites")
    print("   • Desmarca 'Generar video procesado' si solo necesitas reportes")
    
    print("\n2. Para videos largos (>5 min):")
    print("   • Considera reducir resolución antes de procesar")
    print("   • Usa FFmpeg: ffmpeg -i input.mp4 -vf scale=1280:720 output.mp4")
    
    print("\n3. Para máxima precisión:")
    print("   • Restaura backup de configuración")
    print("   • Usa detector 'retinaface' (más lento pero más preciso)")
    
    print("\n4. Hardware:")
    print("   • Cierra otras aplicaciones para liberar RAM")
    print("   • Videos en SSD procesan más rápido que en HDD")


def main():
    print_header("🚀 Aplicador de Optimizaciones - AulaSense Vision")
    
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
    print("\n" + Colors.BOLD + "Niveles de Optimización:" + Colors.END)
    print("  1. LOW    - Ligera mejora (2-3x más rápido)")
    print("  2. MEDIUM - Balance (5-7x más rápido) [RECOMENDADO]")
    print("  3. HIGH   - Alta velocidad (10-12x más rápido)")
    print("  4. ULTRA  - Máxima velocidad (15-20x más rápido)")
    print("  5. Mostrar solo recomendaciones")
    print("  0. Salir")
    
    try:
        choice = input(f"\n{Colors.BOLD}Selecciona una opción (0-5): {Colors.END}").strip()
        
        if choice == '0':
            print_info("Operación cancelada")
            sys.exit(0)
        
        if choice == '5':
            show_recommendations()
            sys.exit(0)
        
        # Mapear elección a nivel
        levels = {
            '1': 'low',
            '2': 'medium',
            '3': 'high',
            '4': 'ultra'
        }
        
        if choice not in levels:
            print_error("Opción inválida")
            sys.exit(1)
        
        level = levels[choice]
        
        # Confirmar
        print(f"\n{Colors.YELLOW}⚠️  Se modificará el archivo de configuración.{Colors.END}")
        confirm = input(f"¿Continuar? (s/n): ").strip().lower()
        
        if confirm != 's':
            print_info("Operación cancelada")
            sys.exit(0)
        
        # Crear backup
        print_header("📦 Creando Backup")
        backup_path = backup_config(config_path)
        
        # Aplicar optimizaciones
        print_header("⚡ Aplicando Optimizaciones")
        success = apply_speed_optimizations(config_path, level)
        
        if success:
            print_header("✅ Optimizaciones Aplicadas Exitosamente")
            print_success("La configuración ha sido actualizada")
            print_info("Reinicia la aplicación para que los cambios surtan efecto")
            
            if backup_path:
                print_warning(f"Para restaurar: cp {backup_path.name} settings.yaml")
            
            show_recommendations()
            
        else:
            print_error("Hubo un problema al aplicar las optimizaciones")
            if backup_path:
                print_info("Tu configuración original está respaldada")
            sys.exit(1)
    
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Operación cancelada por el usuario{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print_error(f"Error inesperado: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

