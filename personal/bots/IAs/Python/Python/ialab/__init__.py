"""
ialab - capa de compatibilidad y utilidades para IA Lab (Windows).

Este módulo utiliza internamente las funciones normales de Python/Windows.
Las IAs importan ialab en lugar de importar os.
"""

import builtins
import json
import os as _os
import sys
from pathlib import Path

# Compatibilidad con el uso habitual de os y os.path.
path = _os.path
name = _os.name
sep = _os.sep
altsep = _os.altsep
linesep = _os.linesep
environ = _os.environ

abspath = _os.path.abspath
basename = _os.path.basename
dirname = _os.path.dirname
exists = _os.path.exists
isfile = _os.path.isfile
isdir = _os.path.isdir
join = _os.path.join
split = _os.path.split
splitext = _os.path.splitext
getsize = _os.path.getsize

getcwd = _os.getcwd
chdir = _os.chdir
listdir = _os.listdir
makedirs = _os.makedirs
mkdir = _os.mkdir
remove = _os.remove
unlink = _os.unlink
rmdir = _os.rmdir
rename = _os.rename
replace = _os.replace
walk = _os.walk
getenv = _os.getenv
system = _os.system
cpu_count = _os.cpu_count
urandom = _os.urandom

def get_platform():
    """Devuelve el nombre de la plataforma donde se ejecuta IA Lab."""
    return "Windows"

def get_app_directory():
    """
    Devuelve la carpeta principal de IA Lab.
    Estructura esperada: IA Lab/Python/ialab/__init__.py
    """
    return str(Path(__file__).resolve().parents[2])

def get_ai_directory():
    """Devuelve la carpeta del script Python que se está ejecutando."""
    script = sys.argv[0] if sys.argv and sys.argv[0] else ""
    if script:
        return str(Path(script).resolve().parent)
    return getcwd()

def get_python_directory():
    """Devuelve la carpeta Python compartida de IA Lab."""
    return str(Path(__file__).resolve().parents[1])

def get_ai_data_directory():
    """Devuelve/crea la carpeta datos dentro de la IA actual."""
    folder = Path(get_ai_directory()) / "datos"
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder)

def save_brain(data, filename="cerebro.json", directory=None):
    """Guarda el cerebro/datos como JSON. Devuelve la ruta guardada."""
    folder = Path(directory) if directory else Path(get_ai_directory())
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    with target.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    return str(target)

def load_brain(filename="cerebro.json", directory=None, default=None):
    """Carga un JSON. Si no existe, devuelve default."""
    folder = Path(directory) if directory else Path(get_ai_directory())
    target = folder / filename
    if not target.is_file():
        return default
    with target.open("r", encoding="utf-8") as file:
        return json.load(file)

def open_file(file, mode="r", *args, **kwargs):
    """Abre un archivo; por defecto usa UTF-8 para texto."""
    if "b" not in mode:
        kwargs.setdefault("encoding", "utf-8")
    return builtins.open(file, mode, *args, **kwargs)

# Alias explícito para que las IAs puedan usar ialab.open_file(...).
