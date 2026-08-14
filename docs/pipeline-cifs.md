# Pipeline: CIFS Export (SAP → TXT en Share de Red)

## 1. Propósito y Origen de Datos
Extrae datos de SAP HANA desde el Query Manager (`OUQR`) y los exporta como archivos de texto plano (pipe-delimited TXT) a unidades de red CIFS/Samba. Es el pipeline utilizado por el tablero **Javi** para distribuir información de VINES a sistemas externos.

## 2. Variables de Entorno Requeridas
- **Archivo:** `conf/cifs.env`
- **Variables:**
  - `CIFS_USER`: Usuario de autenticación para montaje CIFS
  - `CIFS_PASSWORD`: Contraseña de autenticación CIFS
  - `SAP_ADDRESS`: IP o hostname del servidor SAP HANA
  - `SAP_PORT`: Puerto de conexión (ej: 30015)
  - `SAP_USER`: Usuario de autenticación SAP
  - `SAP_PASSWORD`: Contraseña de autenticación SAP

## 3. Lógica de Negocio y Procesamiento

### 3.1 Configuración en config.json
```json
{
  "cifs_queries": [
    {
      "query": "Nombre Query SAP",
      "table_name": "tabla_destino",
      "cifs_share": "//10.1.1.226/share",
      "cifs_mount": "/mnt/punto_montaje",
      "output_file": "archivo.txt",
      "columns": ["Col1", "Col2", "Col3"],
      "separator": "|",
      "incremental": {"lookback_days": 2, "date_column": "DocDate"}
    }
  ]
}
```

### 3.2 Flujo de Ejecución
1. **Montaje CIFS:** Monta el share de red con credenciales de `conf/cifs.env`
2. **Conexión SAP:** Obtiene el SQL de la query desde el Query Manager
3. **Reemplazo de Parámetros:** Sustituye `[%0]`/`[%1]` por fechas
4. **Multi-Empresa:** Ejecuta contra LES, RUTA6, MELL, MMSA (como el resto del sistema)
5. **Transformación:** Global (CompanyDB + fechas) + local por tablero
6. **Exportación TXT:** Selecciona solo las columnas configuradas y exporta con separador pipe (`|`), sin header ni quoting
7. **Desmontaje CIFS:** Limpia el montaje

### 3.3 Formato de Salida
```
DistNumber|MODELO|U_N_MOTOR
8ELK1200ASB068849|MBP-SC150RE|JN1P57MJ*250400889*
8ELM12110RB041177|DLX 110 DELUXE RB|152FMH*1P011198*
```

## 4. Modalidades
- **Full:** Exporta todos los datos históricos (desde 2021-06-01)
- **Incremental:** Limita la extracción a `lookback_days` (reduce volumen)

## 5. Funciones Clave
| Función | Ubicación | Propósito |
|---------|-----------|-----------|
| `process_cifs_tablero()` | `lib/etl_cifs.py:90-170` | Pipeline principal por tablero |
| `_mount_cifs()` | `lib/etl_cifs.py:31-44` | Montaje de share de red |
| `_export_to_txt()` | `lib/etl_cifs.py:56-69` | Exportación a TXT pipe-delimited |
| `_umount_cifs()` | `lib/etl_cifs.py:46-54` | Desmontaje de share |

## 6. Lock
- **Archivo:** `.locks/etl_cifs.lock`
- **Expiración:** 15 minutos
- **Mecanismo:** PID + timestamp ISO, mismo sistema que el resto de pipelines
