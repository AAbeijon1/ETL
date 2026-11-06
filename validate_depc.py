import os
import sys
sys.path.insert(0, '/srv/etl')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'etl.settings')

from main_validador import process_tablero

print("=== Validando DEPC en CONTABLES ===")
contables_validations, contables_diffs, contables_not_validated = process_tablero("contables", source_filter="depc")

print(f"\nContables DEPC - Validaciones: {contables_validations}")
print(f"Contables DEPC - Discrepancias: {contables_diffs}")
print(f"Contables DEPC - No validadas: {contables_not_validated}")

print("\n=== Validando DEPC en CARROS ===")
carros_validations, carros_diffs, carros_not_validated = process_tablero("carros", source_filter="depc")

print(f"\nCarros DEPC - Validaciones: {carros_validations}")
print(f"Carros DEPC - Discrepancias: {carros_diffs}")
print(f"Carros DEPC - No validadas: {carros_not_validated}")

print("\n=== RESUMEN DE VALIDACIÓN DE DEPC ===")
total_validations = contables_validations + carros_validations
total_diffs = contables_diffs + carros_diffs
total_not_validated = contables_not_validated + carros_not_validated

print(f"Total Validaciones: {total_validations}")
print(f"Total Discrepancias: {total_diffs}")
print(f"Total No Validadas: {total_not_validated}")

if total_diffs == 0:
    print("✓ DEPC validation exitosa - sin discrepancias encontradas")
else:
    print(f"✗ DEPC validation fallida - {total_diffs} discrepancia(s) encontrada(s)")
