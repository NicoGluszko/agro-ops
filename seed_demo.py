import math
from database import (
    crear_equipo,
    crear_lote,
    obtener_equipos,
    obtener_lotes,
    obtener_ordenes_detalladas,
    registrar_orden,
)


def calcular_delta_t_stull(temp_c: float, humedad_rel: float) -> float:
    """Calcula Delta T (T seca - T bulbo húmedo) mediante la ecuación de Stull."""
    t_bulbo_humedo = (
        temp_c * math.atan(0.151977 * math.sqrt(humedad_rel + 8.313659))
        + math.atan(temp_c + humedad_rel)
        - math.atan(humedad_rel - 1.676331)
        + 0.00391838 * (humedad_rel ** 1.5) * math.atan(0.023101 * humedad_rel)
        - 4.686035
    )
    return round(temp_c - t_bulbo_humedo, 2)


def evaluar_estado_clima(viento_kmh: float, delta_t: float) -> str:
    """Replica las reglas de seguridad de aplicación agrícola."""
    if viento_kmh > 15.0 or delta_t < 2.0 or delta_t > 10.0:
        return "Alerta"
    if viento_kmh > 10.0 or delta_t > 8.0:
        return "Precaución"
    return "Óptima"


def asegurar_lotes_demo() -> dict[str, int]:
    """Crea lotes de demostración solo si no existen y devuelve {nombre_lote: id}."""
    lotes_objetivo = [
        ("Estancia La Loma", "Lote Norte", 85.0, -31.2503, -61.4867),
        ("Agropecuaria del Centro", "El Bajo", 120.0, -31.0510, -61.4420),
        ("Establecimiento San Jorge", "Lote 4 - Ruta", 95.0, -30.9850, -61.4120),
        ("Campos del Oeste", "Potrero Sur", 60.0, -31.1180, -61.5230),
    ]
    existentes = set(obtener_lotes()["nombre_lote"].tolist())

    for cliente, nombre, sup, lat, lon in lotes_objetivo:
        if nombre not in existentes:
            crear_lote(cliente, nombre, sup, lat, lon)
            print(f"Lote creado: {cliente} - {nombre}")

    df_lotes = obtener_lotes()
    return dict(zip(df_lotes["nombre_lote"], df_lotes["id"]))


def asegurar_equipos_demo() -> dict[str, int]:
    """Crea equipos de demostración solo si no existen y devuelve {nombre: id}."""
    equipos_objetivo = [
        ("DJI Agras T50", "Drone Agrícola", 10.0, 45.0),
        ("Pulverizadora Metalfor 7040", "Autopropulsada", 32.0, 95.0),
        ("Pulverizadora Pla MAP 3", "Autopropulsada", 36.0, 105.0),
    ]
    existentes = set(obtener_equipos()["nombre"].tolist())

    for nombre, tipo, ancho, costo_h in equipos_objetivo:
        if nombre not in existentes:
            crear_equipo(nombre, tipo, ancho, costo_h)
            print(f"Equipo creado: {nombre}")

    df_equipos = obtener_equipos()
    return dict(zip(df_equipos["nombre"], df_equipos["id"]))


def cargar_ordenes_demo() -> None:
    """Inserta 15 órdenes variadas si la base todavía tiene menos de 10 registros."""
    ordenes_actuales = len(obtener_ordenes_detalladas())
    if ordenes_actuales >= 10:
        print(f"Ya existen {ordenes_actuales} órdenes en Supabase. No se cargaron duplicados.")
        return

    lotes_id = asegurar_lotes_demo()
    equipos_id = asegurar_equipos_demo()

    # (fecha, lote, equipo, ha, hs, gasoil, usd, temp_c, hum_rel, viento_kmh, obs)
    ordenes_demo = [
        ("2026-11-12", "Lote Norte", "Pulverizadora Metalfor 7040", 85.0, 3.2, 74.0, 1360.0, 19.5, 68.0, 7.2, "Barbecho químico: Glifosato + 2,4-D + Aceite"),
        ("2026-11-14", "Potrero Sur", "DJI Agras T50", 42.0, 2.4, 0.0, 690.0, 18.2, 72.0, 6.4, "Aplicación selectiva post-lluvia con piso blando"),
        ("2026-11-16", "El Bajo", "Pulverizadora Pla MAP 3", 115.0, 3.8, 92.0, 2185.0, 26.8, 42.0, 12.1, "Pre-emergente soja: Sulfentrazone + S-Metolaclor"),
        ("2026-11-18", "Lote 4 - Ruta", "Pulverizadora Metalfor 7040", 90.0, 3.5, 81.0, 1530.0, 21.0, 64.0, 8.8, "Control de rama negra con boquillas aire inducido"),
        ("2026-11-19", "Potrero Sur", "DJI Agras T50", 55.0, 3.1, 0.0, 935.0, 32.4, 29.0, 17.8, "Interrumpida a media tarde por ráfagas y evaporación"),
        ("2026-11-21", "El Bajo", "Pulverizadora Pla MAP 3", 120.0, 4.0, 98.0, 1980.0, 20.4, 66.0, 7.5, "Insecticida en maíz V6 + coadyuvante antideriva"),
        ("2026-11-23", "Lote Norte", "DJI Agras T50", 60.0, 3.4, 0.0, 1080.0, 23.1, 58.0, 9.2, "Aplicación de fungicida preventivo en cabecera"),
        ("2026-11-24", "Lote 4 - Ruta", "Pulverizadora Pla MAP 3", 95.0, 3.1, 78.0, 1710.0, 24.8, 52.0, 13.4, "Control de gramíneas: Cletodim + aceite metilado"),
        ("2026-11-26", "Potrero Sur", "Pulverizadora Metalfor 7040", 60.0, 2.3, 52.0, 1020.0, 14.5, 91.0, 2.8, "Alerta temprana por posible inversión térmica al amanecer"),
        ("2026-11-27", "El Bajo", "DJI Agras T50", 50.0, 2.8, 0.0, 875.0, 22.0, 61.0, 8.1, "Repaso de manchones de yuyo colorado"),
        ("2026-11-29", "Lote Norte", "Pulverizadora Metalfor 7040", 80.0, 3.0, 69.0, 1440.0, 25.5, 48.0, 11.5, "Aplicación foliar con fertilizante líquido"),
        ("2026-11-30", "Lote 4 - Ruta", "DJI Agras T50", 48.0, 2.7, 0.0, 840.0, 19.8, 70.0, 6.9, "Control de chinches en bordes del lote"),
        ("2026-12-01", "El Bajo", "Pulverizadora Pla MAP 3", 110.0, 3.6, 89.0, 2090.0, 27.2, 43.0, 12.6, "Fungicida mezcla estrobilurina + triazol"),
        ("2026-12-03", "Lote Norte", "Pulverizadora Metalfor 7040", 75.0, 2.9, 66.0, 1350.0, 20.6, 65.0, 7.8, "Insecticida para oruga bolillera - ventana ideal"),
        ("2026-12-04", "Lote 4 - Ruta", "Pulverizadora Pla MAP 3", 85.0, 2.8, 71.0, 1615.0, 28.9, 36.0, 19.2, "Fuerte viento norte - se sugiere auditar calidad de cobertura"),
    ]

    for fecha, lote, equipo, ha, hs, gasoil, usd, temp, hum, viento, obs in ordenes_demo:
        delta_t = calcular_delta_t_stull(temp, hum)
        estado = evaluar_estado_clima(viento, delta_t)

        registrar_orden(
            fecha=fecha,
            lote_id=lotes_id[lote],
            equipo_id=equipos_id[equipo],
            hectareas_aplicadas=ha,
            horas_motor=hs,
            litros_gasoil=gasoil,
            costo_insumo_usd=usd,
            viento_kmh=viento,
            temp_c=temp,
            humedad_rel=hum,
            delta_t=delta_t,
            estado_clima=estado,
            observaciones=obs,
        )

    print(f"Listo: se cargaron {len(ordenes_demo)} órdenes demo en Supabase.")


if __name__ == "__main__":
    cargar_ordenes_demo()