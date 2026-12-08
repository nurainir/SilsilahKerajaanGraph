"""mcp_agent.py -- Host/Client MCP: DeepSeek (OpenRouter) memanggil tools dari mcp_server.py."""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from llm import MODEL, get_client

SYSTEM = ("Anda asisten sejarawan Nusantara. Gunakan tools untuk menelusuri graf silsilah; jangan mengarang fakta. "
          "Jawab Bahasa Indonesia, tunjukkan jalur silsilah, sebut sumber (Pararaton, Nagarakretagama, prasasti) "
          "dan tingkat keyakinan, dan nyatakan bila sumber saling berbeda.")


# >>> tools
def to_openai_tools(mcp_tools) -> list[dict]:
    """Konversi skema tool MCP -> format function-calling OpenAI/OpenRouter."""
    out = []
    for t in mcp_tools:
        schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None)  # v2 / v1
        out.append({"type": "function", "function": {
            "name": t.name, "description": t.description or "", "parameters": schema}})
    return out
# <<< tools


# >>> agent_a
async def run_agent(question: str, max_steps: int = 6) -> str:
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    llm = get_client()
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = to_openai_tools((await session.list_tools()).tools)
            msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
# <<< agent_a
# >>> agent_b
            for _ in range(max_steps):
                resp = await asyncio.to_thread(
                    llm.chat.completions.create, model=MODEL, messages=msgs,
                    tools=tools, tool_choice="auto", temperature=0.1)
                msg = resp.choices[0].message
                if not msg.tool_calls:                      # LLM sudah punya jawaban akhir
                    return msg.content or ""
                msgs.append(msg.model_dump(exclude_none=True))
                for call in msg.tool_calls:                 # eksekusi tiap tool via MCP
                    args = json.loads(call.function.arguments or "{}")
                    print(f"  [MCP] {call.function.name}({args})", file=sys.stderr)
                    res = await session.call_tool(call.function.name, args)
                    text = "\n".join(c.text for c in res.content if hasattr(c, "text"))
                    msgs.append({"role": "tool", "tool_call_id": call.id, "content": text})
            return "Batas langkah tercapai."
# <<< agent_b


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Apa hubungan Hayam Wuruk dengan Ken Arok? Jelaskan jalur silsilahnya dan sebutkan bila ada sumber yang berbeda."
    print(asyncio.run(run_agent(q)))
