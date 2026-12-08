"""
kerajaan_kg.py -- Knowledge graph silsilah Sriwijaya, Singasari, dan Majapahit.

Data DISEDERHANAKAN untuk pembelajaran, disusun dari ringkasan sejarah yang merujuk naskah
(Pararaton, Nagarakretagama), prasasti, dan buku rujukan (Coedes, Munoz). Sejarawan masih
memperdebatkan banyak hubungan, sehingga SETIAP edge membawa atribut 'sumber' dan 'keyakinan':
  kuat          = didukung >= 2 sumber / prasasti sezaman
  sedang        = satu naskah atau tafsir yang diterima luas
  diperdebatkan = sumber saling bertentangan atau tafsir lemah
"""
from __future__ import annotations

import difflib
import re

import networkx as nx

KEYAKINAN = ("kuat", "sedang", "diperdebatkan")
BOBOT = {"kuat": 1.0, "sedang": 1.05, "diperdebatkan": 1.5}   # jalur terpendek menghindari klaim lemah
PAR, NAG, PUS = "Pararaton", "Nagarakretagama", "Pustaka Rajyarajya (abad ke-17)"

KERAJAAN = {
    "Sriwijaya": [],
    "Medang (Syailendra)": ["Medang", "Syailendra", "Mataram Kuno"],
    "Melayu (Dharmasraya)": ["Melayu", "Dharmasraya"],
    "Kediri": ["Kadiri", "Daha"],
    "Singasari": ["Singhasari", "Tumapel"],
    "Majapahit": [],
    "Chola": [],
}

TOKOH = {   # nama baku -> alias (untuk entity resolution)
    "Dapunta Hyang Sri Jayanasa": ["Sri Jayanasa", "Jayanasa"],
    "Dharmasetu": [], "Tara": ["Dewi Tara"], "Samaratungga": ["Samaragrawira"],
    "Balaputradewa": ["Balaputra"], "Sri Cudamani Warmadewa": ["Cudamani Warmadewa", "Cudamani"],
    "Maravijayottunggavarman": [], "Sangrama Vijayottunggavarman": [], "Rajendra Chola I": [],
    "Tribhuwanaraja": ["Mauli Warmadewa", "Mauliwarmadewa"], "Dara Jingga": [],
    "Dara Petak": ["Indreswari"], "Adwayabrahma": ["Adwayawarman"], "Adityawarman": [],
    "Kertajaya": ["Dandang Gendis"], "Jayakatwang": [],
    "Tunggul Ametung": [], "Ken Arok": ["Ken Angrok", "Ranggah Rajasa", "Rajasa"],
    "Ken Dedes": [], "Ken Umang": [], "Anusapati": ["Anusanatha"],
    "Mahisa Wong Ateleng": ["Mahisa Wonga Teleng"], "Tohjaya": ["Panji Tohjaya"],
    "Wisnuwardhana": ["Ranggawuni", "Jayawisnuwardhana"],
    "Narasimhamurti": ["Mahisa Campaka", "Mahisa Cempaka"], "Kertanegara": ["Kertanagara"],
    "Tribhuwaneswari": [], "Narendraduhita": [], "Prajnaparamita": ["Jayendradewi"],
    "Gayatri Rajapatni": ["Gayatri", "Rajapatni"],
    "Dyah Lembu Tal": ["Lembu Tal", "Dyah Singhamurti"], "Rakeyan Jayadarma": ["Jayadarma"],
    "Raden Wijaya": ["Dyah Wijaya", "Kertarajasa", "Kertarajasa Jayawardhana"],
    "Jayanegara": ["Kalagemet", "Jayanagara"],
    "Tribhuwana Wijayatunggadewi": ["Tribhuwana", "Tribhuwanottunggadewi"],
    "Kertawardhana": ["Cakradhara"], "Hayam Wuruk": ["Rajasanagara"], "Paduka Sori": [],
    "Bhre Pajang": [], "Singhawardhana": ["Bhre Paguhan"], "Wikramawardhana": ["Bhra Hyang Wisesa"],
    "Kusumawardhani": [], "Bhre Wirabhumi": [], "Nagarawardhani": [],
}


def E(h, rel, t, sumber, keyakinan="sedang", **attrs):
    return (h, rel, t, {"sumber": sumber, "keyakinan": keyakinan, **attrs})


EDGES = [
    # ---------------- Sriwijaya, Medang (Syailendra), Chola
    E("Dapunta Hyang Sri Jayanasa", "MENDIRIKAN", "Sriwijaya", "Prasasti Kedukan Bukit"),
    E("Dapunta Hyang Sri Jayanasa", "MEMERINTAH", "Sriwijaya", "Prasasti Kedukan Bukit", mulai=671,
      akhir=702, catatan="prasasti bertarikh 683 M; rentang masa hasil tafsir"),
    E("Dharmasetu", "MEMERINTAH", "Sriwijaya", "Prasasti Nalanda", mulai=775, catatan="sekitar 775 M"),
    E("Tara", "ANAK_DARI", "Dharmasetu", "Prasasti Nalanda", "kuat", peran="ayah"),
    E("Samaratungga", "MENIKAH_DENGAN", "Tara", "Prasasti Nalanda"),
    E("Samaratungga", "MEMERINTAH", "Medang (Syailendra)", "Prasasti Nalanda", mulai=792,
      catatan="sebagian sumber memasukkannya sebagai penguasa Sriwijaya (tumpang tindih)"),
    E("Balaputradewa", "ANAK_DARI", "Samaratungga", "Prasasti Nalanda", "kuat", peran="ayah"),
    E("Balaputradewa", "ANAK_DARI", "Tara", "Prasasti Nalanda", "kuat", peran="ibu"),
    E("Balaputradewa", "MEMERINTAH", "Sriwijaya", "Prasasti Nalanda", mulai=835, akhir=860,
      catatan="akhir masa sekitar 860 M, tidak pasti"),
    E("Sri Cudamani Warmadewa", "MEMERINTAH", "Sriwijaya", "Catatan Dinasti Song", mulai=988, akhir=1008),
    E("Maravijayottunggavarman", "MENGGANTIKAN", "Sri Cudamani Warmadewa", "Prasasti Chola"),
    E("Maravijayottunggavarman", "MEMERINTAH", "Sriwijaya", "Prasasti Chola", mulai=1008),
    E("Sangrama Vijayottunggavarman", "MENGGANTIKAN", "Maravijayottunggavarman", "Prasasti Chola"),
    E("Sangrama Vijayottunggavarman", "MEMERINTAH", "Sriwijaya", "Prasasti Chola", akhir=1025),
    E("Rajendra Chola I", "MENGALAHKAN", "Sangrama Vijayottunggavarman", "Prasasti Chola", "kuat", tahun=1025),
    E("Rajendra Chola I", "MEMERINTAH", "Chola", "Prasasti Chola", "kuat"),
    # ---------------- Melayu (Dharmasraya): jembatan Sriwijaya - Singasari - Majapahit
    E("Tribhuwanaraja", "MEMERINTAH", "Melayu (Dharmasraya)", "Prasasti Padang Roco", "kuat",
      mulai=1286, akhir=1316),
    E("Kertanegara", "MENGIRIM_EKSPEDISI_KE", "Melayu (Dharmasraya)", "Prasasti Padang Roco", "kuat",
      nama="Pamalayu", tahun=1275),
    E("Melayu (Dharmasraya)", "PEWARIS_PENGARUH", "Sriwijaya", "Historiografi modern", "diperdebatkan"),
    E("Dara Jingga", "ANAK_DARI", "Tribhuwanaraja", "Pararaton (ditafsir)", peran="ayah"),
    E("Dara Petak", "ANAK_DARI", "Tribhuwanaraja", "Pararaton (ditafsir)", peran="ayah"),
    E("Dara Petak", "MENIKAH_DENGAN", "Raden Wijaya", PAR, catatan="Nagarakretagama tidak menyebut Dara Petak"),
    E("Dara Jingga", "MENIKAH_DENGAN", "Adwayabrahma", PAR,
      catatan="Pararaton hanya menyebut 'seorang dewa'; identifikasi sebagai Adwayabrahma adalah tafsir"),
    E("Adityawarman", "ANAK_DARI", "Dara Jingga", PAR, peran="ibu"),
    E("Adityawarman", "ANAK_DARI", "Adwayabrahma", "Prasasti Adityawarman", peran="ayah"),
    E("Adityawarman", "MEMERINTAH", "Melayu (Dharmasraya)", "Prasasti Adityawarman"),
    # ---------------- Kediri
    E("Kertajaya", "MEMERINTAH", "Kediri", PAR),
    E("Ken Arok", "MENGALAHKAN", "Kertajaya", PAR, "kuat", tahun=1222, catatan="Pertempuran Ganter"),
    E("Jayakatwang", "MEMERINTAH", "Kediri", NAG),
    E("Jayakatwang", "MENGALAHKAN", "Kertanegara", NAG, "kuat", tahun=1292),
    E("Raden Wijaya", "MENGALAHKAN", "Jayakatwang", NAG, "kuat", tahun=1293),
    # ---------------- Singasari (dinasti Rajasa)
    E("Ken Arok", "MENDIRIKAN", "Singasari", PAR, "kuat", tahun=1222),
    E("Ken Arok", "MEMERINTAH", "Singasari", PAR, "kuat", mulai=1222, akhir=1227,
      catatan="Pararaton memberi kematian Ken Arok pada 1247"),
    E("Ken Arok", "MEMBUNUH", "Tunggul Ametung", PAR),
    E("Ken Arok", "MENIKAH_DENGAN", "Ken Dedes", PAR, "kuat"),
    E("Ken Arok", "MENIKAH_DENGAN", "Ken Umang", PAR),
    E("Ken Dedes", "MENIKAH_DENGAN", "Tunggul Ametung", PAR),
    E("Anusapati", "ANAK_DARI", "Ken Dedes", PAR, "kuat", peran="ibu"),
    E("Anusapati", "ANAK_DARI", "Tunggul Ametung", PAR, peran="ayah", catatan="ayah biologis menurut Pararaton"),
    E("Anusapati", "ANAK_DARI", "Ken Arok", NAG, peran="ayah", catatan="Nagarakretagama tidak mengenal Tunggul Ametung"),
    E("Anusapati", "MEMBUNUH", "Ken Arok", PAR),
    E("Anusapati", "MENGGANTIKAN", "Ken Arok", PAR),
    E("Anusapati", "MEMERINTAH", "Singasari", NAG, mulai=1227, akhir=1248, catatan="Pararaton: 1247-1249"),
    E("Mahisa Wong Ateleng", "ANAK_DARI", "Ken Arok", PAR, peran="ayah"),
    E("Mahisa Wong Ateleng", "ANAK_DARI", "Ken Dedes", PAR, peran="ibu"),
    E("Tohjaya", "ANAK_DARI", "Ken Arok", PAR, peran="ayah"),
    E("Tohjaya", "ANAK_DARI", "Ken Umang", PAR, peran="ibu"),
    E("Tohjaya", "MEMBUNUH", "Anusapati", PAR),
    E("Tohjaya", "MENGGANTIKAN", "Anusapati", PAR),
    E("Tohjaya", "MEMERINTAH", "Singasari", PAR, mulai=1248, akhir=1250),
    E("Wisnuwardhana", "ANAK_DARI", "Anusapati", PAR, "kuat", peran="ayah"),
    E("Wisnuwardhana", "MENGALAHKAN", "Tohjaya", PAR, tahun=1250),
    E("Wisnuwardhana", "MENGGANTIKAN", "Tohjaya", PAR),
    E("Wisnuwardhana", "MEMERINTAH", "Singasari", PAR, "kuat", mulai=1250, akhir=1268,
      catatan="sebagian sumber memulai 1248; memerintah bersama Narasimhamurti"),
    E("Narasimhamurti", "ANAK_DARI", "Mahisa Wong Ateleng", NAG, peran="ayah"),
    E("Narasimhamurti", "MEMERINTAH", "Singasari", PAR, mulai=1250, akhir=1268, catatan="bersama Wisnuwardhana"),
    E("Kertanegara", "ANAK_DARI", "Wisnuwardhana", NAG, "kuat", peran="ayah"),
    E("Kertanegara", "MENGGANTIKAN", "Wisnuwardhana", NAG, "kuat"),
    E("Kertanegara", "MEMERINTAH", "Singasari", NAG, "kuat", mulai=1268, akhir=1292),
    E("Tribhuwaneswari", "ANAK_DARI", "Kertanegara", NAG, "kuat", peran="ayah"),
    E("Narendraduhita", "ANAK_DARI", "Kertanegara", NAG, "kuat", peran="ayah"),
    E("Prajnaparamita", "ANAK_DARI", "Kertanegara", NAG, "kuat", peran="ayah"),
    E("Gayatri Rajapatni", "ANAK_DARI", "Kertanegara", NAG, "kuat", peran="ayah"),
    # ---------------- Majapahit
    E("Raden Wijaya", "ANAK_DARI", "Dyah Lembu Tal", NAG, "diperdebatkan", peran="ayah",
      catatan="Nagarakretagama: Lembu Tal laki-laki"),
    E("Raden Wijaya", "ANAK_DARI", "Rakeyan Jayadarma", PUS, "diperdebatkan", peran="ayah",
      catatan="pangeran Sunda-Galuh; sumber kontroversial"),
    E("Raden Wijaya", "ANAK_DARI", "Dyah Lembu Tal", PUS, "diperdebatkan", peran="ibu",
      catatan="versi ini menganggap Lembu Tal perempuan"),
    E("Rakeyan Jayadarma", "MENIKAH_DENGAN", "Dyah Lembu Tal", PUS, "diperdebatkan"),
    E("Dyah Lembu Tal", "ANAK_DARI", "Narasimhamurti", NAG, peran="ayah"),
    E("Raden Wijaya", "MENIKAH_DENGAN", "Tribhuwaneswari", NAG, "kuat"),
    E("Raden Wijaya", "MENIKAH_DENGAN", "Narendraduhita", NAG, "kuat"),
    E("Raden Wijaya", "MENIKAH_DENGAN", "Prajnaparamita", NAG, "kuat"),
    E("Raden Wijaya", "MENIKAH_DENGAN", "Gayatri Rajapatni", NAG, "kuat"),
    E("Raden Wijaya", "MENDIRIKAN", "Majapahit", NAG, "kuat", tahun=1293),
    E("Raden Wijaya", "MEMERINTAH", "Majapahit", NAG, "kuat", mulai=1293, akhir=1309),
    E("Jayanegara", "ANAK_DARI", "Raden Wijaya", NAG, "kuat", peran="ayah"),
    E("Jayanegara", "ANAK_DARI", "Dara Petak", PAR, peran="ibu"),
    E("Jayanegara", "MENGGANTIKAN", "Raden Wijaya", NAG, "kuat"),
    E("Jayanegara", "MEMERINTAH", "Majapahit", NAG, "kuat", mulai=1309, akhir=1328),
    E("Tribhuwana Wijayatunggadewi", "ANAK_DARI", "Raden Wijaya", NAG, "kuat", peran="ayah"),
    E("Tribhuwana Wijayatunggadewi", "ANAK_DARI", "Gayatri Rajapatni", NAG, "kuat", peran="ibu"),
    E("Tribhuwana Wijayatunggadewi", "MENGGANTIKAN", "Jayanegara", NAG, "kuat"),
    E("Tribhuwana Wijayatunggadewi", "MEMERINTAH", "Majapahit", NAG, "kuat", mulai=1328, akhir=1350),
    E("Tribhuwana Wijayatunggadewi", "MENIKAH_DENGAN", "Kertawardhana", NAG, "kuat"),
    E("Hayam Wuruk", "ANAK_DARI", "Tribhuwana Wijayatunggadewi", NAG, "kuat", peran="ibu"),
    E("Hayam Wuruk", "ANAK_DARI", "Kertawardhana", NAG, "kuat", peran="ayah"),
    E("Hayam Wuruk", "MENGGANTIKAN", "Tribhuwana Wijayatunggadewi", NAG, "kuat"),
    E("Hayam Wuruk", "MEMERINTAH", "Majapahit", NAG, "kuat", mulai=1350, akhir=1389),
    E("Hayam Wuruk", "MENIKAH_DENGAN", "Paduka Sori", NAG, "kuat"),
    E("Bhre Pajang", "ANAK_DARI", "Kertawardhana", NAG, peran="ayah"),
    E("Bhre Pajang", "ANAK_DARI", "Tribhuwana Wijayatunggadewi", NAG, peran="ibu"),
    E("Bhre Pajang", "MENIKAH_DENGAN", "Singhawardhana", PAR),
    E("Wikramawardhana", "ANAK_DARI", "Bhre Pajang", PAR, peran="ibu"),
    E("Wikramawardhana", "ANAK_DARI", "Singhawardhana", PAR, peran="ayah"),
    E("Wikramawardhana", "MENIKAH_DENGAN", "Kusumawardhani", PAR, "kuat"),
    E("Wikramawardhana", "MENGGANTIKAN", "Hayam Wuruk", PAR, "kuat"),
    E("Wikramawardhana", "MEMERINTAH", "Majapahit", PAR, "kuat", mulai=1389, akhir=1429),
    E("Wikramawardhana", "MENGALAHKAN", "Bhre Wirabhumi", PAR, "kuat", tahun=1406, catatan="Perang Regreg 1404-1406"),
    E("Kusumawardhani", "ANAK_DARI", "Hayam Wuruk", NAG, "kuat", peran="ayah"),
    E("Kusumawardhani", "ANAK_DARI", "Paduka Sori", NAG, peran="ibu"),
    E("Bhre Wirabhumi", "ANAK_DARI", "Hayam Wuruk", PAR, peran="ayah", catatan="putra dari selir"),
    E("Nagarawardhani", "ANAK_DARI", "Bhre Pajang", PAR, peran="ibu"),
    E("Nagarawardhani", "ANAK_DARI", "Singhawardhana", PAR, peran="ayah"),
    E("Nagarawardhani", "MENIKAH_DENGAN", "Bhre Wirabhumi", PAR),
]

SKEMA = """Skema knowledge graph silsilah (node: Tokoh, Kerajaan):
(Tokoh)-[ANAK_DARI {peran: ayah|ibu}]->(Tokoh)
(Tokoh)-[MENIKAH_DENGAN]->(Tokoh)
(Tokoh)-[MENDIRIKAN | MEMERINTAH {mulai, akhir}]->(Kerajaan)
(Tokoh)-[MENGGANTIKAN | MEMBUNUH | MENGALAHKAN {tahun}]->(Tokoh)
(Tokoh)-[MENGIRIM_EKSPEDISI_KE {nama, tahun}]->(Kerajaan)
(Kerajaan)-[PEWARIS_PENGARUH]->(Kerajaan)
Setiap edge: sumber (Pararaton, Nagarakretagama, prasasti, ...) dan keyakinan (kuat|sedang|diperdebatkan)."""


# ------------------------------------------------------------------ graf
# >>> build
def build_graph() -> nx.MultiDiGraph:
    G = nx.MultiDiGraph()
    for k, alias in KERAJAAN.items():
        G.add_node(k, tipe="Kerajaan", alias=alias)
    for t, alias in TOKOH.items():
        G.add_node(t, tipe="Tokoh", alias=alias)
    for h, rel, t, attrs in EDGES:
        G.add_edge(h, t, rel=rel, **attrs)
    return G


G = build_graph()
# <<< build


def resolve(nama: str, tipe: str | None = None) -> str | None:
    """Entity resolution: nama baku / alias (case-insensitive), lalu substring unik, lalu fuzzy."""
    pool = {}
    for n, d in G.nodes(data=True):
        if tipe is None or d["tipe"] == tipe:
            for key in [n, *d["alias"]]:
                pool[key.lower()] = n
    q = nama.strip().lower()
    if q in pool:
        return pool[q]
    sub = {pool[k] for k in pool if q in k}
    if len(sub) == 1:
        return sub.pop()
    m = difflib.get_close_matches(q, list(pool), n=1, cutoff=0.7)
    return pool[m[0]] if m else None


def _rank(k: str) -> int:
    return KEYAKINAN.index(k)


def parents(n: str) -> list[tuple[str, dict]]:
    return [(p, d) for _, p, d in G.out_edges(n, data=True) if d["rel"] == "ANAK_DARI"]


def children(n: str) -> list[tuple[str, dict]]:
    return [(c, d) for c, _, d in G.in_edges(n, data=True) if d["rel"] == "ANAK_DARI"]


def spouses(n: str) -> list[str]:
    s = {v for _, v, d in G.out_edges(n, data=True) if d["rel"] == "MENIKAH_DENGAN"}
    s |= {u for u, _, d in G.in_edges(n, data=True) if d["rel"] == "MENIKAH_DENGAN"}
    return sorted(s)


def _klaim(p: str, d: dict) -> dict:
    return {"nama": p, "peran": d.get("peran"), "sumber": d["sumber"], "keyakinan": d["keyakinan"],
            "catatan": d.get("catatan")}


# >>> conflicts
def conflicts(n: str) -> list[dict]:
    """Konflik sumber: satu peran (mis. ayah) diklaim oleh >1 orang berbeda. Dihitung di graf, bukan oleh LLM."""
    by_peran: dict = {}
    for p, d in parents(n):
        by_peran.setdefault(d.get("peran"), []).append(_klaim(p, d))
    return [{"tokoh": n, "peran": peran, "klaim": lst}
            for peran, lst in by_peran.items() if len({k["nama"] for k in lst}) > 1]
# <<< conflicts


def disputed(n: str) -> list[str]:
    out = []
    for u, v, d in list(G.out_edges(n, data=True)) + list(G.in_edges(n, data=True)):
        if d["keyakinan"] == "diperdebatkan":
            out.append(fmt_edge(u, v, d))
    return sorted(set(out))


def fmt_edge(u: str, v: str, d: dict) -> str:
    attrs = {k: x for k, x in d.items() if k != "rel" and x not in (None, "")}
    a = ", ".join(f"{k}={x}" for k, x in attrs.items())
    return f"({u}) -[{d['rel']}]-> ({v})" + (f" {{{a}}}" if a else "")


# ------------------------------------------------------------------ tools
def list_rulers(nama_kerajaan: str) -> dict:
    k = resolve(nama_kerajaan, "Kerajaan")
    if not k:
        return {"error": f"Kerajaan '{nama_kerajaan}' tidak ditemukan", "tersedia": sorted(KERAJAAN)}
    rows = []
    for u, _, d in G.in_edges(k, data=True):
        if d["rel"] == "MEMERINTAH":
            rows.append({"penguasa": u, "mulai": d.get("mulai"), "akhir": d.get("akhir"),
                         "sumber": d["sumber"], "keyakinan": d["keyakinan"], "catatan": d.get("catatan")})
    rows.sort(key=lambda r: (r["mulai"] is None, r["mulai"] or r["akhir"] or 0))
    return {"kerajaan": k, "penguasa": rows}


# >>> trace
def trace_person(nama_tokoh: str) -> dict:
    """Profil silsilah satu tokoh: orang tua, pasangan, anak, jabatan, suksesi, peristiwa, dan temuan sumber."""
    n = resolve(nama_tokoh, "Tokoh")
    if not n:
        return {"error": f"Tokoh '{nama_tokoh}' tidak ditemukan"}
    rel = lambda r: sorted({v for _, v, d in G.out_edges(n, data=True) if d["rel"] == r})
    rel_in = lambda r: sorted({u for u, _, d in G.in_edges(n, data=True) if d["rel"] == r})
    konflik, ragu = conflicts(n), disputed(n)
    level = 2 if konflik else 1 if ragu else 0
    return {
        "tokoh": n, "alias": G.nodes[n]["alias"],
        "orang_tua": [_klaim(p, d) for p, d in parents(n)],
        "pasangan": spouses(n),
        "anak": sorted({c for c, _ in children(n)}),
        "memerintah": [{"kerajaan": v, "mulai": d.get("mulai"), "akhir": d.get("akhir"),
                        "catatan": d.get("catatan")}
                       for _, v, d in G.out_edges(n, data=True) if d["rel"] == "MEMERINTAH"],
        "menggantikan": rel("MENGGANTIKAN"), "digantikan_oleh": rel_in("MENGGANTIKAN"),
        "membunuh": rel("MEMBUNUH"), "dibunuh_oleh": rel_in("MEMBUNUH"),
        "mengalahkan": rel("MENGALAHKAN"), "dikalahkan_oleh": rel_in("MENGALAHKAN"),
        "konflik_sumber": konflik, "klaim_diperdebatkan": ragu,
        "status_ringkas": ["TIDAK_ADA_KLAIM_BERMASALAH", "ADA_KLAIM_DIPERDEBATKAN", "ADA_KONFLIK_SUMBER"][level],
        "catatan": "Hasil penelusuran data graf; bukan kesimpulan final sejarawan.",
    }
# <<< trace


def lineage(nama_tokoh: str, arah: str = "leluhur", generasi: int = 4) -> dict:
    n = resolve(nama_tokoh, "Tokoh")
    if not n:
        return {"error": f"Tokoh '{nama_tokoh}' tidak ditemukan"}
    step = parents if arah == "leluhur" else children
    level, seen, out = [n], {n}, []
    for g in range(1, generasi + 1):
        nxt = []
        for x in level:
            for y, d in step(x):
                out.append({"generasi": g, "nama": y, "melalui": x, "peran": d.get("peran"),
                            "sumber": d["sumber"], "keyakinan": d["keyakinan"]})
                if y not in seen:
                    seen.add(y)
                    nxt.append(y)
        level = nxt
    return {"tokoh": n, "arah": arah, "hasil": out}


def _ancestor_depths(n: str) -> dict[str, int]:
    depth, level = {n: 0}, [n]
    while level:
        nxt = []
        for x in level:
            for p, _ in parents(x):
                if p not in depth:
                    depth[p] = depth[x] + 1
                    nxt.append(p)
        level = nxt
    return depth


def _label(ga: int, gb: int, a: str, b: str) -> str:
    if ga == 0:
        return f"{a} adalah leluhur {b} ({gb} generasi)"
    if gb == 0:
        return f"{b} adalah leluhur {a} ({ga} generasi)"
    if (ga, gb) == (1, 1):
        return "saudara (seorang tua yang sama)"
    if {ga, gb} == {1, 2}:
        return "paman/bibi dan keponakan"
    if (ga, gb) == (2, 2):
        return "sepupu pertama"
    return f"kerabat jauh ({ga} dan {gb} generasi dari leluhur bersama)"


# >>> relation_a
KONFLIK = ("MENGALAHKAN", "MEMBUNUH")      # relasi permusuhan: jalur kekerabatan/politik didahulukan


def _shortest(A: str, B: str, kin_only: bool):
    U = nx.Graph()
    for u, v, d in G.edges(data=True):
        if kin_only and d["rel"] not in ("ANAK_DARI", "MENIKAH_DENGAN"):
            continue
        w = BOBOT[d["keyakinan"]] + (0.3 if d["rel"] in KONFLIK else 0)
        if not U.has_edge(u, v) or U[u][v]["weight"] > w:
            U.add_edge(u, v, weight=w)
    try:
        return nx.shortest_path(U, A, B, weight="weight")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


# <<< relation_a


def _step(x: str, y: str) -> dict:
    cand = [(d, f"({x}) -[{d['rel']}]-> ({y})") for d in (G.get_edge_data(x, y) or {}).values()]
    cand += [(d, f"({x}) <-[{d['rel']}]- ({y})") for d in (G.get_edge_data(y, x) or {}).values()]
    d, teks = min(cand, key=lambda c: _rank(c[0]["keyakinan"]))
    return {"langkah": teks, "peran": d.get("peran"), "sumber": d["sumber"], "keyakinan": d["keyakinan"]}



# >>> relation_b1
def relation(entitas_a: str, entitas_b: str) -> dict:
    """Hubungan dua entitas: jalur multi-hop terpendek (menghindari klaim lemah) + leluhur bersama."""
    A, B = resolve(entitas_a), resolve(entitas_b)
    if not A or not B:
        return {"error": "Entitas tidak ditemukan", "a": A, "b": B}
    both_tokoh = G.nodes[A]["tipe"] == G.nodes[B]["tipe"] == "Tokoh"
    path = _shortest(A, B, kin_only=True) if both_tokoh else None
    jenis = "kekerabatan"
    if path is None:                                   # fallback: semua jenis relasi
        path, jenis = _shortest(A, B, kin_only=False), "lintas-relasi"
    if path is None:
        return {"a": A, "b": B, "jalur": None, "catatan": "Tidak ada jalur di graf."}
    langkah = [_step(x, y) for x, y in zip(path, path[1:])]
    hasil = {"a": A, "b": B, "jenis_jalur": jenis, "jumlah_langkah": len(langkah), "langkah": langkah,
             "mengandung_klaim_diperdebatkan": any(s["keyakinan"] == "diperdebatkan" for s in langkah)}
# <<< relation_b1
# >>> relation_b2
    if both_tokoh:
        da, db = _ancestor_depths(A), _ancestor_depths(B)
        common = set(da) & set(db)
        if common:
            best = min(common, key=lambda c: da[c] + db[c])
            hasil["leluhur_bersama"] = best
            hasil["hubungan_darah"] = _label(da[best], db[best], A, B)
        up = nx.DiGraph((n, p) for n in G for p, _ in parents(n))      # anak -> orang tua
        for s_, t_ in ((A, B), (B, A)):
            if s_ in up and t_ in up and nx.has_path(up, s_, t_):
                hasil["semua_jalur_leluhur"] = [
                    {"jalur": " -> ".join(p), "keyakinan_terlemah": max(
                        (_step(x, y)["keyakinan"] for x, y in zip(p, p[1:])), key=_rank)}
                    for p in nx.all_simple_paths(up, s_, t_, cutoff=10)]
    return hasil
# <<< relation_b2


def list_disputed(nama_tokoh: str = "") -> dict:
    if nama_tokoh:
        n = resolve(nama_tokoh, "Tokoh")
        return {"tokoh": n, "konflik_sumber": conflicts(n) if n else [], "klaim_diperdebatkan": disputed(n) if n else []}
    allc = [c for n in TOKOH for c in conflicts(n)]
    alld = sorted({fmt_edge(u, v, d) for u, v, d in G.edges(data=True) if d["keyakinan"] == "diperdebatkan"})
    return {"konflik_sumber": allc, "klaim_diperdebatkan": alld}


# ------------------------------------------------------------------ serialisasi untuk GraphRAG
# >>> serialize
def serialize(sub: nx.MultiDiGraph) -> str:
    """Subgraf -> teks triple + atribut + konflik sumber yang dihitung deterministik."""
    lines = [fmt_edge(u, v, d) for u, v, d in sub.edges(data=True)]
    for n, d in sub.nodes(data=True):
        if d["tipe"] == "Tokoh":
            for c in conflicts(n):
                alt = " vs ".join(f"{k['nama']} ({k['sumber']})" for k in c["klaim"])
                lines.append(f"[KONFLIK SUMBER] {n}: {c['peran']} = {alt}")
    return "\n".join(lines)
# <<< serialize


if __name__ == "__main__":
    import json
    print(json.dumps(relation("Hayam Wuruk", "Ken Arok"), ensure_ascii=False, indent=1))
    print(json.dumps(list_disputed(), ensure_ascii=False, indent=1)[:900])
