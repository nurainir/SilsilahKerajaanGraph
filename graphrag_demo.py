"""graphrag_demo.py -- GraphRAG (local + global search) untuk silsilah Sriwijaya, Singasari, Majapahit."""
import argparse
import json
import re
import sys
from itertools import combinations

import networkx as nx

import kerajaan_kg as kg
from llm import chat

# ---------------------------------------------------------------- 1. INDEXING: teks -> triple
# >>> extract_prompt
EXTRACT_SYSTEM = """Anda adalah ekstraktor knowledge graph silsilah kerajaan Nusantara.
Dari teks, keluarkan HANYA JSON: {"triples":[{"head":"","relation":"","tail":"",
"head_type":"","tail_type":"","peran":"","sumber":""}]}
Relasi yang boleh: ANAK_DARI, MENIKAH_DENGAN, MENDIRIKAN, MEMERINTAH, MENGGANTIKAN, MEMBUNUH, MENGALAHKAN.
Untuk ANAK_DARI isi "peran" dengan "ayah" atau "ibu" (tail = orang tua).
Tipe: Tokoh, Kerajaan. "sumber" = naskah/prasasti yang disebut teks (mis. Pararaton).
Jangan menambahkan fakta yang tidak tertulis di teks."""
# <<< extract_prompt

SAMPLE_DOC = ("Menurut Pararaton, Anusapati adalah putra Ken Dedes dan Tunggul Ametung. "
              "Anusapati membunuh Ken Arok dan memerintah Singasari.")


# >>> extract_fn
def extract_triples(text: str) -> list[dict]:
    raw = chat([{"role": "system", "content": EXTRACT_SYSTEM},
                {"role": "user", "content": text}],
               response_format={"type": "json_object"})
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M)  # jaga-jaga code fence
    return json.loads(raw)["triples"]


def add_triples(G, triples):
    for t in triples:
        for name, typ in ((t["head"], t["head_type"]), (t["tail"], t["tail_type"])):
            if kg.resolve(name) is None:               # entity resolution dulu, baru node baru
                G.add_node(name, tipe=typ, alias=[])
        h, tl = kg.resolve(t["head"]) or t["head"], kg.resolve(t["tail"]) or t["tail"]
        G.add_edge(h, tl, rel=t["relation"], peran=t.get("peran") or None,
                   sumber=t.get("sumber") or "teks sumber", keyakinan="sedang")
# <<< extract_fn


# ---------------------------------------------------------------- 2. RETRIEVAL (local search)
# >>> link
def link_entities(G, question):
    """Entity linking: nama baku + alias (batas kata), lalu fallback irisan token."""
    found = []
    for n, d in G.nodes(data=True):
        for name in [n, *d["alias"]]:
            if re.search(rf"\b{re.escape(name)}\b", question, flags=re.I):
                found.append(n)
                break
    if found:
        return found
    qt = set(re.findall(r"\w+", question.lower()))
    for n, d in G.nodes(data=True):
        toks = set(re.findall(r"\w+", n.lower()))
        if len(toks & qt) / len(toks) >= 0.5:
            found.append(n)
    return found
# <<< link


# >>> subgraph
def retrieve_subgraph(G, seeds, hops=2):
    """Multi-hop: ego-graph di sekitar seed + semua simpul pada jalur terpendek antar-seed."""
    U = G.to_undirected(as_view=True)
    nodes = set(seeds)
    for s in seeds:
        nodes |= set(nx.ego_graph(U, s, radius=hops if len(seeds) == 1 else 1))
    for a, b in combinations(seeds, 2):                 # retrieval berbasis jalur
        try:
            nodes |= set(nx.shortest_path(U, a, b))
        except nx.NetworkXNoPath:
            pass
    return G.subgraph(nodes)
# <<< subgraph


# >>> answer
ANSWER_SYSTEM = """Anda asisten sejarawan. Jawab dalam Bahasa Indonesia HANYA berdasarkan konteks graf.
Tunjukkan jalur silsilah (siapa anak/pasangan/pengganti siapa), sebutkan sumber (Pararaton,
Nagarakretagama, prasasti) dan tingkat keyakinannya, dan nyatakan bila sumber berbeda pendapat.
Bila data tidak ada di graf, katakan 'tidak ada di graf'. Jangan menambah fakta dari luar konteks."""


def local_answer(G, question, hops=2):
    seeds = link_entities(G, question)
    if not seeds:
        return "Entitas tidak ditemukan di graf."
    context = kg.serialize(retrieve_subgraph(G, seeds, hops))
    return chat([{"role": "system", "content": ANSWER_SYSTEM},
                 {"role": "user", "content": f"KONTEKS GRAF:\n{context}\n\nPERTANYAAN: {question}"}])
# <<< answer


# ---------------------------------------------------------------- 3. GLOBAL search (komunitas)
# >>> global
def community_reports(G):
    """MAP: deteksi komunitas (Louvain), lalu ringkas tiap komunitas dengan LLM."""
    comms = nx.community.louvain_communities(nx.Graph(G), seed=42)
    reports = []
    for c in comms:
        if len(c) < 3:
            continue
        ctx = kg.serialize(G.subgraph(c))
        reports.append(chat([{"role": "user", "content":
            f"Ringkas komunitas silsilah ini dalam 2 kalimat (tokoh kunci, kerajaan, klaim yang diperdebatkan):\n{ctx}"}]))
    return reports


def global_answer(G, question):
    """REDUCE: gabungkan laporan komunitas menjadi satu jawaban lintas-graf."""
    reports = "\n- ".join(community_reports(G))
    return chat([{"role": "system", "content": ANSWER_SYSTEM},
                 {"role": "user", "content": f"RINGKASAN KOMUNITAS:\n- {reports}\n\nPERTANYAAN: {question}"}])
# <<< global


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "global", "extract"], default="local")
    ap.add_argument("--q", default=None)
    a = ap.parse_args()
    if a.mode == "extract":
        print(json.dumps(extract_triples(SAMPLE_DOC), ensure_ascii=False, indent=1))
    elif a.mode == "local":
        print(local_answer(kg.G, a.q or "Apakah Hayam Wuruk keturunan Ken Arok? Telusuri jalurnya dan sebutkan perbedaan sumber."))
    else:
        print(global_answer(kg.G, a.q or "Bagaimana Sriwijaya, Singasari, dan Majapahit saling terhubung, dan klaim silsilah mana yang diperdebatkan?"))
