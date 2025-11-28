# 🚀 GUÍA RÁPIDA DE USO

## Pasos para usar el Analizador de GEI

### 1️⃣ Instalar dependencias (solo la primera vez)
```
Hacer doble clic en: instalar.bat
```
Esto instalará Flask, pandas, numpy y plotly.

### 2️⃣ Iniciar la aplicación
```
Hacer doble clic en: iniciar.bat
```

### 3️⃣ Abrir en el navegador
```
Ir a: http://localhost:5000
```

### 4️⃣ Usar la aplicación

1. **Clic en "📂 Seleccionar Archivo"**
   - Buscar un archivo .82z
   - Ejemplo: `82m-0625-20250911100036.82z`

2. **Clic en "🔬 Analizar Datos"**
   - Esperar unos segundos mientras procesa

3. **Explorar los resultados:**
   
   #### 📊 Estadísticas
   - Verás 3 tarjetas (CO₂, CH₄, N₂O)
   - Cada una muestra: media, mediana, mínimo, máximo, etc.

   #### 🗺️ Mapa Interactivo
   - Puntos de medición geolocalizados
   - Usa el menú desplegable para cambiar entre gases
   - Puedes hacer zoom y arrastrar el mapa
   - Al pasar el mouse sobre los puntos, verás los valores

   #### 📈 Gráficas de Tiempo
   - 3 gráficas mostrando cómo varían las concentraciones
   - Puedes hacer zoom seleccionando un área
   - Doble clic para restablecer

   #### 📊 Histogramas
   - Muestran la distribución de valores
   - Ayudan a identificar patrones y valores atípicos

### 5️⃣ Analizar más archivos
- Simplemente selecciona otro archivo .82z
- Clic en "Analizar Datos" nuevamente

### 6️⃣ Detener la aplicación
- En la ventana de comando, presiona `Ctrl + C`
- O simplemente cierra la ventana

---

## ⚡ Atajos de teclado en las gráficas

- **Zoom**: Seleccionar área con el mouse
- **Pan**: Mantener y arrastrar
- **Reset**: Doble clic
- **Guardar imagen**: Botón de cámara en la esquina

---

## 🎯 Ejemplo de análisis

**Archivo de ejemplo:** 
```
82m-0625-202509111000-202509111548/2025/09/11/82m-0625-20250911100036.82z
```

**Qué verás:**
- ~500-1000 mediciones por archivo
- Trayectoria GPS de las mediciones
- Variación temporal de cada gas
- Estadísticas completas

---

## ❗ Solución rápida de problemas

**La página no carga:**
- Verificar que iniciar.bat esté ejecutándose
- Intentar: http://127.0.0.1:5000

**Error al cargar archivo:**
- Verificar que sea un archivo .82z
- Intentar con otro archivo

**Gráficas en blanco:**
- El archivo puede no tener datos válidos
- Verificar la consola de Python para errores

---

## 💡 Consejos

1. **Archivos grandes**: Pueden tardar 10-30 segundos en procesar
2. **Múltiples archivos**: Analiza uno a la vez para mejor rendimiento
3. **Exportar gráficas**: Usa el botón de cámara en cada gráfica
4. **Comparar datos**: Toma capturas de pantalla de diferentes archivos

---

## 📞 Información técnica

- **Puerto**: 5000
- **Host**: localhost (solo accesible en tu computadora)
- **Tamaño máximo**: 50 MB por archivo
- **Formatos soportados**: .82z (archivo ZIP con data.csv)

---

¡Listo para empezar! 🎉
