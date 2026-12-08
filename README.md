# Praktikum GraphRAG + MCP: Silsilah Sriwijaya, Singasari, dan Majapahit

Data graf disederhanakan untuk keperluan kuliah; setiap relasi membawa `sumber`
dan `keyakinan` (kuat / sedang / diperdebatkan). Bukan rujukan sejarah final.

    pip install -r requirements.txt
    export OPENROUTER_API_KEY=sk-or-v1-...
    export OPENROUTER_MODEL=deepseek/deepseek-chat     # opsional

    python kerajaan_kg.py                               # uji graf tanpa LLM
    python graphrag_demo.py --mode local  --q "Apakah Hayam Wuruk keturunan Ken Arok?"
    python graphrag_demo.py --mode global
    python graphrag_demo.py --mode extract              # teks -> triple (LLM)
    python mcp_agent.py "Apakah Hayam Wuruk keturunan Ken Arok?"   # DeepSeek + MCP

Berkas: kerajaan_kg.py (data + logika graf), llm.py (klien OpenRouter),
graphrag_demo.py (ekstraksi, local/global search), mcp_server.py (server MCP),
mcp_agent.py (agen MCP + DeepSeek).

Slide: GraphRAG_MCP_Silsilah.tex (pdflatex, 2x).
