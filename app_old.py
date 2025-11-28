"""
Aplicativo de análisis de datos SoilFlux Pro
Desarrollado para visualización de campañas de medición de gases de efecto invernadero en suelo
"""

import streamlit as st
import pandas as pd
import numpy as np
import json
import zipfile
from io import BytesIO
import folium
from streamlit_folium import st_folium
import plotly.express as px
from datetime import datetime

# Configuración de la página
st.set_page_config(
    page_title="Analizador SoilFlux Pro",
    page_icon="🌱",
    layout="wide"
)

# =====================================================================
# FUNCIONES DE LECTURA Y PROCESAMIENTO
# =====================================================================

def leer_csv_soilflux(archivo_bytes):
    """
    Lee un archivo CSV de datos procesados de SoilFlux Pro
    
    Parámetros:
    -----------
    archivo_bytes : bytes
        Contenido del archivo CSV
    
    Retorna:
    --------
    df : DataFrame
        Datos completos del CSV
    """
    try:
        # Leer CSV desde bytes
        df = pd.read_csv(BytesIO(archivo_bytes))
        
        # Convertir columnas numéricas
        for col in df.columns:
            if df[col].dtype == 'object':
                try:
                    df[col] = pd.to_numeric(df[col], errors='ignore')
                except:
                    pass
        
        # Convertir DATE_TIME a datetime si existe
        for col in df.columns:
            if 'DATE_TIME' in col.upper() or 'DATETIME' in col.upper():
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                except:
                    pass
        
        return df
    
    except Exception as e:
        st.error(f"Error al leer el archivo CSV: {str(e)}")
        return None


def detectar_columna(df, palabras_clave):
    """
    Detecta una columna en el DataFrame basándose en palabras clave
    
    Parámetros:
    -----------
    df : DataFrame
        DataFrame donde buscar
    palabras_clave : list
        Lista de palabras clave a buscar (case-insensitive)
    
    Retorna:
    --------
    str o None
        Nombre de la primera columna que coincide, o None
    """
    for col in df.columns:
        for palabra in palabras_clave:
            if palabra.lower() in col.lower():
                return col
    return None


def detectar_columnas_clave(df):
    """
    Detecta automáticamente las columnas clave del DataFrame para datos procesados
    
    Retorna:
    --------
    dict : diccionario con las columnas detectadas
    """
    detecciones = {}
    
    # Detectar latitud y longitud
    detecciones['latitud'] = detectar_columna(df, ['LATITUDE', 'Latitude', 'latitude', 'Lat', 'lat'])
    detecciones['longitud'] = detectar_columna(df, ['LONGITUDE', 'Longitude', 'longitude', 'Lon', 'lon', 'Long'])
    
    # Detectar fecha/hora
    detecciones['datetime'] = detectar_columna(df, ['DATE_TIME', 'DateTime', 'datetime', 'DATETIME', 'Timestamp', 'timestamp'])
    
    # Detectar concentraciones medias (mean)
    detecciones['ch4_conc_mean'] = detectar_columna(df, ['CH4_DRY mean', 'CH4_DRY_mean', 'CH4 mean'])
    detecciones['co2_conc_mean'] = detectar_columna(df, ['CO2_DRY mean', 'CO2_DRY_mean', 'CO2 mean'])
    detecciones['n2o_conc_mean'] = detectar_columna(df, ['N2O_DRY mean', 'N2O_DRY_mean', 'N2O mean'])
    
    # Detectar flujos lineales (LIN)
    detecciones['ch4_flux_lin'] = detectar_columna(df, ['FCH4_DRY LIN', 'FCH4_DRY_LIN', 'FCH4 LIN'])
    detecciones['co2_flux_lin'] = detectar_columna(df, ['FCO2_DRY LIN', 'FCO2_DRY_LIN', 'FCO2 LIN'])
    detecciones['n2o_flux_lin'] = detectar_columna(df, ['FN2O_DRY LIN', 'FN2O_DRY_LIN', 'FN2O LIN'])
    
    return detecciones


def crear_timestamp(df, col_datetime):
    """
    Procesa la columna de datetime
    
    Retorna:
    --------
    Series : columna de datetime procesada
    """
    try:
        if col_datetime and col_datetime in df.columns:
            # Si ya es datetime, retornar
            if pd.api.types.is_datetime64_any_dtype(df[col_datetime]):
                return df[col_datetime]
            # Si no, intentar convertir
            return pd.to_datetime(df[col_datetime], errors='coerce')
        return None
    except Exception as e:
        st.warning(f"No se pudo procesar el datetime: {str(e)}")
        return None


def calcular_tiempo_relativo(timestamp):
    """
    Calcula el tiempo relativo desde el primer registro (en horas)
    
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
    tiempo_relativo = (timestamp - tiempo_inicial).dt.total_seconds() / 3600  # Convertir a horas
    return tiempo_relativo


# =====================================================================
# FUNCIONES DE VISUALIZACIÓN
# =====================================================================

def crear_mapa_satelital(df, col_lat, col_lon, columnas_dict):
    """
    Crea un mapa interactivo con Folium mostrando los puntos de medición
    
    Parámetros:
    -----------
    df : DataFrame
        Datos completos
    col_lat, col_lon : str
        Nombres de columnas de latitud y longitud
    columnas_dict : dict
        Diccionario con las columnas de concentraciones y flujos
    """
    # Filtrar datos válidos
    df_mapa = df[[col_lat, col_lon]].copy()
    df_mapa = df_mapa.dropna()
    
    if len(df_mapa) == 0:
        st.warning("No hay datos válidos de latitud y longitud para mostrar en el mapa")
        return None
    
    # Calcular centro del mapa
    centro_lat = df_mapa[col_lat].mean()
    centro_lon = df_mapa[col_lon].mean()
    
    # Crear mapa base con fondo satelital
    mapa = folium.Map(
        location=[centro_lat, centro_lon],
        zoom_start=15,
        tiles=None
    )
    
    # Agregar capa satelital de Esri
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri',
        name='Satélite Esri',
        overlay=False,
        control=True
    ).add_to(mapa)
    
    # Obtener columnas de concentración mean
    col_ch4_mean = columnas_dict.get('col_ch4_conc_mean')
    col_co2_mean = columnas_dict.get('col_co2_conc_mean')
    col_n2o_mean = columnas_dict.get('col_n2o_conc_mean')
    
    # Normalizar valores para color basado en CH4
    if col_ch4_mean and col_ch4_mean in df.columns:
        valores_ch4 = df[col_ch4_mean].dropna()
        if len(valores_ch4) > 0:
            min_ch4 = valores_ch4.min()
            max_ch4 = valores_ch4.max()
        else:
            min_ch4, max_ch4 = 0, 1
    else:
        min_ch4, max_ch4 = 0, 1
    
    # Agregar puntos al mapa
    for idx, row in df.iterrows():
        if pd.notna(row[col_lat]) and pd.notna(row[col_lon]):
            lat = row[col_lat]
            lon = row[col_lon]
            
            # Determinar color basado en concentración de CH4
            if col_ch4_mean and col_ch4_mean in df.columns and pd.notna(row[col_ch4_mean]):
                ch4_val = row[col_ch4_mean]
                if max_ch4 > min_ch4:
                    intensidad = (ch4_val - min_ch4) / (max_ch4 - min_ch4)
                else:
                    intensidad = 0.5
                # Color de verde (bajo) a rojo (alto)
                if intensidad < 0.5:
                    color = f'#{int(255*intensidad*2):02x}{255:02x}00'
                else:
                    color = f'#{255:02x}{int(255*(2-intensidad*2)):02x}00'
            else:
                color = 'blue'
            
            # Crear popup con información
            popup_html = f"""
            <div style="font-family: Arial; font-size: 12px; min-width: 200px;">
                <b style="font-size: 14px;">📍 Punto de Medición</b><br>
                <hr style="margin: 5px 0;">
                <b>Coordenadas:</b><br>
                • Lat: {lat:.6f}<br>
                • Lon: {lon:.6f}<br>
                <br>
                <b style="color: #2E7D32;">🌿 Concentraciones (mean):</b><br>
            """
            
            # Agregar concentraciones
            if col_ch4_mean and col_ch4_mean in df.columns and pd.notna(row[col_ch4_mean]):
                popup_html += f"• CH₄: {row[col_ch4_mean]:.2f}<br>"
            
            if col_co2_mean and col_co2_mean in df.columns and pd.notna(row[col_co2_mean]):
                popup_html += f"• CO₂: {row[col_co2_mean]:.2f}<br>"
            
            if col_n2o_mean and col_n2o_mean in df.columns and pd.notna(row[col_n2o_mean]):
                popup_html += f"• N₂O: {row[col_n2o_mean]:.2f}<br>"
            
            popup_html += "<br><b style='color: #1565C0;'>💨 Flujos (LIN):</b><br>"
            
            # Agregar flujos
            col_ch4_flux = columnas_dict.get('col_ch4_flux_lin')
            if col_ch4_flux and col_ch4_flux in df.columns and pd.notna(row[col_ch4_flux]):
                popup_html += f"• FCH₄: {row[col_ch4_flux]:.4f}<br>"
            
            col_co2_flux = columnas_dict.get('col_co2_flux_lin')
            if col_co2_flux and col_co2_flux in df.columns and pd.notna(row[col_co2_flux]):
                popup_html += f"• FCO₂: {row[col_co2_flux]:.4f}<br>"
            
            col_n2o_flux = columnas_dict.get('col_n2o_flux_lin')
            if col_n2o_flux and col_n2o_flux in df.columns and pd.notna(row[col_n2o_flux]):
                popup_html += f"• FN₂O: {row[col_n2o_flux]:.4f}<br>"
            
            popup_html += "</div>"
            
            # Agregar marcador circular
            folium.CircleMarker(
                location=[lat, lon],
                radius=8,
                popup=folium.Popup(popup_html, max_width=300),
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.7,
                weight=2
            ).add_to(mapa)
    
    return mapa


def mostrar_kpis(df, columnas_dict):
    """
    Muestra tarjetas KPI con estadísticas de los gases
    
    Parámetros:
    -----------
    df : DataFrame
        Datos completos
    columnas_dict : dict
        Diccionario con nombres de columnas seleccionadas
    """
    st.subheader("📊 Indicadores clave")
    
    gases = {
        'CH4': {
            'conc': columnas_dict.get('col_ch4_conc_mean'),
            'flux': columnas_dict.get('col_ch4_flux_lin')
        },
        'CO2': {
            'conc': columnas_dict.get('col_co2_conc_mean'),
            'flux': columnas_dict.get('col_co2_flux_lin')
        },
        'N2O': {
            'conc': columnas_dict.get('col_n2o_conc_mean'),
            'flux': columnas_dict.get('col_n2o_flux_lin')
        }
    }
    
    for gas, cols in gases.items():
        st.markdown(f"### {gas}")
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        # KPIs de concentración (mean)
        if cols['conc'] and cols['conc'] in df.columns:
            datos_conc = df[cols['conc']].dropna()
            if len(datos_conc) > 0:
                col1.metric("Mín Conc (mean)", f"{datos_conc.min():.2f}")
                col2.metric("Prom Conc (mean)", f"{datos_conc.mean():.2f}")
                col3.metric("Máx Conc (mean)", f"{datos_conc.max():.2f}")
            else:
                col1.metric("Mín Conc (mean)", "N/A")
                col2.metric("Prom Conc (mean)", "N/A")
                col3.metric("Máx Conc (mean)", "N/A")
        else:
            col1.metric("Mín Conc (mean)", "N/A")
            col2.metric("Prom Conc (mean)", "N/A")
            col3.metric("Máx Conc (mean)", "N/A")
        
        # KPIs de flujo (LIN)
        if cols['flux'] and cols['flux'] in df.columns:
            datos_flux = df[cols['flux']].dropna()
            if len(datos_flux) > 0:
                col4.metric("Mín Flujo (LIN)", f"{datos_flux.min():.4f}")
                col5.metric("Prom Flujo (LIN)", f"{datos_flux.mean():.4f}")
                col6.metric("Máx Flujo (LIN)", f"{datos_flux.max():.4f}")
            else:
                col4.metric("Mín Flujo (LIN)", "N/A")
                col5.metric("Prom Flujo (LIN)", "N/A")
                col6.metric("Máx Flujo (LIN)", "N/A")
        else:
            col4.metric("Mín Flujo (LIN)", "N/A")
            col5.metric("Prom Flujo (LIN)", "N/A")
            col6.metric("Máx Flujo (LIN)", "N/A")
        
        st.divider()


def crear_grafico_temporal(df, timestamp, tiempo_relativo, columna_y, titulo, tipo_eje="relativo"):
    """
    Crea un gráfico de línea temporal con Plotly
    
    Parámetros:
    -----------
    df : DataFrame
        Datos completos
    timestamp : Series
        Columna de tiempo absoluto
    tiempo_relativo : Series
        Tiempo en horas desde el inicio
    columna_y : str
        Columna a graficar en el eje Y
    titulo : str
        Título del gráfico
    tipo_eje : str
        "relativo" para horas desde inicio, "absoluto" para fecha/hora real
    """
    if columna_y not in df.columns:
        st.warning("No se puede crear el gráfico: la columna seleccionada no existe")
        return
    
    # Crear DataFrame temporal para el gráfico
    if tipo_eje == "relativo" and tiempo_relativo is not None:
        df_grafico = pd.DataFrame({
            'Tiempo': tiempo_relativo,
            'Valor': df[columna_y]
        }).dropna()
        xlabel = 'Tiempo desde inicio (horas)'
    elif timestamp is not None:
        df_grafico = pd.DataFrame({
            'Tiempo': timestamp,
            'Valor': df[columna_y]
        }).dropna()
        xlabel = 'Fecha y Hora'
    else:
        st.warning("No hay datos de tiempo disponibles para crear el gráfico")
        return
    
    if len(df_grafico) == 0:
        st.warning("No hay datos válidos para graficar")
        return
    
    # Crear gráfico
    fig = px.line(
        df_grafico,
        x='Tiempo',
        y='Valor',
        title=titulo,
        labels={'Tiempo': xlabel, 'Valor': columna_y},
        markers=True
    )
    
    fig.update_layout(
        xaxis_title=xlabel,
        yaxis_title=columna_y,
        hovermode='x unified',
        height=500
    )
    
    fig.update_traces(line_color='#1976D2', marker=dict(size=6))
    
    st.plotly_chart(fig, use_container_width=True)


def crear_tabla_resumen(df, columnas_dict):
    """
    Crea una tabla resumen con estadísticas de todos los gases
    
    Parámetros:
    -----------
    df : DataFrame
        Datos completos
    columnas_dict : dict
        Diccionario con nombres de columnas seleccionadas
    """
    datos_resumen = []
    
    gases = {
        'CH4': {
            'conc': columnas_dict.get('col_ch4_conc_mean'),
            'flux': columnas_dict.get('col_ch4_flux_lin')
        },
        'CO2': {
            'conc': columnas_dict.get('col_co2_conc_mean'),
            'flux': columnas_dict.get('col_co2_flux_lin')
        },
        'N2O': {
            'conc': columnas_dict.get('col_n2o_conc_mean'),
            'flux': columnas_dict.get('col_n2o_flux_lin')
        }
    }
    
    for gas, cols in gases.items():
        # Estadísticas de concentración (mean)
        if cols['conc'] and cols['conc'] in df.columns:
            datos = df[cols['conc']].dropna()
            if len(datos) > 0:
                datos_resumen.append({
                    'Gas': gas,
                    'Tipo': 'Concentración (mean)',
                    'Mínimo': f"{datos.min():.4f}",
                    'Promedio': f"{datos.mean():.4f}",
                    'Máximo': f"{datos.max():.4f}",
                    'Desv. Std': f"{datos.std():.4f}",
                    'N° Datos': len(datos)
                })
        
        # Estadísticas de flujo (LIN)
        if cols['flux'] and cols['flux'] in df.columns:
            datos = df[cols['flux']].dropna()
            if len(datos) > 0:
                datos_resumen.append({
                    'Gas': gas,
                    'Tipo': 'Flujo (LIN)',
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
    """
    
    # Título principal
    st.title("🌱 Analizador de Datos SoilFlux Pro")
    st.markdown("Análisis de campañas de medición de gases de efecto invernadero en suelo")
    
    # ====== BARRA LATERAL ======
    st.sidebar.header("📁 Carga de datos SoilFlux Pro")
    
    archivo_cargado = st.sidebar.file_uploader(
        "Selecciona un archivo CSV",
        type=['csv'],
        help="Archivo CSV procesado de SoilFlux Pro"
    )
    
    if archivo_cargado is None:
        st.info("👈 Sube un archivo CSV procesado de SoilFlux Pro para empezar el análisis")
        st.markdown("""
        ### Instrucciones:
        1. Selecciona un archivo `.csv` desde la barra lateral
        2. El sistema detectará automáticamente las columnas relevantes
        3. Explora los datos en las pestañas **Mapa Satelital** y **Análisis Temporal**
        
        ### Columnas esperadas:
        - **LATITUDE** y **LONGITUDE**: Coordenadas GPS
        - **DATE_TIME**: Fecha y hora de medición
        - **CH4_DRY mean**, **CO2_DRY mean**, **N2O_DRY mean**: Concentraciones medias
        - **FCH4_DRY LIN**, **FCO2_DRY LIN**, **FN2O_DRY LIN**: Flujos lineales
        """)
        return
    
    # ====== CARGAR Y PROCESAR DATOS ======
    if 'df_datos' not in st.session_state or st.session_state.get('archivo_actual') != archivo_cargado.name:
        with st.spinner("Cargando y procesando archivo..."):
            df_datos = leer_csv_soilflux(archivo_cargado.read())
            
            if df_datos is None:
                st.error("Error al cargar el archivo. Verifica que sea un archivo CSV válido.")
                return
            
            # Guardar en session_state
            st.session_state.df_datos = df_datos
            st.session_state.archivo_actual = archivo_cargado.name
            
            # Detectar columnas automáticamente
            detecciones = detectar_columnas_clave(df_datos)
            st.session_state.detecciones = detecciones
    
    df_datos = st.session_state.df_datos
    detecciones = st.session_state.detecciones
    
    # ====== INFORMACIÓN DEL ARCHIVO ======
    st.sidebar.success(f"✅ Archivo cargado: {archivo_cargado.name}")
    
    col_info1, col_info2, col_info3 = st.sidebar.columns(3)
    col_info1.metric("Filas", len(df_datos))
    col_info2.metric("Columnas", len(df_datos.columns))
    
    # Calcular rango de fechas si existe
    if detecciones.get('datetime'):
        try:
            temp_timestamp = crear_timestamp(df_datos, detecciones['datetime'])
            if temp_timestamp is not None and not temp_timestamp.isna().all():
                fecha_min = temp_timestamp.min()
                fecha_max = temp_timestamp.max()
                duracion = (fecha_max - fecha_min).total_seconds() / 3600  # horas
                col_info3.metric("Duración", f"{duracion:.1f}h")
        except:
            pass
    
    # Mostrar lista de columnas disponibles
    with st.sidebar.expander("📋 Ver todas las columnas"):
        for i, col in enumerate(df_datos.columns, 1):
            st.text(f"{i}. {col}")
    
    # ====== SELECCIÓN DE COLUMNAS ======
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 Configuración de columnas")
    
    # Latitud y Longitud
    col_lat = st.sidebar.selectbox(
        "Columna de Latitud",
        options=df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['latitud']) if detecciones['latitud'] else 0
    )
    
    col_lon = st.sidebar.selectbox(
        "Columna de Longitud",
        options=df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['longitud']) if detecciones['longitud'] else 0
    )
    
    # Fecha y Hora
    col_datetime = st.sidebar.selectbox(
        "Columna de DATE_TIME",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['datetime']) + 1 if detecciones['datetime'] else 0
    )
    
    # Crear timestamp y tiempo relativo
    col_datetime_sel = None if col_datetime == 'Ninguna' else col_datetime
    timestamp = crear_timestamp(df_datos, col_datetime_sel)
    tiempo_relativo = calcular_tiempo_relativo(timestamp)
    st.session_state.timestamp = timestamp
    st.session_state.tiempo_relativo = tiempo_relativo
    
    # Concentraciones medias (mean)
    st.sidebar.markdown("**Concentraciones (mean)**")
    
    col_ch4_mean = st.sidebar.selectbox(
        "CH4_DRY mean",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['ch4_conc_mean']) + 1 if detecciones['ch4_conc_mean'] else 0
    )
    
    col_co2_mean = st.sidebar.selectbox(
        "CO2_DRY mean",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['co2_conc_mean']) + 1 if detecciones['co2_conc_mean'] else 0
    )
    
    col_n2o_mean = st.sidebar.selectbox(
        "N2O_DRY mean",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['n2o_conc_mean']) + 1 if detecciones['n2o_conc_mean'] else 0
    )
    
    # Flujos lineales (LIN)
    st.sidebar.markdown("**Flujos (LIN)**")
    
    col_ch4_lin = st.sidebar.selectbox(
        "FCH4_DRY LIN",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['ch4_flux_lin']) + 1 if detecciones['ch4_flux_lin'] else 0
    )
    
    col_co2_lin = st.sidebar.selectbox(
        "FCO2_DRY LIN",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['co2_flux_lin']) + 1 if detecciones['co2_flux_lin'] else 0
    )
    
    col_n2o_lin = st.sidebar.selectbox(
        "FN2O_DRY LIN",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['n2o_flux_lin']) + 1 if detecciones['n2o_flux_lin'] else 0
    )
    
    # Guardar columnas seleccionadas en session_state
    st.session_state.col_lat = col_lat
    st.session_state.col_lon = col_lon
    st.session_state.col_ch4_conc_mean = None if col_ch4_mean == 'Ninguna' else col_ch4_mean
    st.session_state.col_co2_conc_mean = None if col_co2_mean == 'Ninguna' else col_co2_mean
    st.session_state.col_n2o_conc_mean = None if col_n2o_mean == 'Ninguna' else col_n2o_mean
    st.session_state.col_ch4_flux_lin = None if col_ch4_lin == 'Ninguna' else col_ch4_lin
    st.session_state.col_co2_flux_lin = None if col_co2_lin == 'Ninguna' else col_co2_lin
    st.session_state.col_n2o_flux_lin = None if col_n2o_lin == 'Ninguna' else col_n2o_lin
    
    # Preparar diccionario de columnas
    columnas_dict = {
        'col_ch4_conc_mean': st.session_state.col_ch4_conc_mean,
        'col_co2_conc_mean': st.session_state.col_co2_conc_mean,
        'col_n2o_conc_mean': st.session_state.col_n2o_conc_mean,
        'col_ch4_flux_lin': st.session_state.col_ch4_flux_lin,
        'col_co2_flux_lin': st.session_state.col_co2_flux_lin,
        'col_n2o_flux_lin': st.session_state.col_n2o_flux_lin
    }
    
    # ====== PESTAÑAS PRINCIPALES ======
    tab1, tab2 = st.tabs(["🗺️ Mapa Satelital", "📊 Análisis Temporal"])
    
    # ====== PESTAÑA 1: MAPA SATELITAL ======
    with tab1:
        st.header("Mapa Satelital de Puntos de Medición")
        
        if not col_lat or not col_lon:
            st.error("Debes seleccionar columnas de latitud y longitud en la barra lateral")
        else:
            with st.spinner("Generando mapa..."):
                mapa = crear_mapa_satelital(df_datos, col_lat, col_lon, columnas_dict)
                
                if mapa:
                    st_folium(mapa, width=None, height=600)
                    
                    # Leyenda
                    st.markdown("""
                    **Leyenda:**
                    - 🟢 **Verde**: Baja concentración de CH₄
                    - 🟡 **Amarillo**: Concentración media de CH₄
                    - 🔴 **Rojo**: Alta concentración de CH₄
                    
                    **Datos en popup:**
                    - Concentraciones medias (mean) de CH₄, CO₂, N₂O
                    - Flujos lineales (LIN) de CH₄, CO₂, N₂O
                    """)
    
    # ====== PESTAÑA 2: ANÁLISIS TEMPORAL ======
    with tab2:
        st.header("Análisis Temporal de Datos")
        
        # Mostrar KPIs
        mostrar_kpis(df_datos, columnas_dict)
        
        # Gráficos temporales
        st.markdown("---")
        st.subheader("📈 Gráficos Temporales")
        
        # Opciones de visualización
        col_select1, col_select2, col_select3 = st.columns(3)
        
        with col_select1:
            gas_seleccionado = st.selectbox(
                "Selecciona un gas",
                options=['CH4', 'CO2', 'N2O']
            )
        
        with col_select2:
            tipo_seleccionado = st.selectbox(
                "Selecciona el tipo de variable",
                options=['Concentración (mean)', 'Flujo (LIN)']
            )
        
        with col_select3:
            tipo_eje = st.selectbox(
                "Eje X",
                options=['Tiempo relativo (horas)', 'Fecha/Hora absoluta'],
                index=0
            )
        
        # Determinar columna a graficar
        if tipo_seleccionado == 'Concentración (mean)':
            columna_grafico = columnas_dict.get(f'col_{gas_seleccionado.lower()}_conc_mean')
        else:
            columna_grafico = columnas_dict.get(f'col_{gas_seleccionado.lower()}_flux_lin')
        
        tipo_eje_graf = "relativo" if tipo_eje == 'Tiempo relativo (horas)' else "absoluto"
        
        if columna_grafico:
            titulo_grafico = f"{tipo_seleccionado} de {gas_seleccionado} vs {tipo_eje}"
            crear_grafico_temporal(df_datos, timestamp, tiempo_relativo, columna_grafico, titulo_grafico, tipo_eje_graf)
        else:
            st.warning(f"No se ha seleccionado una columna válida para {gas_seleccionado} {tipo_seleccionado}")
        
        # Tabla resumen
        st.markdown("---")
        st.subheader("📋 Tabla Resumen de Estadísticas")
        crear_tabla_resumen(df_datos, columnas_dict)
        
        # Opción para ver datos completos
        st.markdown("---")
        with st.expander("🔍 Ver datos completos"):
            df_mostrar = df_datos.copy()
            
            # Agregar timestamp y tiempo relativo si existen
            if timestamp is not None:
                df_mostrar.insert(0, 'TIMESTAMP', timestamp)
            if tiempo_relativo is not None:
                df_mostrar.insert(1, 'TIEMPO_RELATIVO_H', tiempo_relativo)
            
            st.dataframe(df_mostrar, use_container_width=True, height=400)
            
            # Opción de descarga
            csv = df_mostrar.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Descargar todos los datos (CSV)",
                data=csv,
                file_name="datos_soilflux_procesados.csv",
                mime="text/csv"
            )
    
    # ====== BARRA LATERAL ======
    st.sidebar.header("📁 Carga de datos SoilFlux Pro")
    
    archivo_cargado = st.sidebar.file_uploader(
        "Selecciona un archivo .82z",
        type=['82z'],
        help="Archivo generado por el equipo SoilFlux Pro"
    )
    
    if archivo_cargado is None:
        st.info("👈 Sube un archivo .82z generado por SoilFlux Pro para empezar el análisis")
        st.markdown("""
        ### Instrucciones:
        1. Selecciona un archivo `.82z` desde la barra lateral
        2. El sistema detectará automáticamente las columnas relevantes
        3. Explora los datos en las pestañas **Mapa Satelital** y **Análisis general**
        
        ### Formatos soportados:
        - Archivos `.82z` (formato ZIP con data.csv y metadata.json)
        - Data.csv con tres filas de encabezado (instrumento, variable, unidad)
        """)
        return
    
    # ====== CARGAR Y PROCESAR DATOS ======
    if 'df_datos' not in st.session_state or st.session_state.get('archivo_actual') != archivo_cargado.name:
        with st.spinner("Cargando y procesando archivo..."):
            df_datos, metadata = leer_soilflux_82z(archivo_cargado.read())
            
            if df_datos is None:
                st.error("Error al cargar el archivo. Verifica que sea un archivo .82z válido.")
                return
            
            # Guardar en session_state
            st.session_state.df_datos = df_datos
            st.session_state.metadata = metadata
            st.session_state.archivo_actual = archivo_cargado.name
            
            # Detectar columnas automáticamente
            detecciones = detectar_columnas_clave(df_datos)
            st.session_state.detecciones = detecciones
    
    df_datos = st.session_state.df_datos
    detecciones = st.session_state.detecciones
    
    # ====== INFORMACIÓN DEL ARCHIVO ======
    st.sidebar.success(f"✅ Archivo cargado: {archivo_cargado.name}")
    
    col_info1, col_info2, col_info3 = st.sidebar.columns(3)
    col_info1.metric("Filas", len(df_datos))
    col_info2.metric("Columnas", len(df_datos.columns))
    
    # Calcular rango de fechas si existe
    if detecciones.get('fecha') and detecciones.get('hora'):
        try:
            temp_timestamp = crear_timestamp(df_datos, detecciones['fecha'], detecciones['hora'])
            if temp_timestamp is not None and not temp_timestamp.isna().all():
                fecha_min = temp_timestamp.min()
                fecha_max = temp_timestamp.max()
                duracion = (fecha_max - fecha_min).total_seconds() / 3600  # horas
                col_info3.metric("Duración", f"{duracion:.1f}h")
        except:
            pass
    
    # Mostrar lista de columnas disponibles
    with st.sidebar.expander("📋 Ver todas las columnas"):
        for i, col in enumerate(df_datos.columns, 1):
            st.text(f"{i}. {col}")
    
    # ====== SELECCIÓN DE COLUMNAS ======
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 Configuración de columnas")
    
    # Latitud y Longitud
    col_lat = st.sidebar.selectbox(
        "Columna de Latitud",
        options=df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['latitud']) if detecciones['latitud'] else 0
    )
    
    col_lon = st.sidebar.selectbox(
        "Columna de Longitud",
        options=df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['longitud']) if detecciones['longitud'] else 0
    )
    
    # Fecha y Hora
    col_fecha = st.sidebar.selectbox(
        "Columna de Fecha",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['fecha']) + 1 if detecciones['fecha'] else 0
    )
    
    col_hora = st.sidebar.selectbox(
        "Columna de Hora",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['hora']) + 1 if detecciones['hora'] else 0
    )
    
    # Crear timestamp
    col_fecha_sel = None if col_fecha == 'Ninguna' else col_fecha
    col_hora_sel = None if col_hora == 'Ninguna' else col_hora
    timestamp = crear_timestamp(df_datos, col_fecha_sel, col_hora_sel)
    st.session_state.timestamp = timestamp
    
    # Concentraciones
    st.sidebar.markdown("**Concentraciones**")
    
    col_ch4_conc = st.sidebar.selectbox(
        "CH4 Concentración",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['ch4_conc']) + 1 if detecciones['ch4_conc'] else 0
    )
    
    col_co2_conc = st.sidebar.selectbox(
        "CO2 Concentración",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['co2_conc']) + 1 if detecciones['co2_conc'] else 0
    )
    
    col_n2o_conc = st.sidebar.selectbox(
        "N2O Concentración",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['n2o_conc']) + 1 if detecciones['n2o_conc'] else 0
    )
    
    # Flujos
    st.sidebar.markdown("**Flujos**")
    
    col_ch4_flux = st.sidebar.selectbox(
        "CH4 Flujo",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['ch4_flux']) + 1 if detecciones['ch4_flux'] else 0
    )
    
    col_co2_flux = st.sidebar.selectbox(
        "CO2 Flujo",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['co2_flux']) + 1 if detecciones['co2_flux'] else 0
    )
    
    col_n2o_flux = st.sidebar.selectbox(
        "N2O Flujo",
        options=['Ninguna'] + df_datos.columns.tolist(),
        index=df_datos.columns.tolist().index(detecciones['n2o_flux']) + 1 if detecciones['n2o_flux'] else 0
    )
    
    # Guardar columnas seleccionadas en session_state
    st.session_state.col_lat = col_lat
    st.session_state.col_lon = col_lon
    st.session_state.col_ch4_conc = None if col_ch4_conc == 'Ninguna' else col_ch4_conc
    st.session_state.col_co2_conc = None if col_co2_conc == 'Ninguna' else col_co2_conc
    st.session_state.col_n2o_conc = None if col_n2o_conc == 'Ninguna' else col_n2o_conc
    st.session_state.col_ch4_flux = None if col_ch4_flux == 'Ninguna' else col_ch4_flux
    st.session_state.col_co2_flux = None if col_co2_flux == 'Ninguna' else col_co2_flux
    st.session_state.col_n2o_flux = None if col_n2o_flux == 'Ninguna' else col_n2o_flux
    
    # ====== PESTAÑAS PRINCIPALES ======
    tab1, tab2 = st.tabs(["🗺️ Mapa Satelital", "📊 Análisis general"])
    
    # ====== PESTAÑA 1: MAPA SATELITAL ======
    with tab1:
        st.header("Mapa Satelital de Puntos de Medición")
        
        col_ch4_conc_sel = st.session_state.col_ch4_conc
        col_ch4_flux_sel = st.session_state.col_ch4_flux
        
        if not col_lat or not col_lon:
            st.error("Debes seleccionar columnas de latitud y longitud en la barra lateral")
        else:
            with st.spinner("Generando mapa..."):
                mapa = crear_mapa_satelital(df_datos, col_lat, col_lon, col_ch4_conc_sel, col_ch4_flux_sel)
                
                if mapa:
                    st_folium(mapa, width=None, height=600)
                    
                    # Leyenda
                    st.markdown("""
                    **Leyenda:**
                    - 🟢 **Verde**: Baja concentración de CH4
                    - 🟡 **Amarillo**: Concentración media de CH4
                    - 🔴 **Rojo**: Alta concentración de CH4
                    - **Tamaño del círculo**: Proporcional al flujo de CH4
                    """)
    
    # ====== PESTAÑA 2: ANÁLISIS GENERAL ======
    with tab2:
        st.header("Análisis General de Datos")
        
        # Preparar diccionario de columnas
        columnas_dict = {
            'col_ch4_conc': st.session_state.col_ch4_conc,
            'col_co2_conc': st.session_state.col_co2_conc,
            'col_n2o_conc': st.session_state.col_n2o_conc,
            'col_ch4_flux': st.session_state.col_ch4_flux,
            'col_co2_flux': st.session_state.col_co2_flux,
            'col_n2o_flux': st.session_state.col_n2o_flux
        }
        
        # Mostrar KPIs
        mostrar_kpis(df_datos, columnas_dict)
        
        # Gráficos temporales
        st.markdown("---")
        st.subheader("📈 Gráficos Temporales")
        
        # Selector de gas y tipo
        col_select1, col_select2 = st.columns(2)
        
        with col_select1:
            gas_seleccionado = st.selectbox(
                "Selecciona un gas",
                options=['CH4', 'CO2', 'N2O']
            )
        
        with col_select2:
            tipo_seleccionado = st.selectbox(
                "Selecciona el tipo de variable",
                options=['Concentración', 'Flujo']
            )
        
        # Determinar columna a graficar
        if tipo_seleccionado == 'Concentración':
            columna_grafico = columnas_dict.get(f'col_{gas_seleccionado.lower()}_conc')
        else:
            columna_grafico = columnas_dict.get(f'col_{gas_seleccionado.lower()}_flux')
        
        if columna_grafico and timestamp is not None:
            titulo_grafico = f"{tipo_seleccionado} de {gas_seleccionado} en el tiempo"
            crear_grafico_temporal(df_datos, timestamp, columna_grafico, titulo_grafico)
        elif columna_grafico is None:
            st.warning(f"No se ha seleccionado una columna válida para {gas_seleccionado} {tipo_seleccionado}")
        else:
            st.warning("No hay datos de tiempo disponibles para crear el gráfico")
        
        # Tabla resumen
        st.markdown("---")
        st.subheader("📋 Tabla Resumen de Estadísticas")
        crear_tabla_resumen(df_datos, columnas_dict)
        
        # Opción para ver datos completos con filtros
        st.markdown("---")
        with st.expander("🔍 Ver datos completos"):
            # Opción de filtrado de columnas
            col_filtro1, col_filtro2 = st.columns(2)
            
            with col_filtro1:
                modo_vista = st.radio(
                    "Modo de visualización",
                    options=["Solo columnas importantes", "Todas las columnas"],
                    index=0
                )
            
            with col_filtro2:
                if modo_vista == "Todas las columnas":
                    st.info(f"Mostrando {len(df_datos.columns)} columnas")
                else:
                    st.info("Mostrando solo columnas relevantes para análisis")
            
            # Definir columnas importantes
            if modo_vista == "Solo columnas importantes":
                columnas_importantes = []
                
                # Agregar columnas seleccionadas
                if col_lat:
                    columnas_importantes.append(col_lat)
                if col_lon:
                    columnas_importantes.append(col_lon)
                if col_fecha_sel:
                    columnas_importantes.append(col_fecha_sel)
                if col_hora_sel:
                    columnas_importantes.append(col_hora_sel)
                
                # Agregar columnas de gases
                for key, col_name in columnas_dict.items():
                    if col_name and col_name in df_datos.columns:
                        columnas_importantes.append(col_name)
                
                # Agregar otras columnas relevantes (temperatura, presión, etc.)
                for col in df_datos.columns:
                    if any(palabra in col.upper() for palabra in ['T_CASE', 'PA ', 'TEMP', 'PRES', 'FLOW', 'H2O']):
                        if col not in columnas_importantes:
                            columnas_importantes.append(col)
                
                # Filtrar duplicados manteniendo orden
                columnas_importantes = list(dict.fromkeys(columnas_importantes))
                
                # Mostrar DataFrame filtrado
                if columnas_importantes:
                    df_mostrar = df_datos[columnas_importantes].copy()
                    
                    # Agregar timestamp si existe
                    if timestamp is not None:
                        df_mostrar.insert(0, 'TIMESTAMP', timestamp)
                    
                    st.dataframe(df_mostrar, use_container_width=True, height=400)
                    
                    # Opción de descarga
                    csv = df_mostrar.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        label="📥 Descargar datos filtrados (CSV)",
                        data=csv,
                        file_name="datos_soilflux_filtrados.csv",
                        mime="text/csv"
                    )
                else:
                    st.warning("No se encontraron columnas importantes")
            else:
                # Mostrar todas las columnas
                df_mostrar = df_datos.copy()
                
                # Agregar timestamp si existe
                if timestamp is not None:
                    df_mostrar.insert(0, 'TIMESTAMP', timestamp)
                
                st.dataframe(df_mostrar, use_container_width=True, height=400)
                
                # Opción de descarga
                csv = df_mostrar.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Descargar todos los datos (CSV)",
                    data=csv,
                    file_name="datos_soilflux_completos.csv",
                    mime="text/csv"
                )


# =====================================================================
# PUNTO DE ENTRADA
# =====================================================================

if __name__ == "__main__":
    main()
