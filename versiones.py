"""Muestra las versiones instaladas de las librerías del proyecto (para el README). Uso: python3 versiones.py"""
import sys
from importlib.metadata import PackageNotFoundError, version

print("Python", sys.version.split()[0])
for paquete in ("streamlit", "pandas", "pytest"):
    try:
        print(f"{paquete}=={version(paquete)}")
    except PackageNotFoundError:
        print(f"{paquete}: no instalado")
