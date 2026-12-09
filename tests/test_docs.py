"""Calidad verificable de la documentación (sin red).

(a) Los enlaces relativos de README.md, llms.txt y docs/*.md apuntan a archivos o imágenes que existen.
(b) Existen los documentos listados en docs/INDICE.md y en llms.txt.
(c) Los bloques ```mermaid tienen una sintaxis plausible (palabra clave inicial válida, comillas y corchetes balanceados).
(d) El README contiene las secciones clave.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
DOCS = sorted((RAIZ / "docs").glob("*.md")) + [RAIZ / "docs" / "archivo" / "README.md"]
ARCHIVOS = [RAIZ / "README.md", RAIZ / "llms.txt", *DOCS]

_FENCE = re.compile(r"^```.*?^```", re.S | re.M)
_ENLACE = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_MERMAID = re.compile(r"^```mermaid\n(.*?)^```", re.S | re.M)
_CLAVES_MERMAID = ("flowchart", "graph", "sequenceDiagram", "classDiagram", "stateDiagram", "stateDiagram-v2", "erDiagram")


def _sin_codigo(texto: str) -> str:
    """Quita los bloques de código cercados y el código en línea, donde un «enlace» no es un enlace."""
    return re.sub(r"`[^`\n]*`", "", _FENCE.sub("", texto))


def _enlaces(ruta: Path) -> list[tuple[bool, str, str]]:
    return [(m.group(1) == "!", m.group(2), m.group(3)) for m in _ENLACE.finditer(_sin_codigo(ruta.read_text(encoding="utf-8")))]


def _es_relativo(destino: str) -> bool:
    return not re.match(r"^[a-z][a-z0-9+.-]*:", destino, re.I) and not destino.startswith("#")


def _resolver(origen: Path, destino: str) -> Path:
    return (origen.parent / destino.split("#", 1)[0]).resolve()


def test_hay_documentos_que_revisar():
    nombres = {p.name for p in DOCS}
    for doc in ("INDICE.md", "ARQUITECTURA.md", "MODELO.md", "PRODUCTO.md", "AGENTES.md", "DESPLIEGUE.md", "REPRODUCIBILIDAD.md"):
        assert doc in nombres, f"falta docs/{doc}"
    assert (RAIZ / "llms.txt").is_file()


@pytest.mark.parametrize("ruta", ARCHIVOS, ids=lambda p: str(p.relative_to(RAIZ)))
def test_enlaces_relativos_existen(ruta: Path):
    rotos = []
    for es_imagen, texto, destino in _enlaces(ruta):
        if not _es_relativo(destino):
            continue
        objetivo = _resolver(ruta, destino)
        if not objetivo.exists():
            rotos.append(destino)
        elif es_imagen and not texto.strip():
            rotos.append(f"{destino} (imagen sin texto alternativo)")
    assert not rotos, f"{ruta.relative_to(RAIZ)}: enlaces rotos {rotos}"


@pytest.mark.parametrize("ruta", ARCHIVOS, ids=lambda p: str(p.relative_to(RAIZ)))
def test_imagenes_de_la_documentacion_salen_de_docs_img(ruta: Path):
    """Las páginas vigentes solo enlazan imágenes curadas de docs/img/, no las carpetas de proceso."""
    img = (RAIZ / "docs" / "img").resolve()
    fuera = [d for es_img, _, d in _enlaces(ruta) if es_img and _es_relativo(d) and img not in _resolver(ruta, d).parents]
    assert not fuera, f"{ruta.relative_to(RAIZ)}: imágenes fuera de docs/img: {fuera}"


def test_docs_img_solo_tiene_imagenes_usadas():
    usadas = {_resolver(r, d) for r in ARCHIVOS for es_img, _, d in _enlaces(r) if es_img and _es_relativo(d)}
    sobrantes = [p.name for p in (RAIZ / "docs" / "img").iterdir() if p.resolve() not in usadas]
    assert not sobrantes, f"imágenes sin usar en docs/img: {sobrantes}"


@pytest.mark.parametrize("indice", ["docs/INDICE.md", "llms.txt"])
def test_documentos_listados_en_los_indices_existen(indice: str):
    ruta = RAIZ / indice
    destinos = [d for _, _, d in _enlaces(ruta) if _es_relativo(d)]
    assert len(destinos) >= 8, f"{indice} lista muy pocos documentos"
    faltan = [d for d in destinos if not _resolver(ruta, d).exists()]
    assert not faltan, f"{indice}: no existen {faltan}"
    if indice == "llms.txt":
        texto = ruta.read_text(encoding="utf-8")
        assert texto.startswith("# Climanchu\n") and "\n> " in texto, "llms.txt debe empezar con el título y un resumen en cita"


def _bloques_mermaid() -> list[tuple[str, str]]:
    out = []
    for ruta in [RAIZ / "README.md", *DOCS]:
        for i, m in enumerate(_MERMAID.finditer(ruta.read_text(encoding="utf-8"))):
            out.append((f"{ruta.relative_to(RAIZ)}#{i + 1}", m.group(1)))
    return out


def test_hay_diagramas_mermaid():
    ids = [i for i, _ in _bloques_mermaid()]
    assert sum(i.startswith("README.md") for i in ids) >= 2, "el README debe tener al menos 2 diagramas"
    assert len(ids) >= 8


@pytest.mark.parametrize("ident,bloque", _bloques_mermaid(), ids=[i for i, _ in _bloques_mermaid()])
def test_mermaid_sintaxis_plausible(ident: str, bloque: str):
    lineas = [ln for ln in bloque.splitlines() if ln.strip() and not ln.strip().startswith("%%")]
    assert lineas, f"{ident}: bloque vacío"
    primera = lineas[0].split()[0]
    assert primera in _CLAVES_MERMAID, f"{ident}: empieza con {primera!r}"
    for n, ln in enumerate(lineas, 1):
        assert ln.count('"') % 2 == 0, f"{ident}, línea {n}: comillas desbalanceadas: {ln.strip()}"
    sin_textos = re.sub(r'"[^"]*"', "", bloque)
    for a, b in ("[]", "()", "{}"):
        assert sin_textos.count(a) == sin_textos.count(b), f"{ident}: {a}{b} desbalanceados"
    if primera == "sequenceDiagram":
        assert re.search(r"->>|-->>", bloque), f"{ident}: diagrama de secuencia sin mensajes"
    else:
        assert "-->" in bloque or "-.->" in bloque or "==>" in bloque, f"{ident}: diagrama sin aristas"
    if primera in ("flowchart", "graph"):
        assert "end" not in re.findall(r'\b(\w+)\b', re.sub(r'"[^"]*"', "", "\n".join(
            ln for ln in lineas if not ln.strip().startswith(("subgraph", "end"))))), f"{ident}: 'end' como nodo rompe Mermaid"
        assert sin_textos.count("subgraph") == len(re.findall(r"^\s*end\s*$", bloque, re.M)), f"{ident}: subgraph sin end"


def test_readme_tiene_las_secciones_clave():
    t = (RAIZ / "README.md").read_text(encoding="utf-8")
    encabezados = [ln.lstrip("#").strip().lower() for ln in t.splitlines() if ln.startswith("#")]
    for clave in ("hechos clave", "evalúalo en 5 minutos", "arranque rápido", "limitaciones", "mapa del repositorio",
                  "entregables del reto"):
        assert any(clave in e for e in encabezados), f"README sin la sección «{clave}»"
    assert "**Resumen.**" in t and "**English summary.**" in t
    assert "[pendiente: enlace al video]" in t
    assert "sin licencia declarada" in t.lower() or (RAIZ / "LICENSE").exists()


def test_la_documentacion_no_contiene_secretos():
    patrones = [r"clm_[A-Za-z0-9_-]{12,}", r"scrypt:\d+:\d+:\d+:[A-Za-z0-9+/=_-]{8,}:[A-Za-z0-9+/=_-]{8,}",
                r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"]
    for ruta in ARCHIVOS:
        texto = ruta.read_text(encoding="utf-8")
        for p in patrones:
            m = re.search(p, texto)
            assert not m, f"{ruta.relative_to(RAIZ)}: posible secreto o dato personal: {m.group(0)!r}"
