# 🚀 Script de ejecución para Windows (PowerShell)
# AulaSense Vision

Write-Host "🎓 Iniciando AulaSense Vision..." -ForegroundColor Cyan

# Verificar si estamos en el directorio correcto
if (!(Test-Path "app/main.py")) {
    Write-Host "❌ Error: Ejecuta este script desde el directorio raíz de AulaSense-Vision" -ForegroundColor Red
    exit 1
}

# Verificar Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python encontrado: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python no encontrado. Instala Python 3.8+ primero." -ForegroundColor Red
    exit 1
}

# Verificar dependencias
Write-Host "`n📦 Verificando dependencias..." -ForegroundColor Yellow

if (!(Test-Path "venv")) {
    Write-Host "⚠️  No se encontró entorno virtual. ¿Deseas crear uno? (S/N)" -ForegroundColor Yellow
    $respuesta = Read-Host
    
    if ($respuesta -eq "S" -or $respuesta -eq "s") {
        Write-Host "📦 Creando entorno virtual..." -ForegroundColor Cyan
        python -m venv venv
        
        Write-Host "📦 Activando entorno virtual..." -ForegroundColor Cyan
        .\venv\Scripts\Activate.ps1
        
        Write-Host "📦 Instalando dependencias..." -ForegroundColor Cyan
        pip install -r requirements.txt
    }
} else {
    Write-Host "✅ Entorno virtual encontrado" -ForegroundColor Green
    Write-Host "📦 Activando entorno virtual..." -ForegroundColor Cyan
    .\venv\Scripts\Activate.ps1
}

# Crear directorios si no existen
if (!(Test-Path "logs")) { New-Item -ItemType Directory -Path logs | Out-Null }
if (!(Test-Path "data/outputs")) { New-Item -ItemType Directory -Path data/outputs | Out-Null }

Write-Host "`n✨ Iniciando aplicación Streamlit..." -ForegroundColor Cyan
Write-Host "🌐 La aplicación se abrirá en: http://localhost:8501`n" -ForegroundColor Green

# Ejecutar Streamlit
streamlit run app/main.py

Write-Host "`n👋 Aplicación cerrada." -ForegroundColor Yellow
