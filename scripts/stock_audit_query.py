#!/usr/bin/env python3
"""
Query definitiva para Informe de Auditoría de Stock.
Basado en los nombres reales de columnas de OINM.
"""

STOCK_AUDIT_QUERY = """
SELECT 
    T0."ItemCode" AS "Número de artículo",
    T0."Dscription" AS "Descripción",
    T0."TaxDate" AS "Fecha del sistema",
    T0."DocDate" AS "Fecha de contabilización",
    T0."BASE_REF" AS "Documento",
    T0."Warehouse" AS "Almacén",
    CASE 
        WHEN T0."InQty" > 0 THEN T0."InQty" 
        ELSE 0 
    END AS "Entrada",
    CASE 
        WHEN T0."OutQty" > 0 THEN T0."OutQty" 
        ELSE 0 
    END AS "Salida",
    T0."Price" AS "Costos",
    T0."TransValue" AS "Valor trans.",
    0 AS "Cantidad acumulada",
    T1."AvgPrice" AS "Costo de artículo actual"
FROM "OINM" T0
LEFT JOIN "OITW" T1 ON T0."ItemCode" = T1."ItemCode" 
                   AND T0."Warehouse" = T1."WhsCode"
WHERE T0."DocDate" BETWEEN '[%0]' AND '[%1]'
  AND T0."Warehouse" IN ('01', '500', '67', '999')
  AND (T0."InQty" <> 0 OR T0."OutQty" <> 0)
"""

# Test rápido
if __name__ == "__main__":
    import os
    from hdbcli import dbapi
    from dotenv import load_dotenv
    
    load_dotenv('conf/sap.env')
    
    conn = dbapi.connect(
        address=os.getenv('SAP_ADDRESS'),
        port=int(os.getenv('SAP_PORT')),
        user=os.getenv('SAP_USER'),
        password=os.getenv('SAP_PASSWORD')
    )
    cursor = conn.cursor()
    cursor.execute("SET SCHEMA LESA")
    
    query = STOCK_AUDIT_QUERY.replace("[%0]", "20260429").replace("[%1]", "20260430")
    
    cursor.execute(query)
    rows = cursor.fetchall()
    print(f"Encontrados {len(rows)} registros")
    for row in rows[:5]:
        print(row)
    
    conn.close()