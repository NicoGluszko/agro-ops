# 🚜 AgroOps — Sistema de Gestión y Auditoría de Aplicaciones Agrícolas

Aplicación web orientada a contratistas agrícolas, prestadores de servicios con drones y productores para centralizar órdenes de aplicación, auditar la ventana climática en tiempo real (Delta T) y emitir documentación operativa en PDF y Excel en segundos.

🔗 **Demo en producción:** [Abrir AgroOps en Streamlit Cloud]([https://agro-ops.streamlit.app/])  
🔐 **Acceso demo:** Usuario `admin` | Contraseña `agro2026`

<img width="1902" height="1073" alt="Captura de pantalla 2026-12-07 115901" src="https://github.com/user-attachments/assets/d6487824-960d-4859-babf-cc893cc98586" />

<img width="985" height="953" alt="image" src="https://github.com/user-attachments/assets/4641f56e-b1e7-429e-8eda-25bdeb5b7e72" />


---

## 🎯 Problema de negocio que resuelve

En la operación diaria a campo, el registro de pulverizaciones suele quedar disperso en planillas sueltas, mensajes de WhatsApp y remitos en papel. Eso genera tres pérdidas concretas:

* **Falta de trazabilidad climática:** imposibilidad de demostrar bajo qué condiciones de viento y Delta T se realizó una labor ante reclamos por deriva o fallas de control.
* **Métricas distorsionadas:** promedios simples en Excel que ocultan el consumo real de combustible y el costo efectivo por hectárea cuando se mezclan lotes chicos y grandes.
* **Horas administrativas perdidas:** armado manual de órdenes de trabajo y reportes mensuales para clientes.

**AgroOps** unifica carga operativa, auditoría meteorológica y generación automática de reportes sobre una base de datos relacional en la nube.

---

## ⚙️ Funcionalidades principales

* **Control de acceso por sesión:** pantalla de autenticación con credenciales gestionadas mediante variables de entorno y *Secrets* en la nube.
* **Tablero gerencial con KPIs ponderados:** superficie aplicada, inversión en insumos, costo ponderado (USD/ha) y conteo de labores en alerta climática.
* **Rendimiento comparativo por flota:** métricas agregadas directamente en PostgreSQL (`ha/h`, `L/ha`, `USD/ha`) diferenciando drones agrícolas (0 L de gasoil directo) de equipos autopropulsados.
* **Ventana climática en vivo (Open-Meteo):** consulta automática por latitud/longitud del lote con cálculo psicrométrico del **Delta T (Ecuación de Stull)** y semáforo operativo (*Óptima*, *Precaución*, *Alerta*).
* **CRUD completo con protección de auditoría:** alta de clientes, lotes, equipos y órdenes; corrección de datos operativos preservando el clima registrado originalmente; y borrado con doble confirmación.
* **Reportes corporativos en memoria (`BytesIO`):**
  * **Orden de Trabajo en PDF (`fpdf2`):** membrete, resumen de rendimiento y costos, dictamen climático por color y espacio de firmas.
  * **Reporte Gerencial en Excel (`openpyxl`):** archivo multipestaña (`Resumen Flota` + `Historial Ordenes`) con autoajuste automático de columnas.

---

## 🏗️ Arquitectura y decisiones técnicas

| Capa | Tecnología | Decisión de diseño |
| :--- | :--- | :--- |
| **Frontend / App** | Python + Streamlit | Estado de sesión (`st.session_state`), mensajes flash persistentes y caché de clima por 10 min (`@st.cache_data(ttl=600)`). |
| **Base de datos** | PostgreSQL (Supabase) + SQLAlchemy (`psycopg3`) | Pool persistente (`pool_pre_ping=True`), integridad referencial (`FOREIGN KEY`) y validaciones en servidor (`CHECK`). |
| **Analítica SQL** | SQL nativo + Pandas | Agregaciones ponderadas en servidor (`GROUP BY` + `NULLIF` para evitar divisiones por cero) en lugar de cálculos en memoria. |
| **Clima** | Open-Meteo API + `math` | Parámetros seguros sin API key expuesta y cálculo local del punto de bulbo húmedo (Stull). |
| **Reportes** | `fpdf2` + `openpyxl` + `io.BytesIO` | Generación 100% en memoria RAM para evitar escritura en disco y colisiones entre usuarios concurrentes. |

### Estructura del repositorio

```text
agro-ops/
├── app.py              # Interfaz Streamlit, login, tablero, formularios y descargas
├── database.py         # Conexión PostgreSQL, consultas JOIN/GROUP BY y operaciones CRUD
├── clima.py            # Cliente Open-Meteo, ecuación de Stull (Delta T) y reglas de alerta
├── reportes.py         # Generador de Orden de Trabajo en PDF y Excel multipestaña en memoria
├── seed_demo.py        # Script idempotente para poblar datos realistas de demostración
├── requirements.txt    # Dependencias de producción (Linux / Streamlit Cloud)
└── .gitignore          # Exclusión de credenciales (.env), entornos virtuales y archivos temporales
```

---

## 🚀 Roadmap (v2.0)

* **Clima histórico por fecha y hora exacta:** consulta a endpoints horarios y de reanálisis histórico (ERA5) para cargas retroactivas de labores realizadas sin señal en el lote.
* **Trazabilidad del origen climático:** soporte para ingreso manual (anemómetro a campo) con etiqueta auditada en el PDF (`API En Vivo` / `API Histórica` / `Manual`).
* **Gestión multi-usuario por roles:** separación entre perfil operario (carga de campo) y perfil administrador (costos y edición).

---

## 💻 Ejecución local

1. Clonar el repositorio e instalar dependencias:
   ```bash
   git clone [https://github.com/](https://github.com/)[TU_USUARIO]/agro-ops.git
   cd agro-ops
   pip install -r requirements.txt
   ```
2. Crear un archivo `.env` en la raíz del proyecto:
   ```env
   DATABASE_URL=postgresql+psycopg://usuario:clave@host:puerto/postgres
   APP_USER=admin
   APP_PASSWORD=agro2026
   ```
3. *(Opcional)* Poblar la base con 15 órdenes de demostración:
   ```bash
   python seed_demo.py
   ```
4. Iniciar la aplicación:
   ```bash
   streamlit run app.py
   ```

---

## 👤 Autor

**Nicolás Gluszko** — Ingeniero Electromecánico | Desarrollo de Soluciones de Datos y Automatización AgTech  
[LinkedIn]([Nicolas Gluszko]) | [Email]([mailto: nicogluszko@gmail.com])
