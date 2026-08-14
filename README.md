# Ecosistema ETL - Business Intelligence

Sistema de extracción, transformación y carga (ETL) para centralizar datos de SAP HANA, Google Sheets y Siomaa API en PostgreSQL.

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
