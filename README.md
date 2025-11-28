# 🌍 Analizador de Gases de Efecto Invernadero (GEI)

Aplicación web para análisis espacial y temporal de mediciones de gases de efecto invernadero (CO₂, CH₄, N₂O) con metadatos experimentales desde archivos CSV de SoilFluxPro.

## 📋 Características

- **Carga de archivos CSV**: Procesa archivos de SoilFluxPro con MultiIndex (3 niveles de encabezado)
- **Lectura robusta**: Soporte multi-encoding (utf-8-sig, latin-1, cp1252) para caracteres especiales
- **Metadatos experimentales**: Extracción automática de Nomenclatura, Parcela, Área y Especie
- **Geolocalización**: Mapa interactivo satelital (Esri WorldImagery) con popups informativos
- **Análisis temporal**: Gráficas de series de tiempo por punto individual o grupo experimental
- **Análisis por grupo**: Comparación estadística por Nomenclatura, Parcela o Especie
- **Estadísticas descriptivas**: Media, min, max por grupo y gas
- **Gráficos de comparación**: Barras comparativas entre grupos
- **Verificación de datos**: Visualización de metadatos extraídos
- **Interfaz intuitiva**: Diseño moderno corporativo con colores azules y responsive

## 🚀 Instalación

### Opción 1: Instalación automática (recomendado)

1. **Doble clic en** `instalar.bat`
   - Crea automáticamente el entorno virtual
   - Instala todas las dependencias

2. **Doble clic en** `iniciar.bat`
   - Activa el entorno virtual
   - Inicia Streamlit
   - Abre el navegador automáticamente

### Opción 2: Instalación manual

1. **Navegar al directorio del proyecto**
   ```powershell
   cd "c:\Users\Usuario\Desktop\ANALISIS DE GEI EN SUELO\analizador-gei"
   ```

2. **Crear entorno virtual**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Instalar dependencias**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Iniciar aplicación**
   ```powershell
   streamlit run app.py
   ```

## 💻 Uso

### 1. Cargar datos
- Clic en "Buscar archivos" en la barra lateral
- Seleccionar archivo CSV de SoilFluxPro (ej: `ASA Datos SoilFluxPro Names.csv`)
- El sistema detectará automáticamente la codificación correcta

### 2. Verificar metadatos
- Al final de la aplicación, expandir "🔍 Verificar datos de metadatos"
- Revisar que las columnas Nomenclatura, Parcela, Área y Especie tengan valores correctos
- Confirmar que no aparezcan como "N/A" o "nan"

### 3. Explorar pestañas

#### 📋 Datos Crudos
- Tabla completa filtrable por punto de medición (point_id)
- Descarga de CSV filtrado

#### 🗺️ Geolocalización
- Mapa satelital con puntos de medición coloreados por gas seleccionado
- Popups con todos los datos: coordenadas, concentraciones, flujos, metadatos
- Selector de gas (CH₄, CO₂, N₂O)
- Selector de variable (concentración/flujo)

#### 📈 Gráficos Temporales
- Análisis individual por punto de medición
- Eje X: tiempo real o tiempo relativo (horas desde inicio)
- Variables: concentración promedio o flujo
- Validación automática de timestamps

#### 🌿 Análisis por Grupo
- **Selector de tipo**: Agrupar por Nomenclatura, Parcela o Especie
- **Selector de valor**: Elegir grupo específico a analizar
- **Resumen del grupo**: N° mediciones, puntos únicos, duración
- **Estadísticas por gas**: Min/Promedio/Máx/N para concentraciones y flujos
- **Gráfico temporal del grupo**: Serie de tiempo del grupo seleccionado
- **Gráfico de comparación**: Barras comparando promedios entre todos los grupos
- **Tabla de datos**: Visualización y descarga CSV del grupo

## 📊 Estructura de datos CSV

### Formato esperado
- **Encabezados**: 3 filas de MultiIndex
  - Fila 0: Categoría general
  - Fila 1: Nombre de variable o metadato
  - Fila 2: Unidades
- **Columnas principales**:
  - `Date Time`: Fecha y hora en formato datetime
  - `Name`: Identificador de cámara (ej: "Point 1", "Point 2")
  - `Lat` / `Lon`: Coordenadas GPS (WGS84)
  - `CH4 Mean`, `CO2 Mean`, `N2O Mean`: Concentraciones promedio
  - `fCH4`, `fCO2`, `fN2O`: Flujos
- **Columnas de metadatos** (en el nivel 1 del MultiIndex):
  - `Especie`: Especie vegetal o tratamiento
  - `Nomenclatura`: Código experimental (ej: "SASA-A", "SCSI-B")
  - `Parcela`: Grupo experimental (ej: "Sorgo Con Riego", "Sorgo Sin Riego")
  - `Área`: Área experimental (en m²)

### Ejemplo de estructura
```
                    |          Metadatos          |     CH4      |     CO2      |     N2O      |
Date Time | Name    | Especie | Nomenclatura | ... | CH4 Mean     | CO2 Mean     | N2O Mean     | ...
          |         |         |              | ... | (nmol/mol)   | (µmol/mol)   | (nmol/mol)   | ...
----------|---------|---------|--------------|-----|--------------|--------------|--------------|
...       | Point 1 | Sorgo   | SASA-A       | ... | 2.145        | 485.3        | 0.328        | ...
```

## 🛠️ Tecnologías utilizadas

- **Framework**: Streamlit 1.40.2
- **Análisis de datos**: pandas, numpy
- **Visualización**: plotly
- **Mapas**: folium con Esri WorldImagery
- **Streamlit components**: streamlit-folium

## 📁 Estructura del proyecto

```
analizador-gei/
│
├── app.py                 # Aplicación Streamlit principal
├── requirements.txt       # Dependencias Python
├── README.md             # Documentación
├── GUIA_USO.md           # Guía detallada de uso
├── instalar.bat          # Script de instalación automática
├── iniciar.bat           # Script de inicio rápido
│
└── templates/
    └── index.html        # (No usado - legacy de versión Flask)
```

## 🔧 Funcionalidades técnicas

### Lectura de CSV
```python
def leer_soilflux_csv(archivo):
    # Intenta múltiples codificaciones
    encodings = ['utf-8-sig', 'latin-1', 'cp1252']
    # Lee MultiIndex con header=[0,1,2]
    # Extrae metadatos del nivel 1
    # Forward fill para propagar valores
    # Convierte timestamp a datetime
    # Ordena por point_id y timestamp
```

### Extracción de metadatos
- Busca columnas en nivel 1 del MultiIndex
- Mapeo: `{'Especie': 'Especie', 'Nomenclatura': 'Nomenclatura', 'Parcela': 'Parcela', 'Área': 'Área'}`
- Asignación directa a DataFrame (no a diccionario)
- Limpieza: `.astype(str).str.strip()`
- Reemplazo de valores inválidos con `pd.NA`
- Forward fill (`.ffill()`) para propagar en filas consecutivas del mismo punto

### Validaciones
- Timestamps convertidos a datetime con `pd.to_datetime(..., errors='coerce')`
- Validación de datetime antes de gráficos: `pd.api.types.is_datetime64_any_dtype()`
- Filtrado de coordenadas inválidas (NaN)
- Ordenamiento seguro de point_id: `int(x) if str(x).isdigit() else 0`

## 🔍 Solución de problemas

### Metadatos aparecen como "N/A"
**Causa**: El CSV no tiene las columnas de metadatos en el nivel 1 del MultiIndex
**Solución**: 
1. Verificar estructura del CSV (debe tener 3 filas de encabezado)
2. Confirmar que los nombres exactos están en la fila 2 (nivel 1): "Especie", "Nomenclatura", "Parcela", "Área"
3. Usar "Verificar datos de metadatos" al final de la app para diagnosticar

### Errores de codificación
**Causa**: Caracteres especiales (tildes, ñ) en el CSV
**Solución**: El sistema intenta automáticamente utf-8-sig → latin-1 → cp1252

### TypeError con tiempo relativo
**Causa**: Timestamps como string en vez de datetime
**Solución**: Ya corregido - conversión a datetime DESPUÉS de crear DataFrame

### IndexError en ordenamiento de puntos
**Causa**: point_id con formato inesperado (no "Point N")
**Solución**: Ya corregido - verificación con `.isdigit()` antes de convertir a int

## 📝 Notas importantes

- Los archivos CSV deben tener **exactamente 3 filas de encabezado**
- Las columnas de metadatos deben estar en el **nivel 1** (segunda fila)
- Los valores de metadatos se propagan con `ffill()` - el primer valor válido se repite hacia abajo
- El mapa satelital requiere conexión a internet (Esri WorldImagery)
- Compatible con datos de SoilFluxPro

## 🎨 Personalización

### Cambiar colores corporativos
En `app.py`, buscar `PRIMARY_COLOR` y `SECONDARY_COLOR`:
```python
PRIMARY_COLOR = "#5DADE2"    # Azul claro
SECONDARY_COLOR = "#3498DB"  # Azul medio
```

### Agregar nuevas columnas de metadatos
En `leer_soilflux_csv()`, modificar `mapeo_metadatos`:
```python
mapeo_metadatos = {
    'Especie': 'Especie',
    'NuevoMetadato': 'nuevo_interno'
}
```

## 📧 Soporte

Para problemas:
1. Verificar logs en terminal de Streamlit
2. Usar "Verificar datos de metadatos" en la app
3. Revisar estructura del CSV con Excel/LibreOffice

## 🆕 Historial de cambios

### v2.0 (Actual)
- ✅ Migración de Flask a Streamlit
- ✅ Lectura multi-encoding robusta
- ✅ Extracción de metadatos experimentales
- ✅ Análisis por grupo (Nomenclatura/Parcela/Especie)
- ✅ Gráficos de comparación entre grupos
- ✅ Verificación de metadatos
- ✅ Mapa satelital con Esri WorldImagery
- ✅ Popups informativos con todos los datos
- ✅ Validación de datetime en gráficos

### v1.0
- Versión Flask original con archivos .82z

## 📄 Licencia

Proyecto educativo para análisis de datos ambientales de gases de efecto invernadero en suelos agrícolas.

## 📝 Notas

- Los archivos .82z son archivos ZIP con datos CSV internos
- La aplicación filtra automáticamente registros con coordenadas inválidas
- El mapa usa OpenStreetMap (no requiere API key)
- Compatible con datos de instrumentos LI-8250, LI-7810, LI-7820

## 🐛 Solución de problemas

**Error al cargar archivo:**
- Verificar que el archivo sea .82z válido
- Confirmar que contiene data.csv interno

**Mapa no se muestra:**
- Verificar conexión a internet (OpenStreetMap)
- Revisar que las coordenadas sean válidas

**Gráficas no aparecen:**
- Verificar que el archivo contenga las columnas esperadas
- Revisar consola del navegador (F12)

## 📧 Soporte

Para problemas o sugerencias, revisar los logs de Flask en la terminal.

## 📄 Licencia

Proyecto educativo para análisis de datos ambientales.
