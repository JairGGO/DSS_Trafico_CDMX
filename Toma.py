import requests
import os
import json
import praw

# CONFIGURACIÓN DE RUTAS
CARPETA_INTERNOS = "datos_movilidad_cdmx"
CARPETA_EXTERNOS = "datos_externos"
CARPETA_NO_ESTRUCTURADOS = "datos_no_estructurados"

API_URL = "https://datos.cdmx.gob.mx/api/3/action/package_search"

def extraer_datos(query="movilidad", rows=10, formato_filtro="CSV", callback=None):
    os.makedirs(CARPETA_INTERNOS, exist_ok=True)
    archivos_descargados = []
    try:
        res = requests.get(API_URL, params={"fq": f"groups:{query}", "rows": rows}, timeout=15)
        datasets = res.json().get("result", {}).get("results", [])
        for ds in datasets:
            for rec in ds.get("resources", []):
                if rec.get("format", "").upper() == formato_filtro:
                    r = requests.get(rec.get("url"), timeout=20)
                    nom = f"{rec.get('id')[:5]}_{rec.get('name')}.csv".replace(" ","_")
                    ruta = os.path.join(CARPETA_INTERNOS, nom)
                    with open(ruta, "wb") as f: f.write(r.content)
                    archivos_descargados.append(nom)
                    if callback: callback(f"Descargado: {nom}")
    except Exception as e:
        if callback: callback(f"Error: {e}")
    return archivos_descargados

def extraer_aire_externo():
    """Extrae datos de una plataforma EXTERNA real (Open-Meteo API)."""
    os.makedirs(CARPETA_EXTERNOS, exist_ok=True)
    
    # Coordenadas de CDMX para la API externa
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {
        "latitude": 19.4285,
        "longitude": -99.1277,
        "current": ["european_aqi", "pm10", "pm2_5"]
    }

    try:
        # Petición a plataforma externa
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        datos = r.json()

        # Convertimos la respuesta de la API externa a un CSV local
        import pandas as pd
        df = pd.DataFrame([datos["current"]])
        df["ciudad"] = "CDMX"
        
        ruta = os.path.join(CARPETA_EXTERNOS, "aire_externo_nasa_meteo.csv")
        df.to_csv(ruta, index=False)
        
        return "Datos extraídos de plataforma EXTERNA (Open-Meteo) [OK]"
    except Exception as e:
        return f"Error en conexión externa: {e}"

def extraer_reddit_no_estructurado():
    """Intenta extraer datos de Reddit y reporta error si no hay credenciales."""
    os.makedirs(CARPETA_NO_ESTRUCTURADOS, exist_ok=True)
    try:
        # Intento de conexión con PRAW
        reddit = praw.Reddit(
            client_id="TU_ID_AQUÍ", 
            client_secret="TU_SECRET_AQUÍ", 
            user_agent="DSS_App_v1"
        )
        # Si las credenciales son "TU_ID_AQUÍ", esto lanzará una excepción al intentar usarlo
        posts = []
        for post in reddit.subreddit("MexicoCity").hot(limit=5):
            posts.append({"titulo": post.title, "texto": post.selftext})
        
        ruta = os.path.join(CARPETA_NO_ESTRUCTURADOS, "reddit_data.json")
        with open(ruta, "w", encoding='utf-8') as f:
            json.dump(posts, f, indent=4, ensure_ascii=False)
        return "Datos de Reddit extraídos exitosamente [OK]"
    except Exception as e:
        # No creamos datos de prueba, solo reportamos el fallo
        return f"Error de conexión a Reddit API: Verifique credenciales. ({e})"

def listar_archivos_locales():
    """Busca archivos en todas las carpetas de datos."""
    total_archivos = []
    # Escaneamos las 3 carpetas
    for carpeta in [CARPETA_INTERNOS, CARPETA_EXTERNOS, CARPETA_NO_ESTRUCTURADOS]:
        if os.path.exists(carpeta):
            for f in os.listdir(carpeta):
                # Guardamos la ruta relativa para que la App sepa dónde abrirlo
                if f.endswith('.csv') or f.endswith('.json'):
                    total_archivos.append(os.path.join(carpeta, f))
    return total_archivos