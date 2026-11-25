#!/bin/bash
# Script de inicio del servidor backend Buganvilla Tours (Puerto 5050 en macOS para evitar conflicto AirPlay en 5000)
cd "$(dirname "$0")"

export PORT="${PORT:-5050}"

if [ ! -d "venv" ]; then
    echo "📦 Creando entorno virtual..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

echo "============================================================"
echo "🌴 BUGANVILLA TOURS E.I.R.L. - MOTOR DE RESERVAS Y PAGOS 🇵🇪"
echo "============================================================"
echo "📍 Servidor iniciado en: http://127.0.0.1:${PORT}"
echo "📖 Health check:        http://127.0.0.1:${PORT}/api/health"
echo "🏜️ Catálogo de tours:   http://127.0.0.1:${PORT}/api/tours"
echo "💬 Soporte WhatsApp:    +51 956 623 396"
echo "============================================================"
echo "Presiona Ctrl+C para detener el servidor."
echo ""

python3 -m backend.app
