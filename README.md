# Ecosistema ETL - Business Intelligence

Sistema de extracción, transformación y carga (ETL) para centralizar datos de SAP HANA, Google Sheets y Siomaa API en PostgreSQL.

## 📚 Documentación

Documentación completa en la **[Wiki del proyecto](https://github.com/AAbeijon1/ETL/wiki)**:

- [Arquitectura](https://github.com/AAbeijon1/ETL/wiki/Arquitectura) · [Pipelines](https://github.com/AAbeijon1/ETL/wiki/Pipelines) · [Tableros](https://github.com/AAbeijon1/ETL/wiki/Tableros)
- [Skills y Competencias](https://github.com/AAbeijon1/ETL/wiki/Skills-y-Competencias) · [Ahorro de Tiempo y Procesos](https://github.com/AAbeijon1/ETL/wiki/Ahorro-de-Tiempo)
- [Operación y Monitoreo](https://github.com/AAbeijon1/ETL/wiki/Operacion-y-Monitoreo) · [Validación](https://github.com/AAbeijon1/ETL/wiki/Validacion) · [Riesgos y Roadmap](https://github.com/AAbeijon1/ETL/wiki/Riesgos-y-Roadmap)

![Arquitectura del ecosistema ETL](https://raw.githubusercontent.com/wiki/AAbeijon1/ETL/images/arquitectura-ecosistema.png)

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
