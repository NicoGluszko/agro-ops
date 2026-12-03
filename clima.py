import math
import requests

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def calcular_delta_t(temp_c: float, humedad_rel: float) -> float:
    """Calcula Delta T (T_seca - T_humeda) mediante la fórmula psicrométrica de Stull."""
    t_humeda = (
        temp_c * math.atan(0.151977 * math.sqrt(humedad_rel + 8.313659))
        + math.atan(temp_c + humedad_rel)
        - math.atan(humedad_rel - 1.676331)
        + 0.00391838 * (humedad_rel ** 1.5) * math.atan(0.023101 * humedad_rel)
        - 4.686035
    )
    return round(temp_c - t_humeda, 2)


def evaluar_condicion_clima(viento_kmh: float, delta_t: float) -> str:
    if viento_kmh > 15 or viento_kmh < 3 or delta_t > 10 or delta_t < 2:
        return "Alerta"
    elif viento_kmh >= 12 or delta_t > 8:
        return "Precaución"
    else:
        return "Óptima"
   

def obtener_clima_lote(latitud: float, longitud: float) -> dict:
    """Consulta condiciones actuales en Open-Meteo para un punto geográfico."""
    params = {
        "latitude": latitud,
        "longitude": longitud,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }

    respuesta = requests.get(OPEN_METEO_URL, params=params, timeout=10)
    respuesta.raise_for_status()
    datos = respuesta.json()["current"]

    temp_c = float(datos["temperature_2m"])
    humedad_rel = float(datos["relative_humidity_2m"])
    viento_kmh = float(datos["wind_speed_10m"])
    delta_t = calcular_delta_t(temp_c, humedad_rel)
    estado = evaluar_condicion_clima(viento_kmh, delta_t)

    return {
        "hora_medicion": datos["time"],
        "temp_c": round(temp_c, 2),
        "humedad_rel": round(humedad_rel, 2),
        "viento_kmh": round(viento_kmh, 2),
        "delta_t": delta_t,
        "estado_clima": estado,
    }


if __name__ == "__main__":
    # Coordenadas de prueba (Centro de Santa Fe)
    clima = obtener_clima_lote(latitud=-31.2503, longitud=-61.4867)
    print("Clima en vivo obtenido:")
    for clave, valor in clima.items():
        print(f"  - {clave}: {valor}")