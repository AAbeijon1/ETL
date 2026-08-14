# Tablero: Bicicletas

## 1. Definición del Tablero
Propósito: Reportes de stock, costos y facturación para la línea de bicicletas. Ubicación: `tableros/bicicletas/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| Ultimo Costo/Precios Bicicletas | `ultimo_costo_precios_bicicletas` | SAP OUQR |
| B2B: Stock Comprometido - Cantidades en Ofertas | `b2b_stock_comprometido_cantidades_en_ofertas` | SAP OUQR |
| Informe de Facturación - UN Bicicletas | `informe_de_facturaci_n_un_bicicletas` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py bicicletas sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- **Informe de Facturación - UN Bicicletas** tiene `incremental` (lookback: 2 días)
- Resto de queries: full load
- Tabla sincronizada antes de cargar