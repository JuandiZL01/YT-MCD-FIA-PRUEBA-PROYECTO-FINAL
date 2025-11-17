import pandas as pd
import streamlit as st

@st.cache_data
def load_data():
    """Carga el inventario desde el CSV."""
    try:
        # Asegúrate de que el CSV esté en la misma carpeta
        df = pd.read_csv("inventario.csv")
        df['Modelo'] = df['Modelo'].astype(str)
        # Corregir errores de tipeo en los datos si es necesario (ej. '1s' a '1186')
        # Pero es mejor tener el CSV limpio desde el inicio.
        return df
    except FileNotFoundError:
        st.error("Error: El archivo 'inventario.csv' no se encontró.")
        return pd.DataFrame()

def find_vehicle_model(df, query):
    """
    Intenta encontrar el nombre del modelo en el CSV que coincida con la consulta del usuario.
    Ej: 'aveo 2009' debe coincidir con 'Chevrolet Aveo (08-15)'
    """
    if df.empty:
        return None

    query_parts = query.lower().split()
    unique_models = df['Modelo'].unique()
    
    # 1. Búsqueda Directa (Precisa)
    for model_name in unique_models:
        model_lower = model_name.lower()
        # Comprueba si todas las partes de la consulta están en el nombre del modelo
        if all(part in model_lower for part in query_parts):
            return model_name 

    # 2. Búsqueda Parcial (Menos precisa)
    for part in query_parts:
        # Palabras a ignorar en la búsqueda parcial
        if part in ["chevrolet", "kia", "nissan", "hyundai", "renault", "toyota", "peugeot", "de", "mi", "del", "para"]:
            continue 
            
        for model_name in unique_models:
            if part in model_name.lower():
                return model_name 

    return None

def get_maintenance_kit(df, model_name, kit_type):
    """
    Construye un kit de mantenimiento (5000 o 10000) para un modelo dado.
    """
    if model_name is None:
        return pd.DataFrame(), 0.0

    df_model = df[df['Modelo'].str.contains(model_name, case=False, na=False)].copy()

    if kit_type == "5000":
        # Kit Standard: Aceite semi-sintético + filtro estándar
        parts_needed = ["Aceite Semi-sintético", "Filtro de Aceite Estándar"]
    
    elif kit_type == "10000":
        # Kit Premium: Aceite sintético + filtros premium/advance
        parts_needed = [
            "Aceite Sintético", 
            "Filtro de Aceite Premium", 
            "Filtro de Aire", 
            "Filtro de Cabina",
            "Filtro de Combustible" # Diesel o Gasolina
        ]
    
    df_kit = df_model[df_model['Descripcion'].str.contains('|'.join(parts_needed), case=False, na=False)]
    df_kit = df_kit.drop_duplicates(subset=['Descripcion'])
    total = df_kit['Precio'].sum()
    
    return df_kit, total

def get_brake_kit(df, model_name, kit_quality):
    """
    Construye un kit de frenos (Standard o Premium) para un modelo dado.
    """
    if model_name is None:
        return pd.DataFrame(), 0.0

    df_model = df[df['Modelo'].str.contains(model_name, case=False, na=False)].copy()

    if kit_quality == "Standard":
        # Kit Standard: Pastillas Carbón + Discos Kashima + Zapatas Kashima + Tambores TRW
        parts_to_find = [
            "Pastillas Delanteras Carbón",
            "Pastillas Posteriores Carbón",
            "Discos de Freno Delanteros (Par), Kashima",
            "Discos de Freno Posteriores (Par), Kashima",
            "Zapatas Posteriores (Juego)", # Solo hay Kashima
            "Tambores de Freno (Par)" # Solo hay TRW
        ]
        
    elif kit_quality == "Premium":
        # Kit Premium: Pastillas Cerámica + Discos TRW + Tambores TRW
        parts_to_find = [
            "Pastillas Delanteras Cerámica",
            "Pastillas Posteriores Cerámica",
            "Discos de Freno Delanteros (Par), TRW",
            "Discos de Freno Posteriores (Par), TRW",
            "Tambores de Freno (Par)" # Solo hay TRW
        ]

    # Crear filtros lógicos más precisos
    conditions = []
    if kit_quality == "Standard":
        conditions.append(df_model['Descripcion'].str.contains('Carbón', case=False))
        conditions.append(df_model['Descripcion'].str.contains('Kashima', case=False) & df_model['Descripcion'].str.contains('Discos de Freno', case=False))
        conditions.append(df_model['Descripcion'].str.contains('Zapatas Posteriores', case=False))
        conditions.append(df_model['Descripcion'].str.contains('Tambores de Freno', case=False))
    
    elif kit_quality == "Premium":
        conditions.append(df_model['Descripcion'].str.contains('Cerámica', case=False))
        conditions.append(df_model['Descripcion'].str.contains('TRW', case=False) & df_model['Descripcion'].str.contains('Discos de Freno', case=False))
        conditions.append(df_model['Descripcion'].str.contains('Tambores de Freno', case=False)) # Zapatas no son premium

    # Combinar todas las condiciones con un OR (|)
    combined_conditions = pd.Series([False] * len(df_model), index=df_model.index)
    for cond in conditions:
        combined_conditions = combined_conditions | cond
        
    df_kit = df_model[combined_conditions]
    
    total = df_kit['Precio'].sum()
    
    return df_kit, total