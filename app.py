"""
Aplicativo de análisis de datos SoilFlux Pro
Desarrollado para visualización de campañas de medición de gases de efecto invernadero en suelo
Versión optimizada para CSV exportado directamente de SoilFluxPro

Características principales:
- Lectura de CSV con estructura fija de SoilFluxPro
- Análisis por gas individual o todos los gases
- Separación clara entre concentraciones (mean) y flujos (LIN)
- Gráficos temporales con tiempo real o relativo
- Mapa satelital interactivo
"""

import streamlit as st
import pandas as pd
import numpy as np
from io import BytesIO
import folium
from streamlit_folium import st_folium
import plotly.express as px
import plotly.graph_objects as go
import branca.colormap as cm
import traceback

# =====================================================================
# CONFIGURACIÓN DE PÁGINA Y TEMA VISUAL
# =====================================================================

st.set_page_config(
    page_title="Análisis de GEI en suelo",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================================
# CSS PERSONALIZADO - TEMA CORPORATIVO AZUL CELESTE
# =====================================================================

st.markdown("""
<style>
    /* Importar fuente moderna */
    @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap');
    
    /* Variables de color corporativo */
    :root {
        --primary-blue: #5DADE2;        /* Azul celeste claro principal */
        --secondary-blue: #3498DB;      /* Azul más oscuro secundario */
        --accent-green: #58D68D;        /* Verde suave para acentos positivos */
        --accent-orange: #F39C12;       /* Naranja para alertas */
        --accent-red: #EC7063;          /* Rojo suave para valores altos */
        --bg-light: #F8F9FA;            /* Gris muy claro para fondo */
        --card-white: #FFFFFF;          /* Blanco para tarjetas */
        --text-dark: #2C3E50;           /* Texto oscuro principal */
        --text-muted: #7F8C8D;          /* Texto secundario */
    }
    
    /* Aplicar fuente Roboto globalmente */
    html, body, [class*="css"] {
        font-family: 'Roboto', sans-serif;
    }
    
    /* Fondo general de la aplicación */
    .main {
        background-color: var(--bg-light);
    }
    
    /* Estilo de encabezados - MÁS GRANDES Y LLAMATIVOS */
    h1 {
        color: var(--secondary-blue);
        font-weight: 800;
        font-size: 3.5rem;
        margin-bottom: 0.8rem;
        text-align: left;
        letter-spacing: -0.5px;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.05);
    }
    
    h2 {
        color: var(--primary-blue);
        font-weight: 700;
        font-size: 2.5rem;
        margin-top: 2rem;
        margin-bottom: 1.5rem;
        letter-spacing: -0.3px;
    }
    
    h3 {
        color: var(--secondary-blue);
        font-weight: 600;
        font-size: 1.8rem;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
    }
    
    /* Tarjetas con sombra y bordes redondeados */
    .stApp [data-testid="stVerticalBlock"] > [style*="flex-direction: column"] > [data-testid="stVerticalBlock"] {
        background-color: var(--card-white);
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    
    /* Métricas mejoradas - MÁS GRANDES */
    [data-testid="stMetricValue"] {
        font-size: 2.8rem;
        font-weight: 800;
        color: var(--secondary-blue);
        text-shadow: 2px 2px 4px rgba(0,0,0,0.05);
    }
    
    [data-testid="stMetricLabel"] {
        font-size: 1.1rem;
        color: var(--text-muted);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Barra lateral */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, var(--primary-blue) 0%, var(--secondary-blue) 100%);
    }
    
    [data-testid="stSidebar"] .css-1d391kg, 
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {
        color: white !important;
    }
    
    /* Pestañas estilizadas - MÁS GRANDES Y LLAMATIVAS */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background-color: transparent;
        width: 100%;
        display: flex;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: linear-gradient(135deg, #E8F4F8 0%, #D6EAF8 100%);
        border-radius: 12px 12px 0 0;
        padding: 20px 40px;
        font-weight: 600;
        font-size: 1.3rem;
        color: var(--text-dark);
        flex: 1;
        text-align: center;
        transition: all 0.3s ease;
        border: 3px solid transparent;
        margin: 0 2px;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: linear-gradient(135deg, #D6EAF8 0%, #AED6F1 100%);
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(93, 173, 226, 0.3);
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, var(--primary-blue) 0%, var(--secondary-blue) 100%);
        color: white;
        font-weight: 700;
        font-size: 1.4rem;
        border: 3px solid white;
        box-shadow: 0 6px 20px rgba(52, 152, 219, 0.4);
        transform: translateY(-3px);
    }
    
    /* Botones principales */
    .stButton > button {
        background-color: var(--secondary-blue);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 1.5rem;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        background-color: var(--primary-blue);
        box-shadow: 0 4px 12px rgba(93, 173, 226, 0.4);
    }
    
    /* Selectbox y controles */
    .stSelectbox > div > div {
        border-radius: 8px;
        border-color: var(--primary-blue);
    }
    
    /* Info boxes */
    .stAlert {
        border-radius: 8px;
        border-left: 4px solid var(--primary-blue);
    }
    
    /* Expanders */
    .streamlit-expanderHeader {
        background-color: #E8F4F8;
        border-radius: 8px;
        font-weight: 500;
    }
    
    /* Dataframes */
    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
    }
    
    /* Dividers más suaves */
    hr {
        border-color: #E8F4F8;
        margin: 2rem 0;
    }
</style>
""", unsafe_allow_html=True)

# =====================================================================
# CONFIGURACIÓN DE GASES Y UNIDADES
# =====================================================================

# Configuración completa de gases, columnas y unidades
GASES_CONFIG = {
    'CH4': {
        'nombre': 'CH₄',
        'col_conc': 'ch4_mean',
        'col_flux': 'fch4',
        'unidad_conc': 'nmol/mol',
        'unidad_flux': 'nmol/m²/s',
        'color': '#FF6B6B'  # Rojo
    },
    'CO2': {
        'nombre': 'CO₂',
        'col_conc': 'co2_mean',
        'col_flux': 'fco2',
        'unidad_conc': 'µmol/mol',
        'unidad_flux': 'µmol/m²/s',
        'color': '#4ECDC4'  # Turquesa
    },
    'N2O': {
        'nombre': 'N₂O',
        'col_conc': 'n2o_mean',
        'col_flux': 'fn2o',
        'unidad_conc': 'nmol/mol',
        'unidad_flux': 'nmol/m²/s',
        'color': '#95E1D3'  # Verde agua
    }
}

# =====================================================================
# FUNCIONES AUXILIARES
# =====================================================================

def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """
    Calcula la distancia entre dos puntos geográficos usando la fórmula de Haversine
    
    Parámetros:
    -----------
    lat1, lon1 : float
        Latitud y longitud del primer punto (en grados)
    lat2, lon2 : float
        Latitud y longitud del segundo punto (en grados)
    
    Retorna:
    --------
    float
        Distancia en metros
    """
    from math import radians, sin, cos, sqrt, atan2
    
    # Radio de la Tierra en metros
    R = 6371000
    
    # Convertir grados a radianes
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    
    # Fórmula de Haversine
    a = sin(delta_lat/2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    
    distancia = R * c
    return distancia

# =====================================================================
# FUNCIONES DE LECTURA Y PROCESAMIENTO
# =====================================================================

def leer_soilflux_csv(archivo_bytes):
    """
    Lee un archivo CSV exportado de SoilFluxPro con estructura fija
    Incluye manejo robusto de encoding y metadatos
    
    Estructura esperada:
    - Fila 1: Nombre de instrumento (LI-8250, CHAMBER, LI-7810, etc.)
    - Fila 2: Nombre de variable (DATE_TIME initial_value, SERIAL_NUMBER, etc.)
    - Fila 3: Unidades ([YYYY-MM-DD HH:MM:SS], [#], [degrees], etc.)
    - Fila 4+: Datos
    
    Parámetros:
    -----------
    archivo_bytes : bytes
        Contenido del archivo CSV
    
    Retorna:
    --------
    tuple : (df_vista, encoding_usado)
        df_vista: DataFrame con columnas estandarizadas
        encoding_usado: string con el encoding que funcionó
    """
    # Intentar múltiples encodings en orden
    encodings = ['utf-8-sig', 'latin-1', 'cp1252']
    df_raw = None
    encoding_usado = None
    
    for encoding in encodings:
        try:
            # Leer CSV con las 3 filas de encabezado como MultiIndex
            df_raw = pd.read_csv(BytesIO(archivo_bytes), header=[0, 1, 2], 
                                low_memory=False, encoding=encoding)
            encoding_usado = encoding
            break
        except UnicodeDecodeError:
            continue
        except Exception as e:
            # Si falla por otro motivo, guardar el error pero continuar
            continue
    
    if df_raw is None or encoding_usado is None:
        raise ValueError(
            "No se logró leer el archivo CSV por problemas de codificación. "
            "Exporta el CSV directamente desde SoilFluxPro."
        )
    
    try:
        
        # Mapeo fijo de columnas basado en la estructura de SoilFluxPro
        # Formato: (nivel1_variable, nivel2_unidad): nombre_interno
        mapeo_columnas = {
            # Timestamp
            ('DATE_TIME initial_value', '[YYYY-MM-DD HH:MM:SS]'): 'timestamp',
            # Identificador de cámara
            ('SERIAL_NUMBER', '[#]'): 'chamber_id',
            # Coordenadas
            ('LATITUDE', '[degrees]'): 'lat',
            ('LONGITUDE', '[degrees]'): 'lon',
            # Concentraciones medias
            ('CH4_DRY mean', '[nmol+1mol-1]'): 'ch4_mean',
            ('CO2_DRY mean', '[umol+1mol-1]'): 'co2_mean',
            ('N2O_DRY mean', '[nmol+1mol-1]'): 'n2o_mean',
            # Flujos lineales
            ('FCH4_DRY LIN', '[nmol+1m-2s-1]'): 'fch4',
            ('FCO2_DRY LIN', '[umol+1m-2s-1]'): 'fco2',
            ('FN2O_DRY LIN', '[nmol+1m-2s-1]'): 'fn2o'
        }
        
        # Mapeo de columnas de metadatos (pueden no tener unidades específicas)
        mapeo_metadatos = {
            'Especie': 'Especie',
            'Nomenclatura': 'Nomenclatura',
            'Parcela': 'Parcela',
            'Área': 'Área'
        }
        
        # Construir DataFrame de vista con columnas renombradas
        datos_vista = {}
        columnas_faltantes = []
        
        for (var, unidad), nombre_interno in mapeo_columnas.items():
            # Buscar la columna en el MultiIndex
            columna_encontrada = None
            
            for col in df_raw.columns:
                # col es una tupla de 3 niveles: (instrumento, variable, unidad)
                nivel_var = str(col[1]).strip()
                nivel_unidad = str(col[2]).strip()
                
                # Comparar variable y unidad
                if var.strip() == nivel_var and unidad.strip() == nivel_unidad:
                    columna_encontrada = col
                    break
            
            if columna_encontrada is None:
                columnas_faltantes.append(f"{var} {unidad}")
                continue
            
            # Extraer datos de la columna
            datos_vista[nombre_interno] = df_raw[columna_encontrada].copy()
        
        # Validar que se encontraron todas las columnas necesarias
        if columnas_faltantes:
            st.error(f"❌ Faltan las siguientes columnas en el CSV:")
            for col in columnas_faltantes:
                st.error(f"  • {col}")
            st.error("Verifica que el archivo CSV tenga la estructura correcta de SoilFluxPro")
            return None
        
        # Crear DataFrame de vista (sin conversiones todavía)
        df_vista = pd.DataFrame(datos_vista)
        
        # ====== PROCESAR COLUMNAS DE METADATOS ======
        # Buscar columnas de metadatos en el MultiIndex
        metadatos_encontrados = {}
        
        for nombre_meta, nombre_interno in mapeo_metadatos.items():
            columna_meta = None
            
            # Buscar en todos los niveles del MultiIndex
            for col in df_raw.columns:
                # Buscar en nivel de variable (índice 1) - el más común
                nivel_var = str(col[1]).strip()
                if nombre_meta.strip().lower() == nivel_var.lower():
                    columna_meta = col
                    metadatos_encontrados[nombre_interno] = True
                    break
                
                # Buscar también en nivel 0 por si acaso
                nivel_0 = str(col[0]).strip()
                if nombre_meta.strip().lower() == nivel_0.lower():
                    columna_meta = col
                    metadatos_encontrados[nombre_interno] = True
                    break
            
            if columna_meta is not None:
                # Extraer datos de la columna encontrada y convertir a string
                df_vista[nombre_interno] = df_raw[columna_meta].astype(str).str.strip()
            else:
                # Si no existe en el CSV, crear columna vacía (no NaN)
                df_vista[nombre_interno] = ""
                metadatos_encontrados[nombre_interno] = False
        
        # ====== CONVERTIR TIPOS DE DATOS DE FORMA ROBUSTA ======
        # Convertir timestamp a datetime (CRUCIAL para gráficos temporales)
        df_vista['timestamp'] = pd.to_datetime(
            df_vista['timestamp'], 
            errors='coerce',
            dayfirst=True,
            format=None
        )
        
        # Convertir coordenadas a float
        for col in ['lat', 'lon']:
            if col in df_vista.columns:
                df_vista[col] = pd.to_numeric(df_vista[col], errors='coerce')
        
        # Convertir concentraciones y flujos a float
        columnas_numericas = ['ch4_mean', 'co2_mean', 'n2o_mean', 'fch4', 'fco2', 'fn2o']
        for col in columnas_numericas:
            if col in df_vista.columns:
                df_vista[col] = pd.to_numeric(df_vista[col], errors='coerce')
        
        # ====== PROCESAR COLUMNAS DE METADATOS COMO TEXTO PURO ======
        columnas_metadatos = ['Especie', 'Nomenclatura', 'Parcela', 'Área']
        for col in columnas_metadatos:
            if col in df_vista.columns:
                # Asegurar que sea string
                df_vista[col] = df_vista[col].astype(str).str.strip()
                
                # Reemplazar solo valores completamente vacíos o 'nan' literal
                # NO reemplazar texto válido
                df_vista[col] = df_vista[col].replace({
                    'nan': '',
                    'None': '',
                    '<NA>': '',
                    'NaN': ''
                })
                
                # Aplicar forward fill SOLO si la columna tiene al menos un valor válido
                valores_no_vacios = df_vista[col][df_vista[col] != '']
                if len(valores_no_vacios) > 0:
                    # Usar ffill para propagar valores hacia abajo
                    df_vista[col] = df_vista[col].replace('', pd.NA).ffill().fillna('')
                
                # Asegurar que quede como string al final
                df_vista[col] = df_vista[col].astype(str)
        
        # Crear point_id único para cada combinación de lat/lon
        if 'lat' in df_vista.columns and 'lon' in df_vista.columns:
            df_vista['point_id'] = df_vista.groupby(['lat', 'lon']).ngroup().add(1).astype(str)
        else:
            df_vista['point_id'] = range(1, len(df_vista) + 1)
        
        # Eliminar filas completamente vacías
        df_vista = df_vista.dropna(how='all')
        
        # Validar que hay datos después de la limpieza
        if len(df_vista) == 0:
            st.error("❌ No hay datos válidos en el archivo CSV después de la limpieza")
            return None, encoding_usado
        
        # Ordenar columnas en el orden especificado
        columnas_orden = ["timestamp", "chamber_id", "lat", "lon", 
                         "ch4_mean", "co2_mean", "n2o_mean", 
                         "fch4", "fco2", "fn2o", 
                         "Nomenclatura", "Parcela", "Área", "Especie", "point_id"]
        
        # Solo incluir columnas que existan
        columnas_orden = [c for c in columnas_orden if c in df_vista.columns]
        df_vista = df_vista[columnas_orden]
        
        return df_vista, encoding_usado, metadatos_encontrados
    
    except ValueError as e:
        st.error(f"❌ {str(e)}")
        return None, None
    except Exception as e:
        st.error(f"❌ Error al procesar el archivo CSV: {str(e)}")
        st.info("💡 Asegúrate de que el archivo sea un CSV exportado directamente de SoilFluxPro con las 3 filas de encabezado")
        return None, None


def calcular_tiempo_relativo(timestamp):
    """
    Calcula el tiempo relativo desde el primer registro (en horas)
    NO realiza operaciones de media/suma sobre timestamps
    
    Parámetros:
    -----------
    timestamp : Series
        Columna de datetime
    
    Retorna:
    --------
    Series : tiempo en horas desde el inicio
    """
    if timestamp is None or timestamp.isna().all():
        return None
    
    tiempo_inicial = timestamp.min()
    tiempo_relativo = (timestamp - tiempo_inicial).dt.total_seconds() / 3600
    return tiempo_relativo


def obtener_config_gas(gas_codigo):
    """
    Obtiene la configuración de un gas específico
    
    Parámetros:
    -----------
    gas_codigo : str
        Código del gas ('CH4', 'CO2', 'N2O')
    
    Retorna:
    --------
    dict : configuración del gas
    """
    return GASES_CONFIG.get(gas_codigo, None)


# =====================================================================
# FUNCIONES DE VISUALIZACIÓN
# =====================================================================

def mostrar_kpis(df_vista, gas_seleccionado='Todos los gases'):
    """
    Muestra tarjetas KPI con estadísticas de los gases
    Solo opera sobre columnas numéricas (nunca sobre timestamp)
    
    Parámetros:
    -----------
    df_vista : DataFrame
        DataFrame con estructura estandarizada
    gas_seleccionado : str
        Gas a mostrar ('CH4', 'CO2', 'N2O', 'Todos los gases')
    """
    st.subheader("📊 Indicadores Clave")
    
    if gas_seleccionado == 'Todos los gases':
        st.info("📌 Mostrando resumen global de todos los gases")
        gases_mostrar = list(GASES_CONFIG.keys())
    else:
        gases_mostrar = [gas_seleccionado]
    
    # Mostrar KPIs para cada gas seleccionado
    for gas_code in gases_mostrar:
        config = GASES_CONFIG[gas_code]
        
        st.markdown(f"### {config['nombre']} ({gas_code})")
        
        # Crear dos filas: una para concentración y otra para flujo
        st.markdown(f"**Concentración promedio** ({config['unidad_conc']})")
        col1, col2, col3 = st.columns(3)
        
        col_conc = config['col_conc']
        if col_conc in df_vista.columns:
            datos_conc = df_vista[col_conc].dropna()
            if len(datos_conc) > 0:
                col1.metric("Mín concentración", f"{datos_conc.min():.2f}")
                col2.metric("Prom concentración", f"{datos_conc.mean():.2f}")
                col3.metric("Máx concentración", f"{datos_conc.max():.2f}")
            else:
                col1.metric("Mín concentración", "N/A")
                col2.metric("Prom concentración", "N/A")
                col3.metric("Máx concentración", "N/A")
        else:
            col1.metric("Mín concentración", "N/A")
            col2.metric("Prom concentración", "N/A")
            col3.metric("Máx concentración", "N/A")
        
        st.markdown(f"**Flujo** ({config['unidad_flux']})")
        col4, col5, col6 = st.columns(3)
        
        col_flux = config['col_flux']
        if col_flux in df_vista.columns:
            datos_flux = df_vista[col_flux].dropna()
            if len(datos_flux) > 0:
                col4.metric("Mín flujo", f"{datos_flux.min():.4f}")
                col5.metric("Prom flujo", f"{datos_flux.mean():.4f}")
                col6.metric("Máx flujo", f"{datos_flux.max():.4f}")
            else:
                col4.metric("Mín flujo", "N/A")
                col5.metric("Prom flujo", "N/A")
                col6.metric("Máx flujo", "N/A")
        else:
            col4.metric("Mín flujo", "N/A")
            col5.metric("Prom flujo", "N/A")
            col6.metric("Máx flujo", "N/A")
        
        st.divider()


def crear_grafico_temporal(df_vista, gas_codigo, tipo_variable, eje_x_opcion):
    """
    Crea un gráfico de línea temporal con Plotly
    Usa timestamp solo como eje X, nunca para operaciones de media
    
    Parámetros:
    -----------
    df_vista : DataFrame
        DataFrame con estructura estandarizada (ya debe estar ordenado por timestamp)
    gas_codigo : str
        Código del gas ('CH4', 'CO2', 'N2O')
    tipo_variable : str
        Tipo de variable ('Concentración promedio' o 'Flujo')
    eje_x_opcion : str
        Tipo de eje X ('Tiempo real' o 'Tiempo relativo horas')
    """
    # Obtener configuración del gas
    config = obtener_config_gas(gas_codigo)
    if not config:
        st.error(f"Gas no válido: {gas_codigo}")
        return
    
    # Determinar columna a graficar
    if tipo_variable == 'Concentración promedio':
        columna_y = config['col_conc']
        unidad = config['unidad_conc']
        titulo_var = f"Concentración promedio de {config['nombre']}"
    else:  # 'Flujo'
        columna_y = config['col_flux']
        unidad = config['unidad_flux']
        titulo_var = f"Flujo de {config['nombre']}"
    
    if columna_y not in df_vista.columns:
        st.warning(f"No se puede crear el gráfico: la columna {columna_y} no existe")
        return
    
    # Preparar datos para graficar (filtrar valores válidos)
    df_grafico = df_vista[['timestamp', columna_y]].dropna().copy()
    
    if len(df_grafico) == 0:
        st.warning("No hay datos válidos para graficar")
        return
    
    # Asegurar que timestamp sea datetime (por si acaso)
    if not pd.api.types.is_datetime64_any_dtype(df_grafico['timestamp']):
        df_grafico['timestamp'] = pd.to_datetime(df_grafico['timestamp'], errors='coerce')
        df_grafico = df_grafico.dropna(subset=['timestamp'])
    
    if len(df_grafico) == 0:
        st.warning("No hay timestamps válidos para graficar")
        return
    
    # Ordenar por timestamp
    df_grafico = df_grafico.sort_values('timestamp')
    
    # Determinar eje X según la opción seleccionada
    if eje_x_opcion == 'Tiempo relativo horas':
        # Calcular tiempo relativo
        t_rel_horas = (df_grafico['timestamp'] - df_grafico['timestamp'].min()).dt.total_seconds() / 3600
        df_grafico['eje_x'] = t_rel_horas
        xlabel = 'Tiempo desde inicio (horas)'
        titulo_eje = "vs tiempo relativo (horas)"
    else:  # 'Tiempo real'
        df_grafico['eje_x'] = df_grafico['timestamp']
        xlabel = 'Fecha y Hora'
        titulo_eje = "vs tiempo real"
    
    # Crear título dinámico
    titulo = f"{titulo_var} {titulo_eje}"
    subtitulo = f"Unidad: {unidad}"
    
    # Crear gráfico con Plotly
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df_grafico['eje_x'],
        y=df_grafico[columna_y],
        mode='lines+markers',
        name=config['nombre'],
        line=dict(color=config['color'], width=2),
        marker=dict(size=6, color=config['color']),
        hovertemplate=f'<b>{xlabel}</b>: %{{x}}<br><b>{titulo_var}</b>: %{{y:.4f}} {unidad}<extra></extra>'
    ))
    
    fig.update_layout(
        title=f"{titulo}<br><sub>{subtitulo}</sub>",
        xaxis_title=xlabel,
        yaxis_title=f"{titulo_var} ({unidad})",
        hovermode='x unified',
        height=500,
        showlegend=False
    )
    
    st.plotly_chart(fig, use_container_width=True)


def crear_tabla_resumen(df_vista, gas_seleccionado='Todos los gases'):
    """
    Crea una tabla resumen con estadísticas de todos los gases o del gas seleccionado
    Solo opera sobre columnas numéricas
    
    Parámetros:
    -----------
    df_vista : DataFrame
        DataFrame con estructura estandarizada
    gas_seleccionado : str
        Gas a mostrar ('CH4', 'CO2', 'N2O', 'Todos los gases')
    """
    datos_resumen = []
    
    if gas_seleccionado == 'Todos los gases':
        gases_mostrar = list(GASES_CONFIG.keys())
    else:
        gases_mostrar = [gas_seleccionado]
    
    for gas_code in gases_mostrar:
        config = GASES_CONFIG[gas_code]
        
        # Estadísticas de concentración promedio
        col_conc = config['col_conc']
        if col_conc in df_vista.columns:
            datos = df_vista[col_conc].dropna()
            if len(datos) > 0:
                datos_resumen.append({
                    'Gas': config['nombre'],
                    'Tipo': 'Concentración promedio',
                    'Unidad': config['unidad_conc'],
                    'Mínimo': f"{datos.min():.4f}",
                    'Promedio': f"{datos.mean():.4f}",
                    'Máximo': f"{datos.max():.4f}",
                    'Desv. Std': f"{datos.std():.4f}",
                    'N° Datos': len(datos)
                })
        
        # Estadísticas de flujo
        col_flux = config['col_flux']
        if col_flux in df_vista.columns:
            datos = df_vista[col_flux].dropna()
            if len(datos) > 0:
                datos_resumen.append({
                    'Gas': config['nombre'],
                    'Tipo': 'Flujo',
                    'Unidad': config['unidad_flux'],
                    'Mínimo': f"{datos.min():.6f}",
                    'Promedio': f"{datos.mean():.6f}",
                    'Máximo': f"{datos.max():.6f}",
                    'Desv. Std': f"{datos.std():.6f}",
                    'N° Datos': len(datos)
                })
    
    if datos_resumen:
        df_resumen = pd.DataFrame(datos_resumen)
        st.dataframe(df_resumen, use_container_width=True, hide_index=True)
    else:
        st.info("No hay datos suficientes para generar la tabla resumen")


# =====================================================================
# APLICACIÓN PRINCIPAL
# =====================================================================

def main():
    """
    Función principal de la aplicación Streamlit
    Maneja la carga de datos, selección de gas y visualizaciones
    """
    
    # ====== ENCABEZADO PRINCIPAL ======
    st.markdown("""
    <div style='text-align: left; padding: 1.5rem 0 2.5rem 0;'>
        <h1 style='margin-bottom: 0.5rem; font-size: 3.5rem; font-weight: 800; background: linear-gradient(135deg, #5DADE2 0%, #3498DB 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;'>🌍 ANÁLISIS DE GEI EN SUELO</h1>
        <p style='font-size: 1.4rem; color: #7F8C8D; margin-top: 0; font-weight: 400;'>
            Monitoreo ambiental con cámaras automatizadas
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # ====== BARRA LATERAL ======
    # Logo y título
    st.sidebar.markdown("""
    <div style='text-align: center; padding: 1.5rem 0 2rem 0;'>
        <div style='background: white; border-radius: 50%; width: 100px; height: 100px; margin: 0 auto 1.5rem auto; display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 24px rgba(0,0,0,0.3); border: 4px solid rgba(255,255,255,0.3);'>
            <span style='font-size: 3.5rem;'>🧪</span>
        </div>
        <h1 style='color: white; margin: 0; font-size: 2rem; font-weight: 800; text-shadow: 2px 2px 4px rgba(0,0,0,0.3); letter-spacing: 1px;'>GEI MONITOR</h1>
        <p style='color: rgba(255,255,255,0.9); font-size: 0.9rem; margin-top: 0.5rem; font-weight: 300;'>Sistema de Análisis Ambiental</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("""
    <div style='background: rgba(255,255,255,0.15); padding: 1.5rem; border-radius: 12px; margin: 1rem 0; backdrop-filter: blur(10px);'>
        <h2 style='color: white; margin: 0 0 1rem 0; font-size: 1.3rem; font-weight: 700;'>📁 CARGA DE DATOS</h2>
        <p style='color: rgba(255,255,255,0.95); font-size: 1rem; margin: 0; line-height: 1.6;'>Sube tu archivo CSV exportado desde SoilFluxPro para iniciar el análisis</p>
    </div>
    """, unsafe_allow_html=True)
    
    archivo_cargado = st.sidebar.file_uploader(
        "Selecciona un archivo CSV",
        type=['csv'],
        help="Archivo CSV exportado directamente de SoilFluxPro"
    )
    
    if archivo_cargado is None:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #5DADE2 0%, #3498DB 100%); padding: 4rem 2rem; border-radius: 20px; box-shadow: 0 8px 32px rgba(0,0,0,0.15); text-align: center; margin-top: 3rem;'>
            <div style='background: white; border-radius: 50%; width: 120px; height: 120px; margin: 0 auto 2rem auto; display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 24px rgba(0,0,0,0.2);'>
                <span style='font-size: 4rem;'>🌍</span>
            </div>
            <h1 style='color: white; margin: 0; font-size: 3rem; font-weight: 700; text-shadow: 2px 2px 4px rgba(0,0,0,0.2);'>Bienvenido</h1>
            <p style='font-size: 1.4rem; color: rgba(255,255,255,0.95); margin-top: 1rem; font-weight: 300;'>Sistema de Análisis de Gases de Efecto Invernadero</p>
            <div style='margin-top: 3rem; background: rgba(255,255,255,0.15); padding: 1.5rem; border-radius: 12px; backdrop-filter: blur(10px);'>
                <p style='color: white; font-size: 1.2rem; margin: 0;'>👈 Sube tu archivo CSV desde la barra lateral para comenzar</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # ====== CARGAR Y PROCESAR DATOS ======
    if 'df_vista' not in st.session_state or st.session_state.get('archivo_actual') != archivo_cargado.name:
        with st.spinner("Cargando y procesando archivo..."):
            resultado = leer_soilflux_csv(archivo_cargado.read())
            
            if resultado is None:
                st.error("❌ No se pudo cargar el archivo. Revisa los mensajes de error arriba.")
                return
            
            df_vista, encoding_usado, metadatos_encontrados = resultado
            
            # Mostrar información de encoding usado
            if encoding_usado:
                st.info(f"📄 Archivo leído con encoding: **{encoding_usado}**")
            
            # Mostrar estado de metadatos encontrados
            metadatos_ok = []
            metadatos_faltantes = []
            for col, encontrado in metadatos_encontrados.items():
                if encontrado:
                    # Verificar que tenga valores reales
                    valores_reales = df_vista[col][df_vista[col] != ''].nunique()
                    if valores_reales > 0:
                        metadatos_ok.append(f"{col} ({valores_reales} valores)")
                    else:
                        metadatos_faltantes.append(col)
                else:
                    metadatos_faltantes.append(col)
            
            if metadatos_ok:
                st.success(f"✅ Metadatos encontrados: {', '.join(metadatos_ok)}")
            
            if metadatos_faltantes:
                st.warning(f"⚠️ Metadatos NO encontrados en CSV: {', '.join(metadatos_faltantes)}")
                st.info("💡 Para usar análisis por grupo, el CSV debe tener columnas 'Nomenclatura', 'Parcela', 'Área' o 'Especie' en el encabezado")
            
            # Ordenar por timestamp para garantizar gráficos coherentes
            if 'timestamp' in df_vista.columns and not df_vista['timestamp'].isna().all():
                df_vista = df_vista.sort_values('timestamp').reset_index(drop=True)
            
            # Guardar en session_state
            st.session_state.df_vista = df_vista
            st.session_state.archivo_actual = archivo_cargado.name
    
    df_vista = st.session_state.df_vista
    
    # ====== BARRA LATERAL: INFORMACIÓN DEL ARCHIVO ======
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ✅ Archivo Cargado")
    st.sidebar.markdown(f"<p style='color: rgba(255,255,255,0.9); font-size: 0.85rem; background: rgba(255,255,255,0.1); padding: 0.5rem; border-radius: 6px;'>{archivo_cargado.name}</p>", unsafe_allow_html=True)
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📈 Estadísticas")
    col_info1, col_info2 = st.sidebar.columns(2)
    col_info1.metric("📊 Mediciones", len(df_vista))
    col_info2.metric("📋 Variables", len(df_vista.columns))
    
    # ====== VISTA DE VERIFICACIÓN OPCIONAL ======
    with st.sidebar.expander("🔍 Verificar alineación de datos"):
        st.markdown("<p style='color: white; font-size: 0.9rem;'>Primeras filas del dataset para verificar que coordenadas y metadatos estén alineados:</p>", unsafe_allow_html=True)
        
        columnas_verificacion = ["timestamp", "lat", "lon", "Nomenclatura", "Parcela", "Área", "Especie"]
        columnas_disponibles = [c for c in columnas_verificacion if c in df_vista.columns]
        
        if columnas_disponibles:
            df_verificacion = df_vista[columnas_disponibles].head(10)
            st.dataframe(df_verificacion, use_container_width=True, height=200)
        else:
            st.warning("No hay columnas de metadatos disponibles")
    
    # Calcular duración de la campaña
    if not df_vista['timestamp'].isna().all():
        try:
            fecha_min = df_vista['timestamp'].min()
            fecha_max = df_vista['timestamp'].max()
            duracion = (fecha_max - fecha_min).total_seconds() / 3600  # horas
            st.sidebar.metric("⏱️ Duración", f"{duracion:.1f} h")
            st.sidebar.markdown(f"<p style='color: rgba(255,255,255,0.8); font-size: 0.75rem; margin-top: -0.5rem;'>📅 {fecha_min.strftime('%Y-%m-%d %H:%M')}<br>🏁 {fecha_max.strftime('%Y-%m-%d %H:%M')}</p>", unsafe_allow_html=True)
        except:
            pass
    
    # Resumen de datos disponibles
    st.sidebar.markdown("---")
    with st.sidebar.expander("📋 Detalle de Datos"):
        st.markdown(f"<p style='color: white;'>⏰ <strong>Timestamps:</strong> {df_vista['timestamp'].notna().sum()}</p>", unsafe_allow_html=True)
        st.markdown(f"<p style='color: white;'>📍 <strong>Coordenadas:</strong> {df_vista[['lat','lon']].dropna().shape[0]} puntos</p>", unsafe_allow_html=True)
        st.markdown("<hr style='border-color: rgba(255,255,255,0.2); margin: 0.5rem 0;'>", unsafe_allow_html=True)
        for gas_code, config in GASES_CONFIG.items():
            st.markdown(f"<p style='color: white; margin-bottom: 0.3rem;'><strong>{config['nombre']}:</strong></p>", unsafe_allow_html=True)
            st.markdown(f"<p style='color: rgba(255,255,255,0.8); font-size: 0.85rem; margin-left: 1rem; margin-top: 0;'>Concentración: {df_vista[config['col_conc']].notna().sum()} | Flujo: {df_vista[config['col_flux']].notna().sum()}</p>", unsafe_allow_html=True)
    
    # ====== BARRA LATERAL: SELECTOR DE GAS ======
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚙️ Configuración")
    
    gas_seleccionado = st.sidebar.selectbox(
        "🧪 Selecciona el gas a analizar",
        options=['Todos los gases', 'CH4', 'CO2', 'N2O'],
        index=0,
        help="El gas seleccionado determina el color del mapa y los datos mostrados en los indicadores"
    )
    
    # Si se selecciona un gas específico, mostrar su información
    if gas_seleccionado != 'Todos los gases':
        config_gas = GASES_CONFIG[gas_seleccionado]
        st.sidebar.info(f"""
        **{config_gas['nombre']} ({gas_seleccionado})**
        
        📊 Concentración: {config_gas['unidad_conc']}
        💨 Flujo: {config_gas['unidad_flux']}
        """)
    
    # ====== PESTAÑAS PRINCIPALES ======
    st.markdown("<br>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4 = st.tabs(["🗺️ Mapa Satelital", "⏱️ Análisis Temporal", "📍 Análisis por Punto", "🌿 Análisis por Grupo"])
    
    # ====== PESTAÑA 1: MAPA SATELITAL ======
    with tab1:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #5DADE2 0%, #3498DB 100%); padding: 1.5rem; border-radius: 12px; margin-bottom: 1.5rem;'>
            <h2 style='color: white; margin: 0;'>🗺️ Mapa Satelital de Puntos de Medición</h2>
            <p style='color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; font-size: 0.95rem;'>Visualización geoespacial de las emisiones de GEI</p>
        </div>
        """, unsafe_allow_html=True)
        
        # ====== CONTROLES DE MAPA ======
        st.markdown("<div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #3498DB; margin-top: 0;'>🎨 Configuración de Visualización</h3>", unsafe_allow_html=True)
        col_mapa1, col_mapa2 = st.columns(2)
        
        with col_mapa1:
            gas_mapa = st.selectbox(
                "🧪 Selecciona el gas para el color del mapa",
                options=['Todos los gases', 'CH4', 'CO2', 'N2O'],
                index=0,
                key='gas_mapa',
                help="El gas seleccionado determina qué datos se usan para colorear los puntos"
            )
        
        with col_mapa2:
            tipo_mapa = st.selectbox(
                "📊 Tipo de variable para el color",
                options=['Concentración promedio', 'Flujo'],
                index=0,
                key='tipo_mapa',
                help="Selecciona si el color se basa en concentración o flujo"
            )
        
        # ====== LÓGICA DE COLUMNA DE COLOR ======
        # Mapeo de gas + tipo a columna interna
        mapeo_columna_color = {
            ('CH4', 'Concentración promedio'): 'ch4_mean',
            ('CH4', 'Flujo'): 'fch4',
            ('CO2', 'Concentración promedio'): 'co2_mean',
            ('CO2', 'Flujo'): 'fco2',
            ('N2O', 'Concentración promedio'): 'n2o_mean',
            ('N2O', 'Flujo'): 'fn2o'
        }
        
        # Determinar la columna que controla el color
        if gas_mapa == 'Todos los gases':
            # Por defecto usar CH4 concentración
            columna_color = 'ch4_mean'
            nombre_gas_color = 'CH₄'
            tipo_variable_color = 'concentración promedio'
        else:
            columna_color = mapeo_columna_color.get((gas_mapa, tipo_mapa))
            nombre_gas_color = GASES_CONFIG[gas_mapa]['nombre']
            tipo_variable_color = tipo_mapa.lower()
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # ====== MENSAJE INFORMATIVO ======
        st.markdown(f"""
        <div style='background: #E8F4F8; padding: 1rem; border-radius: 8px; border-left: 4px solid #5DADE2; margin-bottom: 1.5rem;'>
            <p style='margin: 0; color: #2C3E50;'><strong>🎨 Criterio de Color:</strong> Los puntos se colorean según <strong>{tipo_variable_color}</strong> de <strong>{nombre_gas_color}</strong></p>
        </div>
        """, unsafe_allow_html=True)
        
        # ====== INSTRUCCIÓN PARA MEDICIÓN DE DISTANCIA ======
        st.markdown("""
        <div style='background: #FFF3CD; padding: 1rem; border-radius: 8px; border-left: 4px solid #F39C12; margin-bottom: 1.5rem;'>
            <p style='margin: 0; color: #2C3E50;'><strong>📏 Medición de Distancia:</strong> Haz clic en dos puntos del mapa para calcular la distancia entre ellos</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Inicializar session_state para selección de puntos
        if 'primer_punto' not in st.session_state:
            st.session_state.primer_punto = None
        if 'segundo_punto' not in st.session_state:
            st.session_state.segundo_punto = None
        
        # ====== VALIDACIONES ======
        # Verificar que hay coordenadas válidas
        coords_validas = df_vista[['lat', 'lon']].dropna()
        if len(coords_validas) == 0:
            st.error("❌ No hay coordenadas válidas para mostrar en el mapa")
        else:
            # Verificar que la columna de color tiene datos válidos
            datos_color_validos = df_vista[columna_color].dropna()
            
            if len(datos_color_validos) == 0:
                st.warning(f"⚠️ No hay datos válidos de {tipo_variable_color} para {nombre_gas_color}. No se puede generar el mapa con esta configuración.")
            else:
                # ====== GENERAR MAPA ======
                with st.spinner("Generando mapa satelital..."):
                    # Calcular rango de valores para la escala de color
                    vmin = df_vista[columna_color].min()
                    vmax = df_vista[columna_color].max()
                    
                    # Crear colormap de verde claro a rojo
                    colormap = cm.LinearColormap(
                        colors=['lightgreen', 'yellow', 'orange', 'red'],
                        vmin=vmin,
                        vmax=vmax
                    )
                    
                    # Calcular centro del mapa
                    lat_centro = df_vista['lat'].mean()
                    lon_centro = df_vista['lon'].mean()
                    
                    # Calcular dispersión de puntos para ajustar zoom
                    lat_std = df_vista['lat'].std()
                    lon_std = df_vista['lon'].std()
                    dispersion = max(lat_std, lon_std) if not pd.isna(lat_std) and not pd.isna(lon_std) else 0.001
                    
                    # Ajustar zoom según dispersión (más zoom = números más altos)
                    if dispersion > 0.01:
                        zoom_inicial = 18  # Cambiado de 16 a 18
                    elif dispersion > 0.001:
                        zoom_inicial = 20  # Cambiado de 18 a 20
                    else:
                        zoom_inicial = 22  # Cambiado de 20 a 22
                    
                    # Validar coordenadas del centro
                    if pd.isna(lat_centro) or pd.isna(lon_centro):
                        st.error("⚠️ No se pudieron calcular coordenadas válidas para el centro del mapa")
                        lat_centro, lon_centro = 0, 0
                        zoom_inicial = 2
                    elif not (-90 <= lat_centro <= 90 and -180 <= lon_centro <= 180):
                        st.warning(f"⚠️ Coordenadas del centro fuera de rango: {lat_centro:.6f}, {lon_centro:.6f}")
                        lat_centro, lon_centro = 0, 0
                        zoom_inicial = 2
                    
                    # Crear mapa base con Esri World Imagery y tiles de respaldo
                    mapa = folium.Map(
                        location=[lat_centro, lon_centro],
                        zoom_start=zoom_inicial,
                        tiles=None  # Comenzamos sin tiles para agregarlos en capas
                    )
                    
                    # Agregar Esri WorldImagery como capa principal
                    folium.TileLayer(
                        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
                        attr='Esri WorldImagery',
                        name='Satelital (Esri)',
                        overlay=False,
                        control=True
                    ).add_to(mapa)
                    
                    # Agregar OpenStreetMap como capa de respaldo
                    folium.TileLayer(
                        tiles='OpenStreetMap',
                        name='Mapa (OSM)',
                        overlay=False,
                        control=True
                    ).add_to(mapa)
                    
                    # Agregar control de capas
                    folium.LayerControl().add_to(mapa)
                    
                    # Agregar puntos al mapa
                    for idx, fila in df_vista.iterrows():
                        # Saltar filas sin coordenadas
                        if pd.isna(fila['lat']) or pd.isna(fila['lon']):
                            continue
                        
                        # Obtener el valor de la columna de color
                        valor_color = fila[columna_color]
                        
                        # Si el valor es NaN, usar gris
                        if pd.isna(valor_color):
                            color_punto = 'gray'
                        else:
                            color_punto = colormap(valor_color)
                        
                        # ====== CONSTRUCCIÓN DEL POPUP ======
                        # Encabezado con coordenadas y cámara
                        popup_html = f"""
                        <div style='font-family: Arial; font-size: 12px; width: 280px;'>
                            <b style='font-size: 14px;'>📍 Punto de Medición</b><br>
                            <b>Coordenadas:</b> {fila['lat']:.6f}, {fila['lon']:.6f}<br>
                        """
                        
                        # Agregar cámara si existe
                        if 'chamber_id' in fila and not pd.isna(fila['chamber_id']):
                            popup_html += f"<b>Cámara:</b> {fila['chamber_id']}<br>"
                        
                        # Agregar metadatos
                        if 'Nomenclatura' in fila and not pd.isna(fila['Nomenclatura']) and fila['Nomenclatura'] != 'N/A':
                            popup_html += f"<b>Nomenclatura:</b> {fila['Nomenclatura']}<br>"
                        
                        if 'Parcela' in fila and not pd.isna(fila['Parcela']) and str(fila['Parcela']) != 'N/A':
                            popup_html += f"<b>Parcela:</b> {fila['Parcela']}<br>"
                        
                        if 'Área' in fila and not pd.isna(fila['Área']) and str(fila['Área']) != 'N/A':
                            popup_html += f"<b>Área:</b> {fila['Área']}<br>"
                        
                        if 'Especie' in fila and not pd.isna(fila['Especie']) and str(fila['Especie']) != 'N/A':
                            popup_html += f"<b>Especie:</b> {fila['Especie']}<br>"
                        
                        popup_html += "<hr style='margin: 5px 0;'>"
                        
                        # Sección de Concentraciones promedio
                        popup_html += "<b>🌿 Concentraciones promedio:</b><br>"
                        
                        if not pd.isna(fila['ch4_mean']):
                            popup_html += f"&nbsp;&nbsp;CH₄: {fila['ch4_mean']:.2f} {GASES_CONFIG['CH4']['unidad_conc']}<br>"
                        else:
                            popup_html += f"&nbsp;&nbsp;CH₄: N/A<br>"
                        
                        if not pd.isna(fila['co2_mean']):
                            popup_html += f"&nbsp;&nbsp;CO₂: {fila['co2_mean']:.2f} {GASES_CONFIG['CO2']['unidad_conc']}<br>"
                        else:
                            popup_html += f"&nbsp;&nbsp;CO₂: N/A<br>"
                        
                        if not pd.isna(fila['n2o_mean']):
                            popup_html += f"&nbsp;&nbsp;N₂O: {fila['n2o_mean']:.2f} {GASES_CONFIG['N2O']['unidad_conc']}<br>"
                        else:
                            popup_html += f"&nbsp;&nbsp;N₂O: N/A<br>"
                        
                        popup_html += "<hr style='margin: 5px 0;'>"
                        
                        # Sección de Flujos
                        popup_html += "<b>💨 Flujos:</b><br>"
                        
                        if not pd.isna(fila['fch4']):
                            popup_html += f"&nbsp;&nbsp;FCH₄: {fila['fch4']:.2f} {GASES_CONFIG['CH4']['unidad_flux']}<br>"
                        else:
                            popup_html += f"&nbsp;&nbsp;FCH₄: N/A<br>"
                        
                        if not pd.isna(fila['fco2']):
                            popup_html += f"&nbsp;&nbsp;FCO₂: {fila['fco2']:.2f} {GASES_CONFIG['CO2']['unidad_flux']}<br>"
                        else:
                            popup_html += f"&nbsp;&nbsp;FCO₂: N/A<br>"
                        
                        if not pd.isna(fila['fn2o']):
                            popup_html += f"&nbsp;&nbsp;FN₂O: {fila['fn2o']:.2f} {GASES_CONFIG['N2O']['unidad_flux']}<br>"
                        else:
                            popup_html += f"&nbsp;&nbsp;FN₂O: N/A<br>"
                        
                        popup_html += "</div>"
                        
                        # Crear popup
                        popup = folium.Popup(popup_html, max_width=300)
                        
                        # Agregar marcador circular
                        folium.CircleMarker(
                            location=[fila['lat'], fila['lon']],
                            radius=8,
                            popup=popup,
                            color=color_punto,
                            fill=True,
                            fill_color=color_punto,
                            fill_opacity=0.7,
                            weight=2
                        ).add_to(mapa)
                    
                    # Agregar la barra de colores al mapa
                    colormap.caption = f"{tipo_variable_color.title()} de {nombre_gas_color}"
                    colormap.add_to(mapa)
                    
                    # Información de diagnóstico
                    with st.expander("ℹ️ Información del mapa", expanded=False):
                        st.write(f"**Centro del mapa:** {lat_centro:.6f}, {lon_centro:.6f}")
                        st.write(f"**Zoom inicial:** {zoom_inicial}")
                        st.write(f"**Puntos mostrados:** {len(df_vista)}")
                        st.write(f"**Dispersión:** {dispersion:.6f}")
                        st.info("💡 Si el mapa aparece gris, usa el selector de capas (esquina superior derecha) para cambiar entre 'Satelital' y 'Mapa'")
                    
                    # Mostrar el mapa
                    st.markdown("<div style='background: white; padding: 1rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08);'>", unsafe_allow_html=True)
                    mapa_data = st_folium(mapa, width=None, height=650, key="mapa_satelital")
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== LÓGICA DE MEDICIÓN DE DISTANCIA ======
                    # Capturar clic en el mapa
                    if mapa_data and mapa_data.get('last_object_clicked'):
                        lat_clicked = mapa_data['last_object_clicked'].get('lat')
                        lon_clicked = mapa_data['last_object_clicked'].get('lng')
                        
                        if lat_clicked and lon_clicked:
                            # Buscar el punto más cercano en df_vista
                            distancias = df_vista.apply(
                                lambda row: calcular_distancia_haversine(
                                    lat_clicked, lon_clicked, row['lat'], row['lon']
                                ) if pd.notna(row['lat']) and pd.notna(row['lon']) else float('inf'),
                                axis=1
                            )
                            
                            idx_cercano = distancias.idxmin()
                            punto_info = df_vista.loc[idx_cercano]
                            
                            # Guardar información del punto
                            punto_seleccionado = {
                                'lat': punto_info['lat'],
                                'lon': punto_info['lon'],
                                'nomenclatura': punto_info.get('Nomenclatura', 'N/A'),
                                'parcela': punto_info.get('Parcela', 'N/A'),
                                'especie': punto_info.get('Especie', 'N/A')
                            }
                            
                            # Lógica de selección
                            if st.session_state.primer_punto is None:
                                st.session_state.primer_punto = punto_seleccionado
                            elif st.session_state.segundo_punto is None:
                                # Evitar seleccionar el mismo punto dos veces
                                if (st.session_state.primer_punto['lat'] != punto_seleccionado['lat'] or 
                                    st.session_state.primer_punto['lon'] != punto_seleccionado['lon']):
                                    st.session_state.segundo_punto = punto_seleccionado
                    
                    # Mostrar estado de selección y calcular distancia
                    if st.session_state.primer_punto:
                        p1 = st.session_state.primer_punto
                        st.info(f"✅ Primer punto seleccionado: {p1['nomenclatura']} - Parcela {p1['parcela']} - {p1['especie']}")
                        
                        if st.session_state.segundo_punto:
                            p2 = st.session_state.segundo_punto
                            
                            # Calcular distancia
                            distancia = calcular_distancia_haversine(
                                p1['lat'], p1['lon'], p2['lat'], p2['lon']
                            )
                            
                            # Mostrar resultado
                            st.success(f"""
                            📏 **Distancia calculada:** {distancia:.2f} metros  
                            🔵 Punto 1: **{p1['nomenclatura']}** (Parcela {p1['parcela']} - {p1['especie']})  
                            🔴 Punto 2: **{p2['nomenclatura']}** (Parcela {p2['parcela']} - {p2['especie']})
                            """)
                            
                            # Botón para resetear selección
                            col_reset1, col_reset2 = st.columns([1, 3])
                            with col_reset1:
                                if st.button("🔄 Nueva Medición"):
                                    st.session_state.primer_punto = None
                                    st.session_state.segundo_punto = None
                                    st.rerun()
                        else:
                            st.warning("⏳ Selecciona un segundo punto en el mapa para calcular la distancia")
                    else:
                        st.info("👆 Haz clic en el primer punto del mapa")
                    
                    # ====== LEYENDA DINÁMICA ======
                    st.markdown(f"""
                    **Leyenda del mapa:**
                    - 🟢 **Verde claro**: Valor mínimo de {tipo_variable_color} ({vmin:.2f})
                    - 🔴 **Rojo**: Valor máximo de {tipo_variable_color} ({vmax:.2f})
                    - ⚫ **Gris**: Sin datos disponibles para esta variable
                    
                    **Información en popups:**
                    - 🌿 **Concentraciones promedio**: CH₄, CO₂, N₂O (con unidades)
                    - 💨 **Flujos**: FCH₄, FCO₂, FN₂O (con unidades)
                    - 📍 Coordenadas GPS de cada punto
                    - 📋 Metadatos: Nomenclatura, Parcela, Área, Especie
                    
                    *Nota: El popup muestra todos los gases y metadatos disponibles independientemente de la selección de color.*
                    """)
    
    # ====== PESTAÑA 2: ANÁLISIS TEMPORAL ======
    with tab2:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #5DADE2 0%, #3498DB 100%); padding: 1.5rem; border-radius: 12px; margin-bottom: 1.5rem;'>
            <h2 style='color: white; margin: 0;'>⏱️ Análisis Temporal de Datos</h2>
            <p style='color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; font-size: 0.95rem;'>Evolución de emisiones de GEI a lo largo del tiempo</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Mostrar KPIs según gas seleccionado
        mostrar_kpis(df_vista, gas_seleccionado)
        
        # ====== GRÁFICOS TEMPORALES ======
        st.markdown("<div style='margin: 2rem 0;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08);'>
            <h3 style='color: #3498DB; margin-top: 0;'>📈 Gráficos Temporales</h3>
        """, unsafe_allow_html=True)
        
        # Controles para el gráfico
        col_control1, col_control2, col_control3 = st.columns(3)
        
        with col_control1:
            # Selector de gas para gráfico (solo gases individuales)
            if gas_seleccionado == 'Todos los gases':
                gas_grafico = st.selectbox(
                    "🧪 Gas a graficar",
                    options=['CH4', 'CO2', 'N2O'],
                    index=0,
                    help="Selecciona el gas específico para el gráfico temporal"
                )
            else:
                # Si ya hay un gas seleccionado, usarlo
                gas_grafico = gas_seleccionado
                st.info(f"Gas: **{GASES_CONFIG[gas_grafico]['nombre']}**")
        
        with col_control2:
            tipo_variable = st.selectbox(
                "📊 Tipo de variable",
                options=['Concentración promedio', 'Flujo'],
                index=0,
                help="Selecciona si quieres graficar concentración o flujo"
            )
        
        with col_control3:
            eje_x_opcion = st.selectbox(
                "⏱️ Eje de tiempo",
                options=['Tiempo relativo horas', 'Tiempo real'],
                index=0,
                help="Tiempo relativo: horas desde el inicio | Tiempo real: fecha y hora absoluta"
            )
        
        # Verificar que hay datos de timestamp
        if df_vista['timestamp'].isna().all():
            st.warning("⚠️ No hay datos de tiempo disponibles para crear gráficos temporales")
        else:
            # Crear gráfico
            with st.spinner("Generando gráfico temporal..."):
                crear_grafico_temporal(df_vista, gas_grafico, tipo_variable, eje_x_opcion)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # ====== TABLA RESUMEN ESTADÍSTICO ======
        st.markdown("<div style='margin: 2rem 0;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08);'>
            <h3 style='color: #3498DB; margin-top: 0;'>📋 Tabla Resumen de Estadísticas</h3>
        """, unsafe_allow_html=True)
        
        crear_tabla_resumen(df_vista, gas_seleccionado)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # ====== VER DATOS COMPLETOS ======
        st.markdown("<div style='margin: 2rem 0;'></div>", unsafe_allow_html=True)
        with st.expander("🔍 Ver datos completos del DataFrame", expanded=False):
            st.caption("DataFrame procesado con todas las mediciones")
            
            # Agregar columna de tiempo relativo para mejor comprensión
            df_mostrar = df_vista.copy()
            if not df_mostrar['timestamp'].isna().all():
                t_rel = calcular_tiempo_relativo(df_mostrar['timestamp'])
                if t_rel is not None:
                    df_mostrar.insert(1, 'tiempo_relativo_h', t_rel)
            
            st.dataframe(df_mostrar, use_container_width=True, height=400)
            
            # Botón de descarga
            csv = df_mostrar.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Descargar datos procesados (CSV)",
                data=csv,
                file_name=f"soilflux_{gas_seleccionado.lower().replace(' ', '_')}_procesado.csv",
                mime="text/csv",
                help="Descarga el DataFrame completo con todas las columnas"
            )
    
    # ====== PESTAÑA 3: ANÁLISIS POR PUNTO DE MEDICIÓN ======
    with tab3:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #5DADE2 0%, #3498DB 100%); padding: 1.5rem; border-radius: 12px; margin-bottom: 1.5rem;'>
            <h2 style='color: white; margin: 0;'>📍 Análisis por Punto de Medición</h2>
            <p style='color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; font-size: 0.95rem;'>Análisis estadístico de mediciones agrupadas por ubicación GPS</p>
        </div>
        """, unsafe_allow_html=True)
        
        # ====== VALIDACIÓN: Verificar que hay puntos de medición ======
        if 'point_id' not in df_vista.columns or df_vista['point_id'].isna().all():
            st.warning("⚠️ No se pudieron identificar puntos de medición. Verifica que el archivo contenga coordenadas válidas.")
        else:
            # Obtener lista de puntos únicos
            puntos_disponibles = sorted(df_vista['point_id'].dropna().unique(), key=lambda x: int(x) if str(x).isdigit() else 0)
            
            if len(puntos_disponibles) == 0:
                st.warning("⚠️ No hay puntos de medición disponibles.")
            else:
                # ====== CREAR OPCIONES CON METADATA PARA EL SELECTOR ======
                opciones_puntos = {}
                for punto in puntos_disponibles:
                    # Obtener metadata del punto
                    df_meta = df_vista[df_vista['point_id'] == punto].iloc[0]
                    nomenclatura = str(df_meta.get('Nomenclatura', '')).strip()
                    parcela = str(df_meta.get('Parcela', '')).strip()
                    area = str(df_meta.get('Área', '')).strip()
                    especie = str(df_meta.get('Especie', '')).strip()
                    
                    # Construir etiqueta descriptiva
                    etiqueta = f"Punto {punto}"
                    detalles = []
                    if nomenclatura and nomenclatura not in ['', 'nan', 'None']:
                        detalles.append(f"Nomenclatura: {nomenclatura}")
                    if parcela and parcela not in ['', 'nan', 'None']:
                        detalles.append(f"Parcela: {parcela}")
                    if area and area not in ['', 'nan', 'None']:
                        detalles.append(f"Área: {area}")
                    if especie and especie not in ['', 'nan', 'None']:
                        detalles.append(f"Especie: {especie}")
                    
                    if detalles:
                        etiqueta += " — " + " | ".join(detalles)
                    
                    opciones_puntos[etiqueta] = punto
                
                # ====== SELECTOR DE PUNTO ======
                st.markdown("<div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>", unsafe_allow_html=True)
                st.markdown("<h3 style='color: #3498DB; margin-top: 0;'>🎯 Selección de Punto</h3>", unsafe_allow_html=True)
                
                etiqueta_seleccionada = st.selectbox(
                    "Punto de medición",
                    options=list(opciones_puntos.keys()),
                    index=0,
                    help="Cada punto representa una ubicación GPS única con sus características"
                )
                
                # Obtener el punto_id correspondiente
                punto_seleccionado = opciones_puntos[etiqueta_seleccionada]
                
                # Obtener coordenadas del punto seleccionado
                df_punto_coords = df_vista[df_vista['point_id'] == punto_seleccionado][['lat', 'lon']].iloc[0]
                lat_punto = df_punto_coords['lat']
                lon_punto = df_punto_coords['lon']
                
                # Obtener metadata del punto
                df_punto_meta = df_vista[df_vista['point_id'] == punto_seleccionado].iloc[0]
                nomenclatura = str(df_punto_meta.get('Nomenclatura', '')).strip()
                parcela = str(df_punto_meta.get('Parcela', '')).strip()
                area = str(df_punto_meta.get('Área', '')).strip()
                especie = str(df_punto_meta.get('Especie', '')).strip()
                
                # Construir texto de metadata
                metadata_texto = ""
                if nomenclatura and nomenclatura not in ['', 'nan', 'None']:
                    metadata_texto += f" | <strong>Nomenclatura:</strong> {nomenclatura}"
                if parcela and parcela not in ['', 'nan', 'None']:
                    metadata_texto += f" | <strong>Parcela:</strong> {parcela}"
                if area and area not in ['', 'nan', 'None']:
                    metadata_texto += f" | <strong>Área:</strong> {area}"
                if especie and especie not in ['', 'nan', 'None']:
                    metadata_texto += f" | <strong>Especie:</strong> {especie}"
                
                # Mostrar coordenadas del punto con metadata
                st.markdown(f"""
                <div style='background: #E8F4F8; padding: 1rem; border-radius: 8px; margin-top: 1rem;'>
                    <p style='margin: 0; color: #2C3E50;'><strong>📍 Coordenadas GPS:</strong> Lat: {lat_punto:.6f}, Lon: {lon_punto:.6f}{metadata_texto}</p>
                </div>
                """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                
                # ====== FILTRAR DATOS DEL PUNTO ======
                # Obtener solo las mediciones de este punto
                df_punto = df_vista[df_vista['point_id'] == punto_seleccionado].copy()
                
                # Ordenar por timestamp
                if 'timestamp' in df_punto.columns and not df_punto['timestamp'].isna().all():
                    df_punto = df_punto.sort_values('timestamp').reset_index(drop=True)
                
                # Validar que hay datos
                if len(df_punto) == 0:
                    st.warning(f"⚠️ No hay datos disponibles para {punto_seleccionado}")
                else:
                    st.success(f"✅ {len(df_punto)} mediciones encontradas para {punto_seleccionado}")
                    
                    # ====== INDICADORES ESTADÍSTICOS POR PUNTO ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-top: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📊 Indicadores Estadísticos del Punto</h3>
                    """, unsafe_allow_html=True)
                    
                    # Iterar por cada gas
                    for gas_code, config in GASES_CONFIG.items():
                        st.markdown(f"### {config['nombre']} ({gas_code})")
                        
                        # Indicadores de Concentración
                        st.markdown(f"**Concentración promedio** ({config['unidad_conc']})")
                        col1, col2, col3 = st.columns(3)
                        
                        col_conc = config['col_conc']
                        datos_conc = df_punto[col_conc].dropna()
                        
                        if len(datos_conc) > 0:
                            col1.metric("Mín concentración", f"{datos_conc.min():.2f}")
                            col2.metric("Prom concentración", f"{datos_conc.mean():.2f}")
                            col3.metric("Máx concentración", f"{datos_conc.max():.2f}")
                        else:
                            col1.metric("Mín concentración", "N/A")
                            col2.metric("Prom concentración", "N/A")
                            col3.metric("Máx concentración", "N/A")
                        
                        # Indicadores de Flujo
                        st.markdown(f"**Flujo** ({config['unidad_flux']})")
                        col4, col5, col6 = st.columns(3)
                        
                        col_flux = config['col_flux']
                        datos_flux = df_punto[col_flux].dropna()
                        
                        if len(datos_flux) > 0:
                            col4.metric("Mín flujo", f"{datos_flux.min():.4f}")
                            col5.metric("Prom flujo", f"{datos_flux.mean():.4f}")
                            col6.metric("Máx flujo", f"{datos_flux.max():.4f}")
                        else:
                            col4.metric("Mín flujo", "N/A")
                            col5.metric("Prom flujo", "N/A")
                            col6.metric("Máx flujo", "N/A")
                        
                        st.markdown("")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== GRÁFICOS POR PUNTO ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-top: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📈 Gráficos por Punto</h3>
                    """, unsafe_allow_html=True)
                    
                    # Controles para los gráficos
                    col_graf1, col_graf2, col_graf3 = st.columns(3)
                    
                    with col_graf1:
                        gas_punto = st.selectbox(
                            "🧪 Gas a graficar",
                            options=['CH4', 'CO2', 'N2O'],
                            index=0,
                            key='gas_punto'
                        )
                    
                    with col_graf2:
                        tipo_punto = st.selectbox(
                            "📊 Tipo de variable",
                            options=['Concentración promedio', 'Flujo'],
                            index=0,
                            key='tipo_punto'
                        )
                    
                    with col_graf3:
                        eje_x_punto = st.selectbox(
                            "⏱️ Eje de tiempo",
                            options=['Tiempo real', 'Tiempo relativo horas'],
                            index=0,
                            key='eje_punto'
                        )
                    
                    # Determinar columna Y según gas y tipo
                    mapeo_columnas_punto = {
                        ('CH4', 'Concentración promedio'): ('ch4_mean', GASES_CONFIG['CH4']['unidad_conc']),
                        ('CH4', 'Flujo'): ('fch4', GASES_CONFIG['CH4']['unidad_flux']),
                        ('CO2', 'Concentración promedio'): ('co2_mean', GASES_CONFIG['CO2']['unidad_conc']),
                        ('CO2', 'Flujo'): ('fco2', GASES_CONFIG['CO2']['unidad_flux']),
                        ('N2O', 'Concentración promedio'): ('n2o_mean', GASES_CONFIG['N2O']['unidad_conc']),
                        ('N2O', 'Flujo'): ('fn2o', GASES_CONFIG['N2O']['unidad_flux'])
                    }
                    
                    columna_y, unidad_y = mapeo_columnas_punto.get((gas_punto, tipo_punto))
                    
                    # Preparar datos para el gráfico
                    if not df_punto['timestamp'].isna().all():
                        df_grafico_punto = df_punto.copy()
                        
                        # Asegurar que timestamp sea datetime
                        if not pd.api.types.is_datetime64_any_dtype(df_grafico_punto['timestamp']):
                            df_grafico_punto['timestamp'] = pd.to_datetime(df_grafico_punto['timestamp'], errors='coerce')
                            df_grafico_punto = df_grafico_punto.dropna(subset=['timestamp'])
                        
                        if len(df_grafico_punto) == 0:
                            st.warning("⚠️ No hay timestamps válidos")
                        else:
                            # Determinar eje X
                            if eje_x_punto == 'Tiempo relativo horas':
                                # Calcular tiempo relativo en horas
                                t_min = df_grafico_punto['timestamp'].min()
                                df_grafico_punto['t_rel_horas'] = (df_grafico_punto['timestamp'] - t_min).dt.total_seconds() / 3600
                                columna_x = 't_rel_horas'
                                titulo_eje_x = 'Tiempo relativo (horas desde inicio)'
                            else:
                                columna_x = 'timestamp'
                                titulo_eje_x = 'Fecha y hora'
                            
                            # Filtrar datos válidos para Y
                            df_grafico_punto = df_grafico_punto.dropna(subset=[columna_y])
                        
                        if len(df_grafico_punto) > 0:
                            # Crear gráfico con plotly.express
                            fig = px.line(
                                df_grafico_punto,
                                x=columna_x,
                                y=columna_y,
                                title=f"{tipo_punto} de {GASES_CONFIG[gas_punto]['nombre']} en {punto_seleccionado} vs {eje_x_punto.lower()}",
                                labels={
                                    columna_x: titulo_eje_x,
                                    columna_y: f"{tipo_punto} ({unidad_y})"
                                },
                                markers=True
                            )
                            
                            fig.update_traces(
                                line=dict(color=GASES_CONFIG[gas_punto]['color'], width=2),
                                marker=dict(size=6)
                            )
                            
                            fig.update_layout(
                                height=500,
                                hovermode='x unified',
                                showlegend=False
                            )
                            
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.warning(f"⚠️ No hay datos válidos de {tipo_punto} para {GASES_CONFIG[gas_punto]['nombre']} en este punto")
                    else:
                        st.warning("⚠️ No hay datos de timestamp disponibles para crear gráficos temporales")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== TABLA RESUMEN POR PUNTO ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-top: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📋 Tabla Resumen Estadístico</h3>
                    """, unsafe_allow_html=True)
                    
                    # Construir tabla resumen
                    resumen_data = []
                    
                    for gas_code, config in GASES_CONFIG.items():
                        # Concentración
                        datos_conc = df_punto[config['col_conc']].dropna()
                        if len(datos_conc) > 0:
                            resumen_data.append({
                                'Gas': config['nombre'],
                                'Tipo Variable': f"Concentración promedio ({config['unidad_conc']})",
                                'Mínimo': f"{datos_conc.min():.2f}",
                                'Promedio': f"{datos_conc.mean():.2f}",
                                'Máximo': f"{datos_conc.max():.2f}",
                                'N° Datos Válidos': len(datos_conc)
                            })
                        
                        # Flujo
                        datos_flux = df_punto[config['col_flux']].dropna()
                        if len(datos_flux) > 0:
                            resumen_data.append({
                                'Gas': config['nombre'],
                                'Tipo Variable': f"Flujo ({config['unidad_flux']})",
                                'Mínimo': f"{datos_flux.min():.4f}",
                                'Promedio': f"{datos_flux.mean():.4f}",
                                'Máximo': f"{datos_flux.max():.4f}",
                                'N° Datos Válidos': len(datos_flux)
                            })
                    
                    if len(resumen_data) > 0:
                        df_resumen_punto = pd.DataFrame(resumen_data)
                        st.dataframe(df_resumen_punto, use_container_width=True, hide_index=True)
                    else:
                        st.warning("⚠️ No hay datos suficientes para generar la tabla resumen")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== VER DATOS DEL PUNTO ======
                    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
                    with st.expander(f"🔍 Ver todas las mediciones de {punto_seleccionado}", expanded=False):
                        st.caption(f"Total de mediciones: {len(df_punto)}")
                        
                        # Agregar columna de tiempo relativo si hay timestamps
                        df_mostrar_punto = df_punto.copy()
                        if not df_mostrar_punto['timestamp'].isna().all():
                            t_min = df_mostrar_punto['timestamp'].min()
                            t_rel = (df_mostrar_punto['timestamp'] - t_min).dt.total_seconds() / 3600
                            df_mostrar_punto.insert(1, 'tiempo_relativo_h', t_rel)
                        
                        st.dataframe(df_mostrar_punto, use_container_width=True, height=400)
                        
                        # Botón de descarga
                        csv_punto = df_mostrar_punto.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label=f"📥 Descargar datos de {punto_seleccionado} (CSV)",
                            data=csv_punto,
                            file_name=f"soilflux_{punto_seleccionado.lower().replace(' ', '_')}.csv",
                            mime="text/csv",
                            help=f"Descarga todas las mediciones de {punto_seleccionado}"
                        )
    
    # ====== PESTAÑA 4: ANÁLISIS POR GRUPO ======
    with tab4:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #5DADE2 0%, #3498DB 100%); padding: 1.5rem; border-radius: 12px; margin-bottom: 1.5rem;'>
            <h2 style='color: white; margin: 0;'>🌿 Análisis por Grupo</h2>
            <p style='color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; font-size: 0.95rem;'>Comparación estadística por Nomenclatura, Parcela o Especie</p>
        </div>
        """, unsafe_allow_html=True)
        
        # ====== SELECTOR DE TIPO DE AGRUPACIÓN ======
        st.markdown("<div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #3498DB; margin-top: 0;'>🎯 Tipo de Agrupación</h3>", unsafe_allow_html=True)
        
        tipo_agrupacion = st.selectbox(
            "Agrupar por:",
            options=['Nomenclatura', 'Parcela', 'Especie'],
            index=0,
            help="Selecciona el criterio de agrupación para el análisis"
        )
        
        # Obtener valores únicos de la columna seleccionada
        if tipo_agrupacion in df_vista.columns:
            # Filtrar valores válidos (no vacíos, no 'nan', no '<NA>')
            valores_disponibles = []
            for v in df_vista[tipo_agrupacion].unique():
                v_str = str(v).strip()
                # Excluir valores inválidos
                if v_str and v_str not in ['nan', 'None', 'N/A', '<NA>', 'NaN', '']:
                    valores_disponibles.append(v_str)
            
            valores_disponibles = sorted(set(valores_disponibles))
            
            if len(valores_disponibles) == 0:
                st.warning(f"⚠️ No hay valores disponibles para {tipo_agrupacion}")
                st.info("💡 Verifica en la sección 'Verificar datos de metadatos' al final de la página que esta columna tenga datos válidos")
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                valor_seleccionado = st.selectbox(
                    f"Selecciona {tipo_agrupacion}:",
                    options=valores_disponibles,
                    index=0
                )
                
                st.markdown("</div>", unsafe_allow_html=True)
                
                # Filtrar datos según la selección
                df_grupo = df_vista[df_vista[tipo_agrupacion] == valor_seleccionado].copy()
                
                if len(df_grupo) == 0:
                    st.warning(f"⚠️ No hay datos para {tipo_agrupacion} = {valor_seleccionado}")
                else:
                    # ====== RESUMEN DEL GRUPO ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📋 Resumen del Grupo</h3>
                    """, unsafe_allow_html=True)
                    
                    col_r1, col_r2, col_r3 = st.columns(3)
                    col_r1.metric("📊 Mediciones", len(df_grupo))
                    
                    if 'point_id' in df_grupo.columns:
                        col_r2.metric("📍 Puntos únicos", df_grupo['point_id'].nunique())
                    
                    if 'timestamp' in df_grupo.columns and not df_grupo['timestamp'].isna().all():
                        duracion_h = (df_grupo['timestamp'].max() - df_grupo['timestamp'].min()).total_seconds() / 3600
                        col_r3.metric("⏱️ Duración", f"{duracion_h:.1f} h")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== ESTADÍSTICAS POR GAS ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📊 Estadísticas por Gas</h3>
                    """, unsafe_allow_html=True)
                    
                    for gas_code, config in GASES_CONFIG.items():
                        st.markdown(f"<h4 style='color: {config['color']}; margin-top: 1.5rem;'>{config['nombre']} ({gas_code})</h4>", unsafe_allow_html=True)
                        
                        col_conc = config['col_conc']
                        col_flux = config['col_flux']
                        
                        # Estadísticas de concentración
                        st.markdown(f"<p style='font-weight: 600; color: #2C3E50; margin-bottom: 0.5rem;'>Concentración promedio ({config['unidad_conc']})</p>", unsafe_allow_html=True)
                        datos_conc = df_grupo[col_conc].dropna()
                        
                        if len(datos_conc) > 0:
                            col1, col2, col3, col4 = st.columns(4)
                            col1.metric("Mín", f"{datos_conc.min():.2f}")
                            col2.metric("Promedio", f"{datos_conc.mean():.2f}")
                            col3.metric("Máx", f"{datos_conc.max():.2f}")
                            col4.metric("N", len(datos_conc))
                        else:
                            st.info("No hay datos de concentración disponibles")
                        
                        # Estadísticas de flujo
                        st.markdown(f"<p style='font-weight: 600; color: #2C3E50; margin-bottom: 0.5rem; margin-top: 1rem;'>Flujo ({config['unidad_flux']})</p>", unsafe_allow_html=True)
                        datos_flux = df_grupo[col_flux].dropna()
                        
                        if len(datos_flux) > 0:
                            col5, col6, col7, col8 = st.columns(4)
                            col5.metric("Mín", f"{datos_flux.min():.4f}")
                            col6.metric("Promedio", f"{datos_flux.mean():.4f}")
                            col7.metric("Máx", f"{datos_flux.max():.4f}")
                            col8.metric("N", len(datos_flux))
                        else:
                            st.info("No hay datos de flujo disponibles")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== GRÁFICO TEMPORAL DEL GRUPO SELECCIONADO ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📉 Gráfico Temporal del Grupo</h3>
                    """, unsafe_allow_html=True)
                    
                    col_gas_grupo, col_tipo_grupo = st.columns(2)
                    
                    with col_gas_grupo:
                        gas_grupo = st.selectbox(
                            "Gas a graficar",
                            options=['CH4', 'CO2', 'N2O'],
                            index=0,
                            key='gas_grupo_temporal'
                        )
                    
                    with col_tipo_grupo:
                        tipo_grupo = st.selectbox(
                            "Tipo de variable",
                            options=['Concentración promedio', 'Flujo'],
                            index=0,
                            key='tipo_grupo_temporal'
                        )
                    
                    # Preparar datos temporales
                    df_grupo_graf = df_grupo.copy()
                    
                    if 'timestamp' in df_grupo_graf.columns:
                        if not pd.api.types.is_datetime64_any_dtype(df_grupo_graf['timestamp']):
                            df_grupo_graf['timestamp'] = pd.to_datetime(df_grupo_graf['timestamp'], errors='coerce')
                        df_grupo_graf = df_grupo_graf.dropna(subset=['timestamp'])
                        df_grupo_graf = df_grupo_graf.sort_values('timestamp')
                    
                    # Determinar columna Y
                    mapeo_grupo = {
                        ('CH4', 'Concentración promedio'): 'ch4_mean',
                        ('CH4', 'Flujo'): 'fch4',
                        ('CO2', 'Concentración promedio'): 'co2_mean',
                        ('CO2', 'Flujo'): 'fco2',
                        ('N2O', 'Concentración promedio'): 'n2o_mean',
                        ('N2O', 'Flujo'): 'fn2o'
                    }
                    
                    col_y_grupo = mapeo_grupo.get((gas_grupo, tipo_grupo))
                    config_grupo = GASES_CONFIG[gas_grupo]
                    
                    if col_y_grupo and col_y_grupo in df_grupo_graf.columns:
                        datos_validos_grupo = df_grupo_graf[['timestamp', col_y_grupo]].dropna()
                        
                        if len(datos_validos_grupo) > 0:
                            fig_temporal_grupo = px.line(
                                datos_validos_grupo,
                                x='timestamp',
                                y=col_y_grupo,
                                markers=True,
                                title=f"{tipo_grupo} de {config_grupo['nombre']} - {tipo_agrupacion}: {valor_seleccionado}",
                                labels={
                                    'timestamp': 'Fecha y hora',
                                    col_y_grupo: f"{tipo_grupo} ({config_grupo['unidad_conc'] if tipo_grupo == 'Concentración promedio' else config_grupo['unidad_flux']})"
                                }
                            )
                            fig_temporal_grupo.update_traces(line_color=config_grupo['color'])
                            fig_temporal_grupo.update_layout(height=500)
                            st.plotly_chart(fig_temporal_grupo, use_container_width=True)
                        else:
                            st.warning("⚠️ No hay datos válidos para graficar")
                    else:
                        st.warning(f"⚠️ Columna {col_y_grupo} no disponible")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== GRÁFICO DE COMPARACIÓN ENTRE GRUPOS ======
                    st.markdown("""
                    <div style='background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1.5rem;'>
                        <h3 style='color: #3498DB; margin-top: 0;'>📊 Comparación entre Grupos</h3>
                    """, unsafe_allow_html=True)
                    
                    col_gas_comp, col_tipo_comp = st.columns(2)
                    
                    with col_gas_comp:
                        gas_comparacion = st.selectbox(
                            "Gas a comparar",
                            options=['CH4', 'CO2', 'N2O'],
                            index=0,
                            key='gas_comparacion'
                        )
                    
                    with col_tipo_comp:
                        tipo_comparacion = st.selectbox(
                            "Tipo de variable",
                            options=['Concentración promedio', 'Flujo'],
                            index=0,
                            key='tipo_comparacion'
                        )
                    
                    # Determinar columna para comparación
                    mapeo_comp = {
                        ('CH4', 'Concentración promedio'): 'ch4_mean',
                        ('CH4', 'Flujo'): 'fch4',
                        ('CO2', 'Concentración promedio'): 'co2_mean',
                        ('CO2', 'Flujo'): 'fco2',
                        ('N2O', 'Concentración promedio'): 'n2o_mean',
                        ('N2O', 'Flujo'): 'fn2o'
                    }
                    
                    col_y_comp = mapeo_comp.get((gas_comparacion, tipo_comparacion))
                    config_comp = GASES_CONFIG[gas_comparacion]
                    
                    if col_y_comp and col_y_comp in df_vista.columns:
                        # Calcular promedios por grupo
                        grupos_stats = []
                        for grupo_val in valores_disponibles:
                            df_temp = df_vista[df_vista[tipo_agrupacion] == grupo_val]
                            valores_temp = df_temp[col_y_comp].dropna()
                            if len(valores_temp) > 0:
                                grupos_stats.append({
                                    tipo_agrupacion: grupo_val,
                                    'Promedio': valores_temp.mean(),
                                    'N': len(valores_temp)
                                })
                        
                        if len(grupos_stats) > 0:
                            df_comp = pd.DataFrame(grupos_stats)
                            
                            # Ordenar por valor promedio para crear gradiente visual
                            df_comp = df_comp.sort_values('Promedio', ascending=True)
                            lista_ordenada = df_comp[tipo_agrupacion].tolist()
                            
                            # Calcular rango inteligente del eje Y
                            y_min = df_comp['Promedio'].min()
                            y_max = df_comp['Promedio'].max()
                            margen = (y_max - y_min) * 0.15  # 15% de margen
                            
                            # Si el rango es muy pequeño, usar un margen absoluto
                            if margen < 0.01:
                                margen = y_max * 0.1
                            
                            y_range = [y_min - margen, y_max + margen]
                            
                            # Crear gráfica con color continuo
                            fig_comp = px.bar(
                                df_comp,
                                x=tipo_agrupacion,
                                y='Promedio',
                                title=f"Comparación de {tipo_comparacion} promedio de {config_comp['nombre']} por {tipo_agrupacion}",
                                labels={
                                    tipo_agrupacion: tipo_agrupacion,
                                    'Promedio': f"{tipo_comparacion} promedio ({config_comp['unidad_conc'] if tipo_comparacion == 'Concentración promedio' else config_comp['unidad_flux']})"
                                },
                                text='N',
                                color='Promedio',
                                color_continuous_scale='RdYlGn',
                                category_orders={tipo_agrupacion: lista_ordenada},
                                custom_data=['N']
                            )
                            
                            # Configurar hover personalizado
                            unidad = config_comp['unidad_conc'] if tipo_comparacion == 'Concentración promedio' else config_comp['unidad_flux']
                            fig_comp.update_traces(
                                texttemplate='n=%{text}', 
                                textposition='outside',
                                hovertemplate=f'<b>{tipo_agrupacion}=%{{x}}</b><br>' +
                                             f'{tipo_comparacion} promedio=%{{y:.2f}} {unidad}<br>' +
                                             'N=%{customdata[0]}<extra></extra>'
                            )
                            
                            # Actualizar layout con rango inteligente
                            fig_comp.update_layout(
                                height=500, 
                                showlegend=False,
                                yaxis=dict(range=y_range),
                                coloraxis_showscale=False  # Ocultar la barra de color
                            )
                            
                            st.plotly_chart(fig_comp, use_container_width=True)
                        else:
                            st.warning("⚠️ No hay datos suficientes para comparar")
                    else:
                        st.warning(f"⚠️ Columna {col_y_comp} no disponible")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # ====== VER DATOS DEL GRUPO ======
                    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
                    with st.expander(f"🔍 Ver mediciones de {tipo_agrupacion}: {valor_seleccionado}", expanded=False):
                        st.caption(f"Total de mediciones: {len(df_grupo)}")
                        st.dataframe(df_grupo, use_container_width=True, height=400)
                        
                        csv_grupo = df_grupo.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label=f"📥 Descargar datos de {tipo_agrupacion}: {valor_seleccionado} (CSV)",
                            data=csv_grupo,
                            file_name=f"soilflux_{tipo_agrupacion.lower()}_{str(valor_seleccionado).replace(' ', '_')}.csv",
                            mime="text/csv",
                            help=f"Descarga todas las mediciones del grupo seleccionado"
                        )
        else:
            st.warning(f"⚠️ La columna '{tipo_agrupacion}' no está disponible en los datos")
    
    # ====== VERIFICACIÓN DE METADATOS ======
    st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
    with st.expander("🔍 Verificar datos de metadatos", expanded=False):
        st.markdown("<h4 style='color: #3498DB;'>Diagnóstico de columnas de agrupación</h4>", unsafe_allow_html=True)
        
        st.info("ℹ️ Las columnas Nomenclatura, Parcela, Área y Especie son **etiquetas de texto** usadas para agrupar y filtrar datos. NO se usan como valores numéricos.")
        
        # Mostrar información de cada columna de metadatos
        for col in ['Nomenclatura', 'Parcela', 'Área', 'Especie']:
            if col in df_vista.columns:
                # Obtener valores únicos excluyendo vacíos
                todos_valores = df_vista[col].tolist()
                valores_no_vacios = [v for v in todos_valores if v and str(v).strip() != '']
                valores_unicos = sorted(set(valores_no_vacios))
                
                st.markdown(f"**{col}:**")
                col1, col2, col3 = st.columns(3)
                col1.metric("Total de filas", len(df_vista))
                col2.metric("Valores válidos", len(valores_no_vacios))
                col3.metric("Valores únicos", len(valores_unicos))
                
                if valores_unicos:
                    st.success(f"✅ Grupos encontrados: **{', '.join(valores_unicos)}**")
                else:
                    st.error(f"❌ La columna '{col}' está completamente vacía")
                    st.warning("Posibles causas:")
                    st.write("• La columna no existe en el CSV original")
                    st.write("• El encabezado del CSV no incluye esta columna")
                    st.write("• Los valores están en NaN/vacío en todas las filas")
                
                st.markdown("---")
            else:
                st.error(f"❌ La columna '{col}' no existe en df_vista")
        
        st.markdown("<h4 style='color: #3498DB; margin-top: 1.5rem;'>Primeras 20 filas con metadatos</h4>", unsafe_allow_html=True)
        columnas_verificar = ['timestamp', 'chamber_id', 'lat', 'lon', 'Nomenclatura', 'Parcela', 'Área', 'Especie']
        columnas_existentes = [c for c in columnas_verificar if c in df_vista.columns]
        st.dataframe(df_vista[columnas_existentes].head(20), use_container_width=True)
        
        st.markdown("<h4 style='color: #3498DB; margin-top: 1.5rem;'>Estructura del DataFrame</h4>", unsafe_allow_html=True)
        st.write(f"**Total de filas:** {len(df_vista)}")
        st.write(f"**Columnas:** {', '.join(df_vista.columns.tolist())}")


# =====================================================================
# PUNTO DE ENTRADA
# =====================================================================

if __name__ == "__main__":
    main()

