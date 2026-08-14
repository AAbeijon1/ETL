import os
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Cargar variables de entorno de PostgreSQL
load_dotenv('conf/postgre.env')

def get_pg_engine(db_name: str):
    """
    Crea un motor de SQLAlchemy para una base de datos específica.
    El nombre de la base de datos se corresponde con el nombre de la carpeta en 'tableros/'.
    """
    user = os.getenv('POSTGRE_USER')
    password = os.getenv('POSTGRE_PASSWORD')
    host = os.getenv('POSTGRE_ADDRESS')
    port = os.getenv('POSTGRE_PORT', '5432')
    
    # URL de conexión: postgresql+psycopg2://user:password@host:port/dbname
    connection_url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db_name}"
    
    try:
        engine = create_engine(connection_url)
        return engine
    except Exception as e:
        print(f"[ERROR] No se pudo crear el motor para la base {db_name}: {e}")
        return None
