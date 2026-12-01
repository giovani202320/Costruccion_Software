"""
Herramientas pequeñas, documentadas y confinadas a un sandbox (Paso 5).

Cada ruta se valida contra `self.raiz` para impedir accesos fuera del repositorio.
Los errores controlados se devuelven como observaciones textuales para que el agente
pueda corregirse en el siguiente paso del bucle ReAct.
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys


class Herramientas:
    """Conjunto acotado de herramientas reales sobre el repositorio dentro de un sandbox."""

    def __init__(self, raiz: str | pathlib.Path) -> None:
        self.raiz = pathlib.Path(raiz).resolve()

    def _ruta(self, ruta: str) -> pathlib.Path:
        candidata = (self.raiz / ruta).resolve()
        if self.raiz not in candidata.parents and candidata != self.raiz:
            raise PermissionError(f"Ruta fuera del sandbox: {ruta}")
        return candidata

    def catalogo(self) -> dict[str, str]:
        """Describe cada herramienta, sus parámetros y el formato de retorno."""
        return {
            "listar_archivos": "listar_archivos(subruta='.') -> lista rutas relativas de archivos en el directorio.",
            "leer_archivo": "leer_archivo(ruta) -> devuelve el contenido UTF-8 de un archivo dentro del sandbox.",
            "buscar": "buscar(patron, subruta='src') -> busca texto en archivos .py y devuelve 'ruta:linea: texto'.",
            "editar_archivo": "editar_archivo(ruta, antes, despues) -> reemplaza el fragmento 'antes' si aparece exactamente 1 vez.",
            "ejecutar_pruebas": "ejecutar_pruebas(objetivo='tests') -> ejecuta pytest sobre la ruta indicada y devuelve resumen.",
            "ver_cambios": "ver_cambios(ruta='src') -> devuelve el diff unificado de git sobre la ruta indicada.",
            "ejecutar_comando": "ejecutar_comando(comando) -> ejecuta un comando autorizado por la lista blanca de la política.",
        }

    def listar_archivos(self, subruta: str = ".") -> str:
        base = self._ruta(subruta)
        if not base.exists():
            return f"ERROR: no existe la ruta {subruta}"
        encontrados: list[str] = []
        for p in sorted(base.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts:
                encontrados.append(p.relative_to(self.raiz).as_posix())
        return "\n".join(encontrados[:60]) if encontrados else "(sin archivos)"

    def leer_archivo(self, ruta: str) -> str:
        p = self._ruta(ruta)
        if not p.is_file():
            return f"ERROR: archivo no encontrado: {ruta}"
        return p.read_text(encoding="utf-8")

    def buscar(self, patron: str, subruta: str = "src") -> str:
        base = self._ruta(subruta)
        if not base.exists():
            return f"ERROR: no existe la ruta {subruta}"
        coincidencias: list[str] = []
        for p in sorted(base.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            for num, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
                if patron in linea:
                    rel = p.relative_to(self.raiz).as_posix()
                    coincidencias.append(f"{rel}:{num}: {linea.strip()}")
        if not coincidencias:
            return f"Sin coincidencias para {patron!r} en {subruta}"
        return f"{len(coincidencias)} coincidencia(s):\n" + "\n".join(coincidencias[:30])

    def editar_archivo(self, ruta: str, antes: str, despues: str) -> str:
        p = self._ruta(ruta)
        if not p.is_file():
            return f"ERROR: archivo no encontrado: {ruta}"
        texto = p.read_text(encoding="utf-8")
        apariciones = texto.count(antes)
        if apariciones != 1:
            return (
                f"ERROR: el fragmento aparece {apariciones} veces; "
                "debe aparecer exactamente 1"
            )
        p.write_text(texto.replace(antes, despues, 1), encoding="utf-8")
        return f"OK: {ruta} modificado"

    def ejecutar_pruebas(self, objetivo: str = "tests") -> str:
        self._ruta(objetivo)
        env = os.environ.copy()
        env["PYTHONPATH"] = f"src{os.pathsep}."
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", objetivo],
            cwd=str(self.raiz),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        salida = (proc.stdout + "\n" + proc.stderr).strip()
        return salida[-1200:] if salida else f"(exit code {proc.returncode})"

    def ver_cambios(self, ruta: str = "src") -> str:
        self._ruta(ruta)
        proc = subprocess.run(
            ["git", "diff", "--", ruta],
            cwd=str(self.raiz),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        diff = proc.stdout.strip()
        return diff if diff else "(sin cambios en git diff)"

    def ejecutar_comando(self, comando: str) -> str:
        env = os.environ.copy()
        env["PYTHONPATH"] = f"src{os.pathsep}."
        partes = comando.strip().split()
        if partes and partes[0] == "python":
            partes[0] = sys.executable
        proc = subprocess.run(
            partes,
            cwd=str(self.raiz),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        salida = (proc.stdout + "\n" + proc.stderr).strip()
        return salida[-1200:] if salida else f"(exit code {proc.returncode})"
