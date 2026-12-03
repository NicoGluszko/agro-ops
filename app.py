import os
from datetime import date
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from clima import obtener_clima_lote
from database import (
    actualizar_orden,
    crear_equipo,
    crear_lote,
    eliminar_orden,
    obtener_equipos,
    obtener_lotes,
    obtener_ordenes_detalladas,
    obtener_resumen_flota,
    registrar_orden,
)
from reportes import (
    generar_excel_operaciones,
    generar_pdf_orden,
)

load_dotenv()

st.set_page_config(page_title="AgroOps | Gestión de Aplicaciones", page_icon="🚜", layout="wide")

USUARIO_VALIDO = os.getenv("APP_USER", "admin")
CLAVE_VALIDA = os.getenv("APP_PASSWORD", "agro2026")


@st.cache_data(ttl=600)
def consultar_clima_cache(latitud: float, longitud: float) -> dict:
    """Cachea la respuesta de Open-Meteo por 10 minutos para evitar llamadas repetidas."""
    return obtener_clima_lote(latitud, longitud)


def mostrar_login() -> None:
    """Pantalla de bloqueo hasta validar credenciales."""
    st.title("🚜 AgroOps — Acceso al Sistema")
    st.caption("Sistema de Gestión y Auditoría de Aplicaciones Agrícolas")

    col_izq, col_centro, col_der = st.columns([1, 2, 1])
    with col_centro:
        with st.form("form_login"):
            usuario = st.text_input("Usuario")
            clave = st.text_input("Contraseña", type="password")
            ingresar = st.form_submit_button("Ingresar", use_container_width=True)

        if ingresar:
            if usuario.strip() == USUARIO_VALIDO and clave == CLAVE_VALIDA:
                st.session_state["autenticado"] = True
                st.rerun()
            else:
                st.error("Usuario o contraseña incorrectos.")
           

# --- CONTROL DE SESIÓN ---
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False

if not st.session_state["autenticado"]:
    mostrar_login()
    st.stop()


# --- INTERFAZ PRINCIPAL (SOLO USUARIOS AUTENTICADOS) ---
col_titulo, col_salir = st.columns([5, 1])
with col_titulo:
    st.title("🚜 AgroOps — Panel Operativo")
with col_salir:
    st.write("")
    if st.button("Cerrar sesión", use_container_width=True):
        st.session_state["autenticado"] = False
        st.rerun()
        
if "flash_exito" in st.session_state:
    st.success(st.session_state.pop("flash_exito"))

tab_tablero, tab_nueva_orden, tab_catalogos = st.tabs(
    ["📊 Tablero y Flota", "🧪 Nueva Orden + Clima", "🗂️ Lotes y Equipos"]
)

# ==================== PESTAÑA 1: TABLERO GERENCIAL ====================
with tab_tablero:
    df_flota = obtener_resumen_flota()
    df_ordenes = obtener_ordenes_detalladas()

    if df_ordenes.empty:
        st.info("Todavía no hay órdenes registradas. Cargá la primera en la pestaña 'Nueva Orden + Clima'.")
    else:
        total_ha = float(df_ordenes["hectareas_aplicadas"].sum())
        total_usd = float(df_ordenes["costo_insumo_usd"].sum())
        total_alertas = int((df_ordenes["estado_clima"] == "Alerta").sum())
        costo_ha_pond = round(total_usd / total_ha, 2) if total_ha > 0 else 0.0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Superficie Aplicada", f"{total_ha:,.1f} ha")
        m2.metric("Inversión Insumos", f"USD {total_usd:,.2f}")
        m3.metric("Costo Ponderado", f"USD {costo_ha_pond:,.2f} / ha")
        m4.metric("Labores en Alerta", f"{total_alertas}")

        st.subheader("Rendimiento Ponderado por Equipo (PostgreSQL)")
        st.dataframe(df_flota, use_container_width=True, hide_index=True)

        st.subheader("Historial Detallado de Aplicaciones")
        st.dataframe(df_ordenes, use_container_width=True, hide_index=True)
        
        st.divider()
        st.subheader("📥 Exportar Reportes")
        col_exp_excel, col_exp_pdf = st.columns(2)

        with col_exp_excel:
            st.markdown("**Reporte Gerencial Completo (Excel)**")
            excel_bytes = generar_excel_operaciones(df_flota, df_ordenes)
            st.download_button(
                label="📊 Descargar Excel Multipestaña (.xlsx)",
                data=excel_bytes,
                file_name=f"AgroOps_Reporte_{date.today()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

        with col_exp_pdf:
            st.markdown("**Orden de Trabajo con Auditoría Climática (PDF)**")
            idx_pdf = st.selectbox(
                "Elegí la orden a emitir",
                options=df_ordenes.index,
                format_func=lambda i: (
                    f"Orden #{df_ordenes.loc[i, 'id']} — {df_ordenes.loc[i, 'cliente']} / "
                    f"{df_ordenes.loc[i, 'nombre_lote']} ({df_ordenes.loc[i, 'fecha']})"
                ),
                key="sel_orden_pdf",
            )
            orden_pdf = df_ordenes.loc[idx_pdf]
            pdf_bytes = generar_pdf_orden(orden_pdf)
            st.download_button(
                label=f"📄 Descargar Orden #{int(orden_pdf['id'])} (.pdf)",
                data=pdf_bytes,
                file_name=f"AgroOps_Orden_{int(orden_pdf['id'])}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
            
        with st.expander("✏️ Corregir o Eliminar una Orden"):
            idx_orden = st.selectbox(
                "Elegí la orden a modificar",
                options=df_ordenes.index,
                format_func=lambda i: (
                    f"ID #{df_ordenes.loc[i, 'id']} | {df_ordenes.loc[i, 'fecha']} | "
                    f"{df_ordenes.loc[i, 'nombre_lote']} — {df_ordenes.loc[i, 'equipo']} "
                    f"({df_ordenes.loc[i, 'hectareas_aplicadas']} ha)"
                ),
            )
            orden_sel = df_ordenes.loc[idx_orden]
            orden_id = int(orden_sel["id"])

            col_edit, col_del = st.columns([2, 1])

            with col_edit:
                st.markdown(f"**Editar datos operativos — Orden #{orden_id}**")
                with st.form(f"form_editar_{orden_id}"):
                    e1, e2 = st.columns(2)
                    with e1:
                        nueva_fecha = st.date_input(
                            "Fecha",
                            value=pd.to_datetime(orden_sel["fecha"]).date(),
                            key=f"edit_fecha_{orden_id}",
                        )
                        nuevas_ha = st.number_input(
                            "Hectáreas aplicadas",
                            min_value=0.1,
                            value=float(orden_sel["hectareas_aplicadas"]),
                            step=1.0,
                            key=f"edit_ha_{orden_id}",
                        )
                        nuevas_horas = st.number_input(
                            "Horas de motor",
                            min_value=0.1,
                            value=float(orden_sel["horas_motor"]),
                            step=0.5,
                            key=f"edit_hs_{orden_id}",
                        )
                    with e2:
                        nuevos_litros = st.number_input(
                            "Litros de gasoil",
                            min_value=0.0,
                            value=float(orden_sel["litros_gasoil"]),
                            step=1.0,
                            key=f"edit_lt_{orden_id}",
                        )
                        nuevo_costo = st.number_input(
                            "Costo insumos (USD)",
                            min_value=0.0,
                            value=float(orden_sel["costo_insumo_usd"]),
                            step=10.0,
                            key=f"edit_usd_{orden_id}",
                        )
                        nuevas_obs = st.text_input(
                            "Observaciones",
                            value=str(orden_sel["observaciones"] or ""),
                            key=f"edit_obs_{orden_id}",
                        )

                    btn_actualizar = st.form_submit_button("Guardar cambios", use_container_width=True)

                if btn_actualizar:
                    actualizar_orden(
                        orden_id=orden_id,
                        fecha=str(nueva_fecha),
                        hectareas_aplicadas=nuevas_ha,
                        horas_motor=nuevas_horas,
                        litros_gasoil=nuevos_litros,
                        costo_insumo_usd=nuevo_costo,
                        observaciones=nuevas_obs,
                    )
                    st.session_state["flash_exito"] = f"✅ Orden #{orden_id} actualizada correctamente."
                    st.rerun()

            with col_del:
                st.markdown(f"**Eliminar Orden #{orden_id}**")
                st.warning("Esta acción borra el registro de PostgreSQL de forma permanente.")
                confirmar_borrado = st.checkbox(
                    f"Confirmo eliminar la orden #{orden_id}",
                    key=f"chk_del_{orden_id}",
                )
                if st.button(
                    "🗑️ Eliminar orden",
                    type="primary",
                    disabled=not confirmar_borrado,
                    use_container_width=True,
                ):
                    eliminar_orden(orden_id)
                    st.session_state["flash_exito"] = f"🗑️ Orden #{orden_id} eliminada de PostgreSQL."
                    st.rerun()


# ==================== PESTAÑA 2: NUEVA ORDEN + CLIMA ====================
with tab_nueva_orden:
    df_lotes = obtener_lotes()
    df_equipos = obtener_equipos()

    if df_lotes.empty or df_equipos.empty:
        st.warning("Necesitás tener al menos un lote y un equipo cargados antes de registrar una orden.")
    else:
        col_sel1, col_sel2 = st.columns(2)
        with col_sel1:
            idx_lote = st.selectbox(
                "Seleccioná Lote",
                options=df_lotes.index,
                format_func=lambda i: f"{df_lotes.loc[i, 'cliente']} — {df_lotes.loc[i, 'nombre_lote']} ({df_lotes.loc[i, 'superficie_ha']} ha)",
            )
            lote_sel = df_lotes.loc[idx_lote]

        with col_sel2:
            idx_equipo = st.selectbox(
                "Seleccioná Equipo",
                options=df_equipos.index,
                format_func=lambda i: f"{df_equipos.loc[i, 'nombre']} ({df_equipos.loc[i, 'tipo']})",
            )
            equipo_sel = df_equipos.loc[idx_equipo]

        # Consulta de clima en vivo usando las coordenadas guardadas del lote
        st.subheader("Ventana Climática en Vivo (Open-Meteo)")
        try:
            clima = consultar_clima_cache(
                float(lote_sel["latitud"]),
                float(lote_sel["longitud"]),
            )
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Temperatura", f"{clima['temp_c']} °C")
            c2.metric("Humedad", f"{clima['humedad_rel']} %")
            c3.metric("Viento", f"{clima['viento_kmh']} km/h")
            c4.metric("Delta T", f"{clima['delta_t']} °C")
            c5.metric("Condición", clima["estado_clima"])

            if clima["estado_clima"] == "Alerta":
                st.error("⚠️ Condiciones fuera de ventana segura (deriva, evaporación o inversión térmica).")
            elif clima["estado_clima"] == "Precaución":
                st.warning("⚡ Condiciones marginales: extremar control de tamaño de gota y deriva.")
            else:
                st.success("✅ Ventana climática óptima para aplicar.")
        except Exception as e:
            st.error(f"No se pudo consultar el clima en vivo: {e}")
            clima = None

        st.subheader("Datos Operativos de la Labor")
        with st.form("form_nueva_orden"):
            f1, f2, f3 = st.columns(3)
            with f1:
                fecha_orden = st.date_input("Fecha", value=date.today())
                hectareas = st.number_input(
                    "Hectáreas aplicadas",
                    min_value=0.1,
                    max_value=float(lote_sel["superficie_ha"]),
                    value=min(50.0, float(lote_sel["superficie_ha"])),
                    step=1.0,
                )
            with f2:
                horas_motor = st.number_input("Horas de motor", min_value=0.1, value=2.0, step=0.5)
                litros_gasoil = st.number_input("Litros de gasoil (0 si es eléctrico)", min_value=0.0, value=15.0, step=1.0)
            with f3:
                costo_insumo = st.number_input("Costo total insumos (USD)", min_value=0.0, value=500.0, step=10.0)
                observaciones = st.text_input("Observaciones / Caldo aplicado", placeholder="Ej: Glifosato + Cletodim + Coadyuvante")

            guardar_orden = st.form_submit_button("Registrar Orden en Supabase", use_container_width=True)

        if guardar_orden:
            if clima is None:
                st.error("No se puede registrar sin lectura climática válida.")
            else:
                registrar_orden(
                    fecha=str(fecha_orden),
                    lote_id=int(lote_sel["id"]),
                    equipo_id=int(equipo_sel["id"]),
                    hectareas_aplicadas=hectareas,
                    horas_motor=horas_motor,
                    litros_gasoil=litros_gasoil,
                    costo_insumo_usd=costo_insumo,
                    viento_kmh=clima["viento_kmh"],
                    temp_c=clima["temp_c"],
                    humedad_rel=clima["humedad_rel"],
                    delta_t=clima["delta_t"],
                    estado_clima=clima["estado_clima"],
                    observaciones=observaciones,
                )
                st.session_state["flash_exito"] = (
                    f"✅ Orden registrada: {hectareas} ha en {lote_sel['nombre_lote']} con {equipo_sel['nombre']}."
                    )
                st.rerun()


# ==================== PESTAÑA 3: ALTAS DE LOTES Y EQUIPOS ====================
with tab_catalogos:
    col_lote, col_equipo = st.columns(2)

    with col_lote:
        st.subheader("Nuevo Cliente / Lote")
        with st.form("form_nuevo_lote", clear_on_submit=True):
            cliente = st.text_input("Cliente / Establecimiento")
            nombre_lote = st.text_input("Nombre del Lote")
            superficie = st.number_input("Superficie total (ha)", min_value=0.5, value=80.0, step=5.0)
            latitud = st.number_input("Latitud", value=-31.250300, format="%.6f")
            longitud = st.number_input("Longitud", value=-61.486700, format="%.6f")
            crear_lote_btn = st.form_submit_button("Guardar Lote", use_container_width=True)

        if crear_lote_btn:
            if not cliente.strip() or not nombre_lote.strip():
                st.error("Completá el cliente y el nombre del lote.")
            else:
                crear_lote(cliente, nombre_lote, superficie, latitud, longitud)
                st.session_state["flash_exito"] = f"✅ Lote '{nombre_lote}' guardado en Supabase."
                st.rerun()

    with col_equipo:
        st.subheader("Nuevo Equipo en Flota")
        with st.form("form_nuevo_equipo", clear_on_submit=True):
            nombre_eq = st.text_input("Nombre del Equipo", placeholder="Ej: Pulverizadora Pla MAP 3")
            tipo_eq = st.selectbox("Tipo", ["Autopropulsada", "Drone Agrícola", "De Arrastre"])
            ancho_m = st.number_input("Ancho de labor (m)", min_value=1.0, value=28.0, step=0.5)
            costo_h = st.number_input("Costo operativo por hora (USD)", min_value=0.0, value=85.0, step=5.0)
            crear_eq_btn = st.form_submit_button("Guardar Equipo", use_container_width=True)

        if crear_eq_btn:
            if not nombre_eq.strip():
                st.error("Ingresá el nombre del equipo.")
            else:
                crear_equipo(nombre_eq, tipo_eq, ancho_m, costo_h)
                st.session_state["flash_exito"] = f"✅ Equipo '{nombre_eq}' agregado a la flota."
                st.rerun()