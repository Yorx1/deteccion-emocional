"""
🎓 AulaSense Vision - Sistema de Detección de Emociones y Estrés
Página principal y configuración global
"""
import streamlit as st
import sys
from pathlib import Path

# Agregar directorio raíz al path para imports
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from core import StressIndexCalculator

# ═══════════════════════════════════════════════════════════
# CONFIGURACIÓN DE LA PÁGINA
# ═══════════════════════════════════════════════════════════

st.set_page_config(
    page_title="AulaSense Vision - Detección de Emociones",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/yourusername/aulasense-vision',
        'Report a bug': 'https://github.com/yourusername/aulasense-vision/issues',
        'About': '# AulaSense Vision\nSistema de detección automática de emociones y estrés en tiempo real.'
    }
)

# ═══════════════════════════════════════════════════════════
# ESTILOS CSS
# ═══════════════════════════════════════════════════════════

# Cargar estilos personalizados
css_file = root_dir / "styles" / "custom.css"
if css_file.exists():
    with open(css_file) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
else:
    # CSS inline si no existe el archivo
    st.markdown("""
    <style>
        .main-header {
            font-size: 2.5rem;
            font-weight: bold;
            color: #1e3a8a;
            text-align: center;
            padding: 1rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .subtitle {
            text-align: center;
            color: #64748b;
            font-size: 1.2rem;
        }
        .alert-box {
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
            border-left: 4px solid;
        }
        .alert-danger { background-color: #fee2e2; border-color: #dc2626; color: #991b1b; }
        .alert-warning { background-color: #fef3c7; border-color: #f59e0b; color: #92400e; }
        .alert-success { background-color: #d1fae5; border-color: #10b981; color: #065f46; }
    </style>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# INICIALIZACIÓN DEL ESTADO DE SESIÓN
# ═══════════════════════════════════════════════════════════

def init_session_state():
    """Inicializa variables de estado de la sesión"""
    if 'stress_calculator' not in st.session_state:
        st.session_state.stress_calculator = StressIndexCalculator(max_history=100)
    
    if 'detector_backend' not in st.session_state:
        st.session_state.detector_backend = 'retinaface'
    
    if 'stress_threshold' not in st.session_state:
        st.session_state.stress_threshold = 40
    
    if 'analysis_window' not in st.session_state:
        st.session_state.analysis_window = 30

init_session_state()

# ═══════════════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════════════

st.markdown(
    '<h1 class="main-header">🎓 AulaSense Vision</h1>',
    unsafe_allow_html=True
)
st.markdown(
    '<p class="subtitle">Sistema de Detección Automática de Emociones y Estrés en Tiempo Real</p>',
    unsafe_allow_html=True
)

# ═══════════════════════════════════════════════════════════
# SIDEBAR - INFORMACIÓN Y NAVEGACIÓN
# ═══════════════════════════════════════════════════════════

with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/classroom.png", width=80)
    
    st.markdown("### 📖 Acerca del Sistema")
    st.info(
        """
        **AulaSense Vision** utiliza inteligencia artificial para detectar y 
        analizar emociones en tiempo real, permitiendo identificar niveles de 
        estrés en entornos educativos y laborales.
        """
    )
    
    st.markdown("### 🎯 Funcionalidades")
    st.markdown("""
    - 📹 **Análisis en Tiempo Real**: Detección multi-rostro desde cámara
    - 📁 **Análisis de Imágenes**: Procesamiento de imágenes estáticas
    - 🎬 **Análisis de Videos**: Procesamiento completo con video de salida
    - 👤 **Enrollment desde Video**: Registro automático de participantes
    - 📊 **Dashboard de Reportes**: Visualización y exportación de datos
    """)
    
    st.markdown("---")
    
    st.markdown("### ⚙️ Configuración Global")
    
    detector = st.selectbox(
        "Detector Facial:",
        ['retinaface', 'mtcnn', 'opencv', 'ssd'],
        index=['retinaface', 'mtcnn', 'opencv', 'ssd'].index(
            st.session_state.detector_backend
        ),
        help="Motor de detección de rostros"
    )
    st.session_state.detector_backend = detector
    
    threshold = st.slider(
        "Umbral de Estrés (%):",
        min_value=20,
        max_value=80,
        value=st.session_state.stress_threshold,
        step=5,
        help="Porcentaje a partir del cual se considera estrés alto"
    )
    st.session_state.stress_threshold = threshold
    
    window = st.slider(
        "Ventana de Análisis:",
        min_value=10,
        max_value=50,
        value=st.session_state.analysis_window,
        step=5,
        help="Número de detecciones a considerar"
    )
    st.session_state.analysis_window = window
    
    st.markdown("---")
    
    # Botón de reinicio
    if st.button("🗑️ Limpiar Historial", use_container_width=True):
        st.session_state.stress_calculator.reset()
        st.success("✅ Historial limpiado")
        st.rerun()
    
    st.markdown("---")
    
    st.markdown("### 📋 Categorías de Emociones")
    st.markdown("""
    **Negativas:**
    - 😠 Enojado
    - 😰 Miedo  
    - 😢 Triste
    - 🤢 Disgusto
    
    **Positivas:**
    - 😊 Feliz
    - 😲 Sorpresa
    
    **Neutral:**
    - 😐 Neutral
    """)

# ═══════════════════════════════════════════════════════════
# CONTENIDO PRINCIPAL
# ═══════════════════════════════════════════════════════════

st.markdown("## 🚀 Comenzar")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown("""
    <div style='padding: 1.5rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                border-radius: 10px; color: white; text-align: center;'>
        <h4>📹 Tiempo Real</h4>
        <p style='font-size: 0.85rem;'>Análisis desde cámara</p>
    </div>
    """, unsafe_allow_html=True)
    
with col2:
    st.markdown("""
    <div style='padding: 1.5rem; background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); 
                border-radius: 10px; color: white; text-align: center;'>
        <h4>📁 Imágenes</h4>
        <p style='font-size: 0.85rem;'>Análisis de fotos</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div style='padding: 1.5rem; background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); 
                border-radius: 10px; color: white; text-align: center;'>
        <h4>🎬 Videos</h4>
        <p style='font-size: 0.85rem;'>Procesa videos</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div style='padding: 1.5rem; background: linear-gradient(135deg, #30cfd0 0%, #330867 100%); 
                border-radius: 10px; color: white; text-align: center;'>
        <h4>👤 Enrollment</h4>
        <p style='font-size: 0.85rem;'>Registrar personas</p>
    </div>
    """, unsafe_allow_html=True)

with col5:
    st.markdown("""
    <div style='padding: 1.5rem; background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); 
                border-radius: 10px; color: white; text-align: center;'>
        <h4>📊 Reportes</h4>
        <p style='font-size: 0.85rem;'>Estadísticas</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

st.markdown("### 📌 Navegación")
st.info(
    """
    👈 **Usa el menú lateral izquierdo** para navegar entre las diferentes 
    funcionalidades del sistema. Cada sección ofrece herramientas especializadas 
    para el análisis emocional.
    """
)

# Estadísticas rápidas
if st.session_state.stress_calculator.analysis_data.total_detections > 0:
    st.markdown("### 📊 Resumen Actual")
    
    calc = st.session_state.stress_calculator
    data = calc.analysis_data
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Detecciones", data.total_detections)
    
    with col2:
        st.metric("Negativas", f"{data.negative_percentage:.1f}%")
    
    with col3:
        current_stress = calc.calculate_stress_index(st.session_state.analysis_window)
        st.metric("Índice de Estrés", f"{current_stress:.1f}%")
    
    with col4:
        st.metric("Alertas", data.stress_alerts)

# ═══════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════

st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #64748b; padding: 2rem;'>
    <p><strong>AulaSense Vision v1.0</strong></p>
    <p>Sistema de Detección de Emociones y Estrés | Powered by DeepFace & Streamlit</p>
    <p style='font-size: 0.9rem;'>
        🔒 Procesamiento local | 🎯 Multi-rostro | 📊 Análisis en tiempo real
    </p>
</div>
""", unsafe_allow_html=True)
