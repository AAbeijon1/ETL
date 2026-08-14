# Tablero: Vendedores

## 1. Definición del Tablero
Propósito: Reportes de ventas, ofertas y facturación por vendedor. Ubicación: `tableros/vendedores/config.json`.

## 2. Queries e Ingesta
| Query | Tabla Destino | Origen |
|-------|---------------|--------|
| QY Informe de Ventas - Vendedores C/Pend | `qy_informe_de_ventas_vendedores_c_pend` | SAP OUQR |
| Qy Contador de Ofertas Abiertas por Vendedor | `qy_contador_de_ofertas_abiertas_por_vendedor` | SAP OUQR |
| Qy Facturación (Vendedores) | `qy_facturaci_n_vendedores` | SAP OUQR |
| Qy Ofertas de Venta Abiertas | `qy_ofertas_de_venta_abiertas` | SAP OUQR |
| Qy Asignaciones (OV + Ofertas) | `qy_asignaciones_ov_ofertas` | SAP OUQR |

## 3. Dependencias
- **Pipeline requerido:** SAP (`python main.py vendedores sap`)
- **Empresas SAP:** Todas (LESA, RUTA6, MELL, MMSA)

## 4. Características
- Full load (sin incremental)
- Tabla sincronizada antes de cargar