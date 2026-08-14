-- ============================================================================
-- Query SAP: Auditoría de Stock - CABA
-- Para: Tablero contables
-- ============================================================================
-- Guardar en Query Manager como: "Auditoria Stock - CABA"
-- Los parámetros [%0] y [%1] serán reemplazados automáticamente por el sistema:
--   [%0] = fecha desde (ej: '20260429')
--   [%1] = fecha hasta (ej: '20260430')
-- ============================================================================

SELECT 
    T0."ItemCode" AS "Número de artículo",
    T0."Dscription" AS "Descripción", 
    T0."TaxDate" AS "Fecha del sistema",
    T0."DocDate" AS "Fecha de contabilización",
    T0."BASE_REF" AS "Documento",
    T0."Warehouse" AS "Almacén",
    T0."InQty" - T0."OutQty" AS "Cantidad",
    T0."Price" AS "Costos",
    T0."TransValue" AS "Valor trans."
FROM "OINM" T0
WHERE T0."DocDate" BETWEEN '[%0]' AND '[%1]'
  AND T0."Warehouse" IN ('01', '79', '1', '999')
  AND (T0."InQty" <> 0 OR T0."OutQty" <> 0)
ORDER BY T0."DocDate", T0."ItemCode"