import streamlit as st
import pandas as pd
import json
from openai import OpenAI
import logic # Importa nuestro archivo logic.py

# --- 1. Configuración de la Página y Carga de Datos ---
st.set_page_config(page_title="Asistente de Repuestos IA", layout="centered")
df_inventario = logic.load_data()

# --- 2. Conexión con OpenAI ---
try:
    client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])
except Exception as e:
    st.error("Error al configurar la API de OpenAI. Revisa tu archivo .streamlit/secrets.toml")
    st.stop()

# --- 3. Estilos CSS (Para parecerse al sketch) ---
st.markdown("""
<style>
    .stApp { background-color: #ffffff; }
    .title-box {
        background-color: #C0C0C0; /* Gris */
        padding: 10px 15px;
        border-radius: 10px;
        text-align: center;
        margin: 15px 0;
    }
    .title-box h1, .title-box h3 {
        color: black; margin: 0; font-weight: bold;
    }
    .kit-box {
        border-radius: 10px;
        padding: 15px;
        text-align: center;
        color: black;
        height: 120px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        margin-bottom: 10px;
    }
    .kit-box h4, .kit-box p {
        margin: 0; font-weight: bold;
    }
    .yellow-box { background-color: #FFD700; } /* Amarillo */
    .blue-box { background-color: #ADD8E6; } /* Azul Celeste */
    .response-box {
        background-color: #F0F0F0;
        border: 2px solid #C0C0C0;
        border-radius: 10px;
        padding: 15px;
        min-height: 150px;
    }
</style>
""", unsafe_allow_html=True)

# --- 4. Interfaz de Usuario (UI) ---

st.markdown('<div class="title-box"><h1>Kits de Mantenimiento</h1></div>', unsafe_allow_html=True)

# Cuadrícula 2x2 de Kits
col1, col2 = st.columns(2)
with col1:
    st.markdown('<div class="kit-box yellow-box"><h4>Aceite y filtros Standard</h4><p>5000 km</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="kit-box yellow-box"><h4>Frenos Standard</h4><p>25000-50000 km</p></div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="kit-box blue-box"><h4>Aceite y filtros Premium</h4><p>10000 km</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="kit-box blue-box"><h4>Frenos Premium</h4><p>50000-100000 km</p></div>', unsafe_allow_html=True)

# Área de Pregunta
st.markdown('<div class="title-box"><h3>Pregunta aquí</h3></div>', unsafe_allow_html=True)
user_query = st.text_input(
    "Nota: En la pregunta especificar, marca, modelo, año de fabricación, cilindraje del vehículo y la opción del kit.",
    placeholder="Ej: Kit de frenos standard para Aveo 1.6 2009"
)
submit_button = st.button("Consultar Asistente IA")

# Área de Respuesta
st.markdown('<div class="title-box"><h3>Respuesta</h3></div>', unsafe_allow_html=True)
response_area = st.container(border=True) # Usamos un contenedor para la respuesta


# --- 5. Lógica del Asistente IA (Prompt Engineering) ---

# El prompt del sistema que instruye a OpenAI 
SYSTEM_PROMPT = """
Eres un asistente experto en repuestos de vehículos para una tienda en Ecuador.
Tu única tarea es analizar la consulta del usuario y extraer 3 datos clave.
Responde únicamente en formato JSON con las siguientes llaves:

1.  `vehicle_query`: El texto exacto que describe al vehículo (marca, modelo, año, motor).
2.  `kit_type`: El tipo de kit. Debe ser "Mantenimiento" o "Frenos".
3.  `kit_quality`: La calidad del kit. Debe ser "Standard" o "Premium".

Mapea las solicitudes del usuario a estas categorías:
-   "5000 km", "standar", "estandar", "normal" (mantenimiento) -> `kit_type`: "Mantenimiento", `kit_quality`: "Standard"
-   "10000 km", "premium", "recomendada" (mantenimiento) -> `kit_type`: "Mantenimiento", `kit_quality`: "Premium"
-   "frenos standar", "frenos 25000" -> `kit_type`: "Frenos", `kit_quality`: "Standard"
-   "frenos premium", "frenos 50000" -> `kit_type`: "Frenos", `kit_quality`: "Premium"

Ejemplos:
-   Usuario: "kit de 10000 para mi d-max 2019"
    JSON: {"vehicle_query": "d-max 2019", "kit_type": "Mantenimiento", "kit_quality": "Premium"}
-   Usuario: "kit de frenos standard para aveo 1.6 2009"
    JSON: {"vehicle_query": "aveo 1.6 2009", "kit_type": "Frenos", "kit_quality": "Standard"}
-   Usuario: "frenos premium kia sportage r"
    JSON: {"vehicle_query": "kia sportage r", "kit_type": "Frenos", "kit_quality": "Premium"}

Si no puedes identificar las 3 llaves, responde con:
{"vehicle_query": null, "kit_type": null, "kit_quality": null}
"""

if "messages" not in st.session_state:
    st.session_state.messages = []

# Lógica que se ejecuta al presionar el botón
if submit_button and user_query:
    if df_inventario.empty:
        response_area.error("La base de datos (inventario.csv) no se pudo cargar. Revisa el archivo.")
    else:
        with st.spinner("Consultando al asistente IA y buscando en el inventario..."):
            try:
                # 1. Llamada a la IA de OpenAI
                completion = client.chat.completions.create(
                    model="gpt-4o", # Puedes usar "gpt-3.5-turbo" si prefieres
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_query}
                    ]
                )
                
                analysis = json.loads(completion.choices[0].message.content)
                
                vehicle_query = analysis.get('vehicle_query')
                kit_type = analysis.get('kit_type')
                kit_quality = analysis.get('kit_quality')

                if not all([vehicle_query, kit_type, kit_quality]):
                    response_area.error("No pude entender tu solicitud. Por favor, sé más específico, como dice la nota.")
                    st.stop()

                # 2. Búsqueda en la Lógica (Pandas)
                vehicle_name_found = logic.find_vehicle_model(df_inventario, vehicle_query)
                
                if not vehicle_name_found:
                    response_area.warning(f"No encontré un vehículo compatible con '{vehicle_query}' en mi base de datos.")
                    st.stop()
                
                kit_df = pd.DataFrame()
                total = 0.0
                title = ""

                # 3. Armar el Kit
                if kit_type == "Mantenimiento":
                    kit_interval = "5000" if kit_quality == "Standard" else "10000"
                    title = f"Kit de Mantenimiento {kit_quality} ({kit_interval} km) para: **{vehicle_name_found}**"
                    kit_df, total = logic.get_maintenance_kit(df_inventario, vehicle_name_found, kit_interval)
                
                elif kit_type == "Frenos":
                    title = f"Kit de Frenos {kit_quality} para: **{vehicle_name_found}**"
                    kit_df, total = logic.get_brake_kit(df_inventario, vehicle_name_found, kit_quality)

                # 4. Mostrar Resultados 
                with response_area:
                    st.markdown(f"##### {title}")
                    
                    if kit_df.empty:
                        st.error("No se encontraron los repuestos específicos para este kit.")
                    else:
                        st.dataframe(kit_df[['Item', 'Descripcion', 'Marca', 'Precio', 'Intervalo de Cambio (km)']], use_container_width=True)
                        st.markdown(f"<h3 style='text-align: right; color: black;'>Total: ${total:,.2f}</h3>", unsafe_allow_html=True)
                        
                        # Guardar en el historial de chat (opcional pero útil)
                        st.session_state.messages.append({"role": "user", "content": user_query})
                        st.session_state.messages.append({"role": "assistant", "content": f"Se generó un kit: {title} con un total de ${total:,.2f}"})


            except Exception as e:
                st.error(f"Ocurrió un error al procesar tu solicitud: {e}")
# Mostrar un mensaje inicial en el área de respuesta
else:
    if not user_query:
        response_area.markdown('<div class="response-box">Esperando consulta...</div>', unsafe_allow_html=True)