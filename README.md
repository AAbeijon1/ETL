# Ecosistema ETL - Business Intelligence

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)

Plataforma ETL/BI que centraliza datos operativos y contables de **4 empresas** y **7 fuentes** (SAP HANA, SQL Server, Google Workspace, APIs REST y SQLite) en PostgreSQL. Orquesta **70 tareas programadas** y ~**2.100 ejecuciones diarias** que alimentan **36 tableros** de ventas, compras, stock, finanzas y logística. El diseño prioriza cargas incrementales, atomicidad y observabilidad para que los datos lleguen completos y a tiempo.

## Impacto de negocio

- **Una sola fuente de verdad para 4 empresas:** consolidación de SAP HANA, SQL Server, Google Workspace, APIs REST y SQLite en PostgreSQL.
- **36 tableros y ~2.100 ejecuciones diarias:** 70 tareas programadas con prioridades, locks y ventanas de ejecución.
- **Cargas incrementales de contabilidad en ~24 segundos** (antes: varios minutos) usando `COPY`, swaps atómicos y scheduling con locks.
- **Calidad operativa:** validación contra origen con tolerancia < 0,01 %, chequeo de frescura por tabla y recargas atómicas sin ventanas de tabla vacía.

## 📚 Documentación

Documentación completa en la **[Wiki del proyecto](https://github.com/AAbeijon1/ETL/wiki)**:

- [Arquitectura](https://github.com/AAbeijon1/ETL/wiki/Arquitectura) · [Pipelines](https://github.com/AAbeijon1/ETL/wiki/Pipelines) · [Tableros](https://github.com/AAbeijon1/ETL/wiki/Tableros)
- [Skills y Competencias](https://github.com/AAbeijon1/ETL/wiki/Skills-y-Competencias) · [Ahorro de Tiempo y Procesos](https://github.com/AAbeijon1/ETL/wiki/Ahorro-de-Tiempo)
- [Operación y Monitoreo](https://github.com/AAbeijon1/ETL/wiki/Operacion-y-Monitoreo) · [Validación](https://github.com/AAbeijon1/ETL/wiki/Validacion) · [Riesgos y Roadmap](https://github.com/AAbeijon1/ETL/wiki/Riesgos-y-Roadmap)

![Arquitectura del ecosistema ETL](https://raw.githubusercontent.com/wiki/AAbeijon1/ETL/images/arquitectura-ecosistema.png)

## 🏗️ Arquitectura

```mermaid
flowchart LR
    SAP["SAP HANA"] --> ETL["Python ETL + Scheduler"]
    SQL["SQL Server"] --> ETL
    GWS["Google Sheets / Drive"] --> ETL
    API["Siomaa / REST APIs"] --> ETL
    SQLITE["SQLite"] --> ETL
    ETL --> PG[("PostgreSQL")]
    PG --> BI["Metabase · 36 tableros"]
    ETL --> QA["Validación · Frescura · Locks"]
```

## 🚀 Inicio Rápido

```bash
# Ejecutar todo el sistema
python main.py

# Ejecutar solo SAP
python main.py sap

# Ejecutar un tablero específico
python main.py ventas

# Validar integridad de datos
python main_validador.py ventas
```

## 📂 Estructura del Proyecto

- `main.py`: Entry point trivial.
- `lib/`: Módulos core del ETL (extracción, carga, transformación).
- `tableros/`: Configuración individual de cada dashboard (JSON + lógica custom).
- `conf/`: Credenciales y variables de entorno (.env).
- `cache/`: Almacenamiento temporal para Excels y metadatos.

## 🤖 Información para Agentes de IA

Para una explicación detallada de la arquitectura, reglas de negocio y convenciones, consulta:
👉 **[AGENTS.md](./AGENTS.md)**

Para ver los diagramas de flujo y esquemas de pipeline:
👉 **[diagramas.md](./diagramas.md)**

## 🛠️ Tecnologías
- **Lenguaje**: Python 3.x
- **Bases de Datos**: SAP HANA (hdbcli), PostgreSQL (SQLAlchemy)
- **APIs**: Google Sheets/Drive, Siomaa REST API
- **Lógica**: Pandas (DataFrames), StringIO (Bulk Load)

---

## 📄 Licencia

MIT © 2026 Alejandro Abeijón. Ver [`LICENSE`](./LICENSE).
