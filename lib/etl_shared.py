import re
import importlib.util
import os

EMPRESAS = ["LESA", "RUTA6", "MELL", "MMSA"]
TABLEROS_DIR = "tableros"


def clean_name(name, preserve_case=False, keep_underscores=False):
    if not name:
        return None
    import unicodedata
    # Normalize unicode accented characters to their base form
    cleaned = unicodedata.normalize('NFD', name)
    cleaned = ''.join(c for c in cleaned if unicodedata.category(c) != 'Mn')
    
    if keep_underscores:
        # For SAP queries: convert spaces/special chars to underscores, then lowercase
        cleaned = re.sub(r'[^a-zA-Z0-9]', '_', cleaned)
        cleaned = re.sub(r'_+', '_', cleaned)
        cleaned = cleaned.strip('_')
    else:
        # For Sheets: simply remove non-alphanumeric chars
        cleaned = re.sub(r'[^a-zA-Z0-9]', '', cleaned)
    
    if not cleaned:
        import hashlib
        h = hashlib.md5(name.encode()).hexdigest()[:6]
        cleaned = f"tbl_{h}"
        
    if cleaned and cleaned[0].isdigit():
        cleaned = 'v' + cleaned
    
    return cleaned[:63] if preserve_case else cleaned[:63].lower()


def _format_elapsed(seconds):
    if seconds >= 60:
        return f"{int(seconds // 60)}m {int(seconds % 60)}s"
    return f"{seconds:.1f}s"


def load_local_transformer_module(tablero_name):
    transformer_file = os.path.join(TABLEROS_DIR, tablero_name, "transformer.py")
    if os.path.exists(transformer_file):
        spec = importlib.util.spec_from_file_location("local_transformer", transformer_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    return None


def load_local_transformer(tablero_name):
    module = load_local_transformer_module(tablero_name)
    if module and hasattr(module, 'transform'):
        return module.transform
    return None
