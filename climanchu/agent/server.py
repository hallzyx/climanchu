"""Servidor MCP: registra las herramientas (adaptadores finos sobre `AgentTools`)."""
from __future__ import annotations

from typing import Any

import anyio
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from climanchu.data.gfs import GFSError
from climanchu.domain.recursos import DatoInvalido

from .tools import AgentTools, FichaEntrada, InventarioEntrada, metodologia

INSTRUCCIONES = (
    "Climanchu convierte el pronóstico global GFS (27 km) en mapas de ~3 km de la Cordillera Blanca (Áncash) y, con reglas "
    "explícitas, sugiere QUÉ COMUNIDADES REVISAR PRIMERO por su exposición prevista al frío y al viento. "
    "Las herramientas son de solo lectura. Reglas para quien las use: (1) la prioridad es una sugerencia de REVISIÓN, no una "
    "orden; la decisión final es de la autoridad y de la inspección en campo; (2) 'pendiente' significa que falta información y "
    "hay que verificarla: nunca lo presentes como 'sin riesgo'; (3) 'verde' es 'sin exposición destacada', no 'sin riesgo'; "
    "(4) si la fuente es de demostración (campo es_demostracion), los datos son de julio de 2024, no el clima de hoy; "
    "(5) conserva y muestra siempre el margen de error y los avisos de la respuesta; (6) ante una urgencia vital u orden de "
    "evacuación se sigue el protocolo oficial sin esperar a esta herramienta."
)

_RO = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)


def build_server(tools: AgentTools) -> MCPServer:
    mcp = MCPServer(name="climanchu", title="Climanchu", instructions=INSTRUCCIONES)

    async def _en_hilo(fn, *a, **k):
        """El modelo y la descarga del GFS son bloqueantes: se ejecutan fuera del bucle de eventos.

        Los errores ESPERADOS (entrada inválida, límite de uso, GFS no disponible) llegan al agente con su mensaje en
        español; cualquier otro fallo se oculta tras un mensaje genérico para no filtrar detalles internos.
        """
        try:
            return await anyio.to_thread.run_sync(lambda: fn(*a, **k))
        except GFSError as e:
            raise ToolError(f"No se pudo obtener el pronóstico: {e}") from None
        except (ValueError, DatoInvalido) as e:
            raise ToolError(str(e)) from None

    @mcp.tool(structured_output=True, name="listar_comunidades", title="Listar comunidades", annotations=_RO,
              description="Lista las comunidades que cubre Climanchu, con sus coordenadas y su celda de 3 km.")
    async def listar_comunidades() -> dict[str, Any]:
        return await _en_hilo(tools.listar_comunidades)

    @mcp.tool(structured_output=True, name="prioridad_de_revision", title="Prioridad de revisión", annotations=_RO,
              description="Ordena las comunidades por prioridad de REVISIÓN según el frío y el viento previstos en una ventana de "
                          "horas. Devuelve nivel (rojo/ámbar/verde/pendiente), motivo, hora de Lima de la peor condición, margen "
                          "de error, empates técnicos y qué cambia frente al pronóstico global de 27 km. horas_ventana: 6 a 48 "
                          "(por defecto 24). desde_hora: horas desde el inicio del pronóstico (por defecto 0).")
    async def prioridad_de_revision(horas_ventana: int = 24, desde_hora: int = 0) -> dict[str, Any]:
        return await _en_hilo(tools.prioridad_de_revision, horas_ventana, desde_hora)

    @mcp.tool(structured_output=True, name="comparar_con_global", title="Comparar con el pronóstico global", annotations=_RO,
              description="Muestra, por comunidad, cómo cambia el nivel y el puesto de revisión al usar el modelo de 3 km en "
                          "lugar del pronóstico global de 27 km.")
    async def comparar_con_global(horas_ventana: int = 24, desde_hora: int = 0) -> dict[str, Any]:
        return await _en_hilo(tools.comparar_con_global, horas_ventana, desde_hora)

    @mcp.tool(structured_output=True, name="pronostico_comunidad", title="Pronóstico por comunidad", annotations=_RO,
              description="Pronóstico hora por hora (hora de Lima) de una comunidad: temperatura, sensación térmica, humedad y "
                          "viento del modelo de 3 km, junto al valor del pronóstico global de 27 km.")
    async def pronostico_comunidad(comunidad: str, horas: int = 24, desde_hora: int = 0) -> dict[str, Any]:
        return await _en_hilo(tools.pronostico_comunidad, comunidad, horas, desde_hora)

    @mcp.tool(structured_output=True, name="calcular_requerimiento_abrigo", title="Calcular requerimiento de abrigo", annotations=_RO,
              description="Calculadora SIN estado del requerimiento PRELIMINAR de abrigo (frazadas, camas, colchones, carpas) y de "
                          "los faltantes frente a un inventario, a partir de cifras AGREGADAS por comunidad suministradas por "
                          "quien llama. Un dato omitido significa 'no registrado' (pendiente de verificación), NO cero. Solo la "
                          "frazada tiene cantidad de referencia (1 por persona, por confirmar); para los demás bienes indica "
                          "cantidad_por_persona. No guarda datos ni asigna bienes.")
    async def calcular_requerimiento_abrigo(comunidades: list[FichaEntrada], inventario: InventarioEntrada | None = None,
                                            cantidad_por_persona: dict[str, float] | None = None) -> dict[str, Any]:
        return await _en_hilo(tools.calcular_requerimiento_abrigo, comunidades, inventario, cantidad_por_persona)

    @mcp.resource("climanchu://metodologia", name="metodologia", title="Metodología de la prioridad",
                  description="Cómo se definen los niveles, el margen de error y los límites de uso.", mime_type="text/markdown")
    def _metodologia() -> str:
        return metodologia()

    return mcp
