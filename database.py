import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("No se encontró DATABASE_URL en el archivo .env")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


# --- ESCRITURAS (INSERT) ---

def crear_lote(
    cliente: str,
    nombre_lote: str,
    superficie_ha: float,
    latitud: float,
    longitud: float,
) -> None:
    """Inserta un nuevo lote con sus coordenadas en clientes_lotes."""
    query = text(
        """
        INSERT INTO clientes_lotes (cliente, nombre_lote, superficie_ha, latitud, longitud)
        VALUES (:cliente, :nombre_lote, :superficie_ha, :latitud, :longitud);
        """
    )
    with engine.begin() as conn:
        conn.execute(
            query,
            {
                "cliente": cliente.strip(),
                "nombre_lote": nombre_lote.strip(),
                "superficie_ha": float(superficie_ha),
                "latitud": float(latitud),
                "longitud": float(longitud),
            },
        )


def crear_equipo(
    nombre: str,
    tipo: str,
    ancho_labor_m: float,
    costo_hora_usd: float,
) -> None:
    """Inserta un nuevo equipo con sus caracteristicas en equipos."""
    query = text(
        """
        INSERT INTO equipos (nombre, tipo, ancho_labor_m, costo_hora_usd)
        VALUES (:nombre, :tipo, :ancho_labor_m, :costo_hora_usd);
        """
    )
    with engine.begin() as conn:
        conn.execute(
            query,
            {
                "nombre": nombre.strip(),
                "tipo": tipo.strip(),
                "ancho_labor_m": float(ancho_labor_m),
                "costo_hora_usd": float(costo_hora_usd),
            },
        )


def registrar_orden(
    fecha: str,
    lote_id: int,
    equipo_id: int,
    hectareas_aplicadas: float,
    horas_motor: float,
    litros_gasoil: float,
    costo_insumo_usd: float,
    viento_kmh: float,
    temp_c: float,
    humedad_rel: float,
    delta_t: float,
    estado_clima: str,
    observaciones: str = "",
) -> None:
    """Registra una orden de aplicación vinculando lote, equipo y clima en vivo."""
    query = text(
        """
        INSERT INTO ordenes_aplicacion (
            fecha, lote_id, equipo_id, hectareas_aplicadas, horas_motor,
            litros_gasoil, costo_insumo_usd, viento_kmh, temp_c,
            humedad_rel, delta_t, estado_clima, observaciones
        )
        VALUES (
            :fecha, :lote_id, :equipo_id, :hectareas_aplicadas, :horas_motor,
            :litros_gasoil, :costo_insumo_usd, :viento_kmh, :temp_c,
            :humedad_rel, :delta_t, :estado_clima, :observaciones
        );
        """
    )
    with engine.begin() as conn:
        conn.execute(
            query,
            {
                "fecha": fecha,
                "lote_id": int(lote_id),
                "equipo_id": int(equipo_id),
                "hectareas_aplicadas": float(hectareas_aplicadas),
                "horas_motor": float(horas_motor),
                "litros_gasoil": float(litros_gasoil),
                "costo_insumo_usd": float(costo_insumo_usd),
                "viento_kmh": float(viento_kmh),
                "temp_c": float(temp_c),
                "humedad_rel": float(humedad_rel),
                "delta_t": float(delta_t),
                "estado_clima": estado_clima,
                "observaciones": observaciones.strip(),
            },
        )
        
def actualizar_orden(
    orden_id: int,
    fecha: str,
    hectareas_aplicadas: float,
    horas_motor: float,
    litros_gasoil: float,
    costo_insumo_usd: float,
    observaciones: str = "",
) -> None:
    """Corrige los datos operativos de una orden existente sin alterar su auditoría climática."""
    query = text(
        """
        UPDATE ordenes_aplicacion
        SET
            fecha = :fecha,
            hectareas_aplicadas = :hectareas_aplicadas,
            horas_motor = :horas_motor,
            litros_gasoil = :litros_gasoil,
            costo_insumo_usd = :costo_insumo_usd,
            observaciones = :observaciones
        WHERE id = :orden_id;
        """
    )
    with engine.begin() as conn:
        conn.execute(
            query,
            {
                "orden_id": int(orden_id),
                "fecha": fecha,
                "hectareas_aplicadas": float(hectareas_aplicadas),
                "horas_motor": float(horas_motor),
                "litros_gasoil": float(litros_gasoil),
                "costo_insumo_usd": float(costo_insumo_usd),
                "observaciones": observaciones.strip(),
            },
        )


def eliminar_orden(orden_id: int) -> None:
    """Elimina de forma permanente una orden de aplicación por su ID."""
    query = text(
        """DELETE FROM ordenes_aplicacion 
        WHERE id = :orden_id;
        """
    )
    with engine.begin() as conn:
        conn.execute(
            query,
            {
                "orden_id": int(orden_id),
            },
        )
    

# --- LECTURAS (SELECT + JOIN) ---

def obtener_lotes() -> pd.DataFrame:
    query = text("SELECT * FROM clientes_lotes ORDER BY cliente, nombre_lote;")
    return pd.read_sql(query, engine)


def obtener_equipos() -> pd.DataFrame:
    query = text("SELECT * FROM equipos ORDER BY nombre;")
    return pd.read_sql(query, engine)


def obtener_ordenes_detalladas() -> pd.DataFrame:
    """Une las 3 tablas en PostgreSQL para traer nombres reales en vez de IDs."""
    query = text(
        """
        SELECT
            o.id,
            o.fecha,
            l.cliente,
            l.nombre_lote,
            e.nombre AS equipo,
            e.tipo AS tipo_equipo,
            o.hectareas_aplicadas,
            o.horas_motor,
            o.litros_gasoil,
            o.costo_insumo_usd,
            o.viento_kmh,
            o.temp_c,
            o.humedad_rel,
            o.delta_t,
            o.estado_clima,
            o.observaciones
        FROM ordenes_aplicacion o
        INNER JOIN clientes_lotes l ON o.lote_id = l.id
        INNER JOIN equipos e ON o.equipo_id = e.id
        ORDER BY o.fecha DESC, o.id DESC;
        """
    )
    return pd.read_sql(query, engine)

def obtener_resumen_flota() -> pd.DataFrame:
    """Calcula métricas ponderadas y conteo de alertas por equipo directo en PostgreSQL."""
    query = text(
        """
        SELECT
            e.nombre AS equipo,
            e.tipo AS tipo_equipo,
            COUNT(o.id) AS cantidad_labores,
            SUM(o.hectareas_aplicadas) AS total_hectareas,
            ROUND(SUM(o.hectareas_aplicadas) / NULLIF(SUM(o.horas_motor), 0), 2) AS ha_por_hora_pond,
            ROUND(SUM(o.litros_gasoil) / NULLIF(SUM(o.hectareas_aplicadas), 0), 2) AS litros_por_ha_pond,
            ROUND(SUM(o.costo_insumo_usd) / NULLIF(SUM(o.hectareas_aplicadas), 0), 2) AS costo_por_ha_usd,
            SUM(o.costo_insumo_usd) AS costo_total_usd,
            SUM(CASE WHEN o.estado_clima = 'Alerta' THEN 1 ELSE 0 END) AS labores_alerta
        FROM ordenes_aplicacion o
        INNER JOIN equipos e ON o.equipo_id = e.id
        GROUP BY e.nombre, e.tipo
        ORDER BY total_hectareas DESC;
        """
    )
    return pd.read_sql(query, engine)


# --- PRUEBA INTEGRADA (BD + OPEN-METEO) ---

if __name__ == "__main__":
    from clima import obtener_clima_lote

    # 1. Cargar datos iniciales solo si las tablas están vacías
    if obtener_lotes().empty:
        crear_lote("Estancia La Loma", "Lote Norte", 85.0, -31.2503, -61.4867)
        crear_lote("Agropecuaria del Centro", "El Bajo", 120.0, -31.0510, -61.4420)
        print("Lotes de prueba cargados.")

    if obtener_equipos().empty:
        crear_equipo("DJI Agras T50", "Drone Agrícola", 10.0, 45.0)
        crear_equipo("Pulverizadora Metalfor 7040", "Autopropulsada", 32.0, 95.0)
        print("Equipos de prueba cargados.")

    lotes = obtener_lotes()
    equipos = obtener_equipos()
    

    # 2. Registrar una orden de prueba consultando clima real del primer lote
    if obtener_ordenes_detalladas().empty:
        primer_lote = lotes.iloc[0]
        primer_equipo = equipos.iloc[0]

        clima_actual = obtener_clima_lote(
            latitud=float(primer_lote["latitud"]),
            longitud=float(primer_lote["longitud"]),
        )

        registrar_orden(
            fecha="2026-12-02",
            lote_id=int(primer_lote["id"]),
            equipo_id=int(primer_equipo["id"]),
            hectareas_aplicadas=45.0,
            horas_motor=2.5,
            litros_gasoil=18.0,
            costo_insumo_usd=675.0,
            viento_kmh=clima_actual["viento_kmh"],
            temp_c=clima_actual["temp_c"],
            humedad_rel=clima_actual["humedad_rel"],
            delta_t=clima_actual["delta_t"],
            estado_clima=clima_actual["estado_clima"],
            observaciones="Prueba integrada backend + Open-Meteo",
        )
        print("Orden de prueba registrada con clima en vivo.")

    # 3. Verificar el JOIN desde PostgreSQL
    df_ordenes = obtener_ordenes_detalladas()
    print("\nÓrdenes recuperadas con JOIN:")
    print(df_ordenes[["id", "fecha", "cliente", "nombre_lote", "equipo", "delta_t", "estado_clima"]])

    # 4. Verificar el GROUP BY ponderado
    print("\nResumen ponderado por flota (SQL GROUP BY):")
    print(obtener_resumen_flota())