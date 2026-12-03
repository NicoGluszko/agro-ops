import io
import pandas as pd
from fpdf import FPDF


def _limpiar_texto_pdf(texto: object) -> str:
    """Evita errores de codificación en PDF si el usuario carga emojis o símbolos raros."""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def generar_excel_operaciones(df_flota: pd.DataFrame, df_ordenes: pd.DataFrame) -> bytes:
    """Genera un Excel multipestaña en memoria con autoajuste de ancho de columnas."""
    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_flota.to_excel(writer, sheet_name="Resumen Flota", index=False)
        df_ordenes.to_excel(writer, sheet_name="Historial Ordenes", index=False)

        # Autoajuste prolijo de columnas para que no aparezcan cortadas (###) al abrir Excel
        for hoja in writer.sheets.values():
            ...

        # Autoajuste prolijo de columnas para que no aparezcan cortadas (###) al abrir Excel
        for hoja in writer.sheets.values():
            for columna in hoja.columns:
                max_largo = max(len(str(celda.value or "")) for celda in columna)
                letra_col = columna[0].column_letter
                hoja.column_dimensions[letra_col].width = min(max_largo + 4, 42)

    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_orden(orden: pd.Series) -> bytes:
    """Genera una Orden de Trabajo y Auditoría Climática en PDF lista para entregar al cliente."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # --- ENCABEZADO ---
    pdf.set_fill_color(27, 67, 50)  # Verde oscuro corporativo
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        0,
        14,
        _limpiar_texto_pdf(f"  AGROOPS - ORDEN DE TRABAJO #{int(orden['id'])}"),
        fill=True,
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Helvetica", "", 10)
    pdf.ln(3)
    pdf.cell(
        0,
        6,
        _limpiar_texto_pdf(f"Fecha de labor: {orden['fecha']}   |   Estado climatico: {orden['estado_clima']}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    # --- BLOQUE 1: IDENTIFICACIÓN ---
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_fill_color(235, 240, 238)
    pdf.cell(0, 8, " 1. Identificacion del Lote y Equipo", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 11)
    datos_id = [
        ("Cliente / Establecimiento:", orden["cliente"]),
        ("Lote:", orden["nombre_lote"]),
        ("Equipo utilizado:", f"{orden['equipo']} ({orden['tipo_equipo']})"),
    ]
    for etiqueta, valor in datos_id:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(58, 7, _limpiar_texto_pdf(etiqueta))
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, _limpiar_texto_pdf(valor), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)

    # --- BLOQUE 2: PARÁMETROS OPERATIVOS Y COSTOS ---
    ha = float(orden["hectareas_aplicadas"])
    hs = float(orden["horas_motor"])
    lt = float(orden["litros_gasoil"])
    usd = float(orden["costo_insumo_usd"])

    ha_h = round(ha / hs, 2) if hs > 0 else 0.0
    lt_ha = round(lt / ha, 2) if ha > 0 else 0.0
    usd_ha = round(usd / ha, 2) if ha > 0 else 0.0

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, " 2. Resumen Operativo y de Costos", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    filas_op = [
        ("Superficie aplicada:", f"{ha:.1f} ha", "Rendimiento efectivo:", f"{ha_h:.2f} ha/h"),
        ("Horas de motor:", f"{hs:.1f} hs", "Consumo especifico:", f"{lt_ha:.2f} L/ha"),
        ("Gasoil consumido:", f"{lt:.1f} L", "Costo por hectarea:", f"USD {usd_ha:.2f} /ha"),
        ("Inversion insumos:", f"USD {usd:,.2f}", "", ""),
    ]
    for e1, v1, e2, v2 in filas_op:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(45, 7, _limpiar_texto_pdf(e1))
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(45, 7, _limpiar_texto_pdf(v1))
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(45, 7, _limpiar_texto_pdf(e2))
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, _limpiar_texto_pdf(v2), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)

    # --- BLOQUE 3: AUDITORÍA CLIMÁTICA ---
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, " 3. Auditoria de Ventana Climatica (Open-Meteo)", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    filas_clima = [
        ("Temperatura:", f"{orden['temp_c']} C", "Viento:", f"{orden['viento_kmh']} km/h"),
        ("Humedad relativa:", f"{orden['humedad_rel']} %", "Delta T (Stull):", f"{orden['delta_t']} C"),
    ]
    for e1, v1, e2, v2 in filas_clima:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(45, 7, _limpiar_texto_pdf(e1))
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(45, 7, _limpiar_texto_pdf(v1))
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(45, 7, _limpiar_texto_pdf(e2))
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, _limpiar_texto_pdf(v2), new_x="LMARGIN", new_y="NEXT")

    # Semáforo visual según estado climático
    estado = str(orden["estado_clima"])
    if estado == "Alerta":
        pdf.set_text_color(180, 30, 30)
        aviso = "DICTAMEN: ALERTA - Aplicacion fuera de parametros seguros de deriva/evaporacion."
    elif estado == "Precaución":
        pdf.set_text_color(180, 110, 0)
        aviso = "DICTAMEN: PRECAUCION - Condiciones marginales, extremar control de deriva."
    else:
        pdf.set_text_color(27, 110, 50)
        aviso = "DICTAMEN: OPTIMA - Condiciones dentro de ventana segura de aplicacion."

    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 10)
    pdf.multi_cell(0, 6, _limpiar_texto_pdf(aviso))
    pdf.set_text_color(40, 40, 40)
    pdf.ln(4)

    # --- BLOQUE 4: OBSERVACIONES Y CALDO ---
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, " 4. Observaciones / Caldo Aplicado", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 10)
    obs = orden["observaciones"] if orden["observaciones"] else "Sin observaciones registradas."
    pdf.multi_cell(0, 6, _limpiar_texto_pdf(obs))

    # --- FIRMAS AL PIE ---
    pdf.ln(22)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(90, 6, "_____________________________________", align="C")
    pdf.cell(90, 6, "_____________________________________", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(90, 6, "Firma Operario / Prestador", align="C")
    pdf.cell(90, 6, "Firma Cliente / Ingeniero Agronomo", align="C", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())