"""mcp_server.py -- MCP server 'silsilah-kerajaan': membuka knowledge graph sebagai tools/resources/prompts."""
# >>> server_a
try:                                                    # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as Server
except ImportError:                                     # mcp 1.x
    from mcp.server.fastmcp import FastMCP as Server

import kerajaan_kg as kg

mcp = Server("silsilah-kerajaan")
# <<< server_a


# >>> server_b
@mcp.tool()
def lacak_silsilah(nama_tokoh: str) -> dict:
    """Profil silsilah satu tokoh: orang tua, pasangan, anak,
    jabatan, suksesi, serta konflik/klaim diperdebatkan."""
    return kg.trace_person(nama_tokoh)


@mcp.tool()
def cari_hubungan(entitas_a: str, entitas_b: str) -> dict:
    """Hubungan dua tokoh/kerajaan: jalur multi-hop,
    leluhur bersama, dan keyakinan tiap langkah."""
    return kg.relation(entitas_a, entitas_b)


# <<< server_b


# >>> server_c
@mcp.tool()
def garis_keturunan(nama_tokoh: str, arah: str = "leluhur",
                    generasi: int = 4) -> dict:
    """Telusuri leluhur/keturunan (arah: 'leluhur' atau 'keturunan')."""
    return kg.lineage(nama_tokoh, arah, generasi)


@mcp.tool()
def daftar_penguasa(nama_kerajaan: str) -> dict:
    """Daftar penguasa sebuah kerajaan, urut tahun, plus sumbernya."""
    return kg.list_rulers(nama_kerajaan)


@mcp.tool()
def klaim_diperdebatkan(nama_tokoh: str = "") -> dict:
    """Klaim yang diperdebatkan / konflik antar-sumber."""
    return kg.list_disputed(nama_tokoh)


# <<< server_c


# >>> server_d
@mcp.resource("silsilah://skema")
def skema_graf() -> str:
    """Skema knowledge graph silsilah (konteks untuk LLM)."""
    return kg.SKEMA


@mcp.prompt()
def analisis_silsilah(nama_tokoh: str) -> str:
    """Template prompt analisis silsilah satu tokoh."""
    return (f"Analisis silsilah '{nama_tokoh}'. Gunakan tool lacak_silsilah, jelaskan orang tua, pasangan, "
            "keturunan, dan sebutkan klaim yang diperdebatkan beserta sumbernya.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
# <<< server_d
