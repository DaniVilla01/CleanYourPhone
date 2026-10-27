# 📱 CleanYourPhone

**CleanYourPhone** es una herramienta de optimización avanzada para dispositivos Android inspirada en el proyecto `cleanyourtv`. A diferencia de las apps de limpieza comunes, CleanYourPhone actúa a nivel de sistema mediante ADB para eliminar el bloatware y la telemetría del fabricante.

## 🚀 Características
- **Debloat de Sistema**: Desactiva aplicaciones preinstaladas que no se pueden borrar normalmente.
- **Corte de Telemetría**: Bloquea servicios de recolección de datos en segundo plano.
- **Interfaz Smart TV**: Dashboard minimalista con efectos visuales modernos y fluidos.
- **Seguridad**: Sistema de snapshots para restaurar el estado original del móvil en cualquier momento.

## 🛠️ Instalación y Configuración

### 1. Requisitos Previos
- **ADB (Android Debug Bridge)**: Debe estar instalado en tu PC. [Descargar Platform Tools](https://developer.android.com/studio/releases/platform-tools).
- **Python 3.10+**: Instalado en tu computadora.
- **Móvil Android**: Con la **Depuración USB** activada en las Opciones de Desarrollador.

### 2. Instalación del Proyecto
Clona o descarga el proyecto y entra en la carpeta:
```bash
cd CleanYourPhone
```

Instala las dependencias necesarias:
```bash
pip install fastapi uvicorn pydantic
```

### 3. Cómo Ejecutar
1.  **Inicia el Servidor Backend**:
    ```bash
    python main.py
    ```
    El servidor correrá en `http://localhost:8000`.

2.  **Abre la Interfaz**:
    Abre el archivo `ui_prototype.html` en tu navegador preferido.

3.  **Conecta tu dispositivo**:
    Conecta el móvil por USB y asegúrate de aceptar la huella de la computadora en la pantalla del teléfono.

## ⚠️ Advertencia
Esta herramienta modifica configuraciones del sistema. Aunque incluye un sistema de respaldo, úsala bajo tu propia responsabilidad. No desactives paquetes marcados como **"High Risk"** a menos que sepas exactamente qué hacen.
