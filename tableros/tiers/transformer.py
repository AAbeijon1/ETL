import pandas as pd
import numpy as np

def transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transformación para el tablero 'tiers'.
    Clasifica las motos en 5 Tiers basados en Cilindrada, Marca y Tipo de Moto.
    """
    if df is None or df.empty:
        return df

    # 1. Asegurar que CILINDRADA sea numérico para la lógica
    # El formato observado es "125" (string), pero puede haber "125 cc"
    if 'CILINDRADA' in df.columns:
        df['cil_numeric'] = pd.to_numeric(df['CILINDRADA'].astype(str).str.replace(' cc', '', case=False).str.strip(), errors='coerce').fillna(0)
    else:
        df['cil_numeric'] = 0

    # 2. Listas de referencia para lógica Premium
    premium_brands = [
        'KTM', 'HUSQVARNA', 'BMW', 'DUCATI', 'TRIUMPH', 'HARLEY DAVIDSON', 
        'KAWASAKI', 'MV AGUSTA', 'INDIAN', 'BENELLI', 'APRILIA', 'MOTO GUZZI'
    ]
    
    # 3. Definir la función de clasificación por fila
    def classify_tier(row):
        cil = row['cil_numeric']
        marca = str(row.get('MARCA', '')).upper()
        tipo = str(row.get('TIPODEMOTO', '')).upper()
        
        # Super Premium (> 800 cc)
        if cil >= 800:
            return '5. SUPER PREMIUM'
        
        # High / Premium (290 - 500 cc y 500 - 800 cc)
        if cil >= 290:
            # Rango 290-500 cc con enfoque especial
            if cil <= 500:
                is_premium_brand = any(pb in marca for pb in premium_brands)
                is_off_road = any(x in tipo for x in ['OFF-ROAD', 'CUATRICICLO', 'ATV'])
                
                if is_premium_brand or is_off_road:
                    return '4. PREMIUM'
                else:
                    return '3. HIGH'
            else:
                # 500 - 800 cc (Asumimos High o Premium según marca)
                if any(pb in marca for pb in premium_brands):
                    return '4. PREMIUM'
                return '3. HIGH'
        
        # Mid-Level (130 - 290 cc)
        if cil >= 130:
            return '2. MID-LEVEL'
        
        # Entry (< 130 cc)
        if cil > 0:
            return '1. ENTRY'
            
        return 'N/A'

    # 4. Aplicar clasificación
    df['tiers'] = df.apply(classify_tier, axis=1)
    
    # Limpieza: eliminar columna auxiliar
    if 'cil_numeric' in df.columns:
        df = df.drop(columns=['cil_numeric'])
        
    return df
