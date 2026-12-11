#!/usr/bin/env python3
"""
concept_walker.py - Hybrid 2-Hop Random-Walk Crawler & Rolling Local Spool.

Discovers concrete external anchors via blind coordinate starts and rare-term
or hyperlink hops across open JSON endpoints (Wikipedia, Wiktionary, Met Museum,
OpenLibrary, GBIF), caching discoveries locally and falling back smoothly to the
local spool + bundled bootstrap_spool.jsonl when offline or sandboxed.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import (
    clamp,
    derive_rng,
    emit_output,
    fnv1a_32,
    get_user_cache_dir,
    load_json_resource,
    load_jsonl_resource,
    resolve_seed,
    soft_weighted_sample,
)

USER_AGENT = "antigravity-creative-divergence/1.0 (https://example.invalid; creative-ideation)"
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z\-]{2,}")


def _http_get_json(url: str, timeout: float = 4.0) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def _score_sentence(sentence: str, df_data: Dict[str, Any]) -> Tuple[float, List[str]]:
    stopwords: Set[str] = set(df_data.get("stopwords", []))
    common_idf: Dict[str, float] = df_data.get("common_idf", {})
    default_idf = float(df_data.get("default_unseen_idf", 9.5))
    stub_cues: List[str] = df_data.get("stub_cues", [])

    lower = sentence.lower()
    words = [w.lower().strip("-") for w in WORD_RE.findall(sentence)]
    content = [w for w in words if len(w) >= 4 and w not in stopwords]
    if not content:
        return 0.5, []

    scored = sorted(
        ((float(common_idf.get(w, default_idf)), w) for w in set(content)),
        key=lambda pair: (-pair[0], pair[1]),
    )
    top_terms = [w for _, w in scored[:5]]
    mean_top_idf = sum(s for s, _ in scored[:5]) / max(1, len(scored[:5]))

    # Soft stub down-weight without harsh exclusion
    stub_penalty = 0.35 if any(cue in lower for cue in stub_cues) else 1.0
    len_factor = clamp(len(words) / 14.0, 0.45, 1.15)
    return round(mean_top_idf * stub_penalty * len_factor, 2), top_terms


def _pick_verbatim_sentence(text: str, df_data: Dict[str, Any]) -> Tuple[str, float, List[str]]:
    cleaned = " ".join(str(text or "").split())
    if not cleaned:
        return "", 0.0, []
    sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(cleaned) if len(s.strip()) >= 28]
    if not sentences:
        sentences = [cleaned[:280]]

    best_sent = sentences[0]
    best_score = -1.0
    best_terms: List[str] = []
    for s in sentences[:16]:
        if len(s) > 340:
            s = s[:337].rsplit(" ", 1)[0] + "..."
        score, terms = _score_sentence(s, df_data)
        if score > best_score:
            best_score = score
            best_sent = s
            best_terms = terms
    return best_sent, best_score, best_terms


def _walk_wikipedia_hop(rng, timeout: float, df_data: Dict[str, Any], hops: int) -> Optional[Dict[str, Any]]:
    # Hop 0: blind random articles
    rand_url = (
        "https://en.wikipedia.org/w/api.php?action=query&list=random"
        "&rnnamespace=0&rnlimit=3&format=json"
    )
    rand_data = _http_get_json(rand_url, timeout=timeout)
    pages = rand_data.get("query", {}).get("random", [])
    if not pages:
        return None
    start_title = rng.choice(pages).get("title", "")
    if not start_title:
        return None

    current_title = start_title
    hop_trail = [start_title]
    last_extract = ""

    for hop_idx in range(max(1, hops)):
        q_title = urllib.parse.quote(current_title.replace(" ", "_"))
        art_url = (
            f"https://en.wikipedia.org/w/api.php?action=query&titles={q_title}"
            "&prop=extracts|links&exintro=1&explaintext=1&pllimit=30&plnamespace=0&format=json"
        )
        art_data = _http_get_json(art_url, timeout=timeout)
        page_map = art_data.get("query", {}).get("pages", {})
        if not page_map:
            break
        page_obj = next(iter(page_map.values()))
        last_extract = page_obj.get("extract", "") or last_extract
        links = [
            lnk.get("title", "")
            for lnk in page_obj.get("links", [])
            if lnk.get("title") and not re.match(r"^\d{4}$", lnk.get("title", ""))
        ]
        if hop_idx < hops - 1 and links:
            current_title = rng.choice(links)
            hop_trail.append(current_title)
        elif hop_idx < hops - 1:
            break

    sent, score, terms = _pick_verbatim_sentence(last_extract, df_data)
    if not sent:
        return None
    return {
        "id": f"wiki-{fnv1a_32(current_title):08x}",
        "source": "live:wikipedia",
        "domain": "general_reference",
        "title": current_title,
        "hop_trail": hop_trail,
        "verbatim": sent,
        "rare_terms": terms,
        "idf_score": score,
    }


def _walk_wiktionary_hop(rng, timeout: float, df_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rand_url = (
        "https://en.wiktionary.org/w/api.php?action=query&list=random"
        "&rnnamespace=0&rnlimit=4&format=json"
    )
    rand_data = _http_get_json(rand_url, timeout=timeout)
    pages = rand_data.get("query", {}).get("random", [])
    if not pages:
        return None
    title = rng.choice(pages).get("title", "")
    if not title:
        return None
    q_title = urllib.parse.quote(title)
    ext_url = (
        f"https://en.wiktionary.org/w/api.php?action=query&titles={q_title}"
        "&prop=extracts&explaintext=1&exchars=900&format=json"
    )
    ext_data = _http_get_json(ext_url, timeout=timeout)
    page_obj = next(iter(ext_data.get("query", {}).get("pages", {}).values()), {})
    extract = page_obj.get("extract", "")
    sent, score, terms = _pick_verbatim_sentence(extract, df_data)
    if not sent:
        return None
    return {
        "id": f"wikt-{fnv1a_32(title):08x}",
        "source": "live:wiktionary",
        "domain": "lexicon_etymology",
        "title": title,
        "hop_trail": [title],
        "verbatim": sent,
        "rare_terms": terms,
        "idf_score": score,
    }


def _walk_met_museum(rng, timeout: float, df_data: Dict[str, Any], seed_term: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if seed_term:
        q = urllib.parse.quote(seed_term)
        search_url = f"https://collectionapi.metmuseum.org/public/collection/v1/search?q={q}"
        sdata = _http_get_json(search_url, timeout=timeout)
        ids = sdata.get("objectIDs") or []
    else:
        ids = []
    obj_id = rng.choice(ids[:80]) if ids else rng.randint(1000, 480000)
    obj_url = f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{obj_id}"
    obj = _http_get_json(obj_url, timeout=timeout)
    title = obj.get("title") or obj.get("objectName")
    medium = obj.get("medium") or ""
    culture = obj.get("culture") or obj.get("period") or ""
    dims = obj.get("dimensions") or ""
    if not title:
        return None
    summary = f"{title} ({culture or 'unattributed'}): fabricated in {medium or 'unspecified medium'}; {dims or 'standard museum scale'}."
    sent, score, terms = _pick_verbatim_sentence(summary, df_data)
    return {
        "id": f"met-{obj_id}",
        "source": "live:metmuseum",
        "domain": "material_artifact",
        "title": str(title)[:90],
        "hop_trail": [seed_term, f"object:{obj_id}"] if seed_term else [f"object:{obj_id}"],
        "verbatim": sent,
        "rare_terms": terms,
        "idf_score": score,
    }


def _walk_openlibrary(rng, timeout: float, df_data: Dict[str, Any], seed_term: str) -> Optional[Dict[str, Any]]:
    q = urllib.parse.quote(seed_term)
    url = f"https://openlibrary.org/search.json?q={q}&limit=8"
    data = _http_get_json(url, timeout=timeout)
    docs = data.get("docs", [])
    if not docs:
        return None
    doc = rng.choice(docs)
    title = doc.get("title") or "Untitled work"
    subjects = ", ".join((doc.get("subject") or [])[:4])
    year = doc.get("first_publish_year") or "unknown date"
    summary = f"\"{title}\" ({year}) catalogs subjects including {subjects or seed_term}."
    sent, score, terms = _pick_verbatim_sentence(summary, df_data)
    return {
        "id": f"ol-{fnv1a_32(title):08x}",
        "source": "live:openlibrary",
        "domain": "bibliography",
        "title": str(title)[:90],
        "hop_trail": [seed_term, str(title)[:60]],
        "verbatim": sent,
        "rare_terms": terms,
        "idf_score": score,
    }


def _walk_gbif(rng, timeout: float, df_data: Dict[str, Any], seed_term: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if seed_term:
        q = urllib.parse.quote(seed_term)
        url = f"https://api.gbif.org/v1/species/search?q={q}&limit=8"
    else:
        offset = rng.randint(1, 50000)
        url = f"https://api.gbif.org/v1/species/search?rank=SPECIES&limit=5&offset={offset}"
    data = _http_get_json(url, timeout=timeout)
    results = data.get("results", [])
    if not results:
        return None
    rec = rng.choice(results)
    sci = rec.get("scientificName") or rec.get("canonicalName")
    if not sci:
        return None
    kingdom = rec.get("kingdom") or "Biota"
    family = rec.get("family") or rec.get("order") or "unclassified lineage"
    vernacular = rec.get("vernacularName")
    desc = f"{sci} ({vernacular or kingdom}) belongs to family {family}, indexed under taxonomic status {rec.get('taxonomicStatus', 'accepted').lower()}."
    sent, score, terms = _pick_verbatim_sentence(desc, df_data)
    return {
        "id": f"gbif-{rec.get('key', fnv1a_32(sci))}",
        "source": "live:gbif",
        "domain": "natural_taxonomy",
        "title": str(sci)[:90],
        "hop_trail": [seed_term, str(sci)[:60]] if seed_term else [str(sci)[:60]],
        "verbatim": sent,
        "rare_terms": terms,
        "idf_score": score,
    }


def _live_two_hop_walk(
    rng,
    timeout: float,
    df_data: Dict[str, Any],
    hops: int,
    fetcher: Optional[Callable[[str, float], Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Run a 2-hop cross-source random walk; falls back cleanly on network errors."""
    global _http_get_json
    orig_get = _http_get_json
    if fetcher is not None:
        _http_get_json = fetcher  # type: ignore[assignment]
    try:
        hop0_pick = rng.choice(["wikipedia", "wiktionary", "met"])
        hop0: Optional[Dict[str, Any]] = None
        if hop0_pick == "wikipedia":
            hop0 = _walk_wikipedia_hop(rng, timeout, df_data, hops=1)
        elif hop0_pick == "wiktionary":
            hop0 = _walk_wiktionary_hop(rng, timeout, df_data)
        else:
            hop0 = _walk_met_museum(rng, timeout, df_data, seed_term=None)

        if hops <= 1 or not hop0:
            return hop0

        rare_pool = hop0.get("rare_terms") or []
        bridge_word = rng.choice(rare_pool) if rare_pool else hop0.get("title", "quartz").split()[0]

        hop1_pick = rng.choice(["wikipedia", "met", "openlibrary", "gbif"])
        hop1: Optional[Dict[str, Any]] = None
        if hop1_pick == "wikipedia":
            hop1 = _walk_wikipedia_hop(rng, timeout, df_data, hops=hops)
        elif hop1_pick == "met":
            hop1 = _walk_met_museum(rng, timeout, df_data, seed_term=bridge_word)
        elif hop1_pick == "openlibrary":
            hop1 = _walk_openlibrary(rng, timeout, df_data, seed_term=bridge_word)
        else:
            hop1 = _walk_gbif(rng, timeout, df_data, seed_term=bridge_word)

        if hop1:
            hop1["hop_trail"] = [hop0.get("title", "?"), f"bridge:{bridge_word}"] + list(hop1.get("hop_trail", []))
            return hop1
        return hop0
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
        return None
    finally:
        _http_get_json = orig_get


def _load_spool_records() -> List[Dict[str, Any]]:
    bootstrap = load_jsonl_resource("bootstrap_spool.jsonl")
    cache_path = get_user_cache_dir() / "concept_spool.jsonl"
    cached: List[Dict[str, Any]] = []
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s:
                continue
            try:
                cached.append(json.loads(s))
            except json.JSONDecodeError:
                continue
    # Deduplicate by id while keeping cached discoveries fresh
    seen_ids: Set[str] = set()
    merged: List[Dict[str, Any]] = []
    for rec in cached + bootstrap:
        rid = str(rec.get("id") or fnv1a_32(rec.get("verbatim", "")))
        if rid in seen_ids:
            continue
        seen_ids.add(rid)
        merged.append(rec)
    return merged


def _append_to_cache_spool(records: Sequence[Dict[str, Any]]) -> int:
    if not records:
        return 0
    cache_path = get_user_cache_dir() / "concept_spool.jsonl"
    existing_ids: Set[str] = set()
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                obj = json.loads(line)
                existing_ids.add(str(obj.get("id", "")))
            except Exception:
                continue
    added = 0
    with cache_path.open("a", encoding="utf-8") as fh:
        for rec in records:
            rid = str(rec.get("id", ""))
            if rid and rid not in existing_ids:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                existing_ids.add(rid)
                added += 1
    return added


def walk_concepts(
    mode: str = "auto",
    hops: int = 2,
    items_per_cluster: int = 3,
    clusters: int = 3,
    harvest_count: int = 12,
    timeout: float = 4.0,
    seed: Optional[str] = None,
    fetcher: Optional[Callable[[str, float], Any]] = None,
) -> Dict[str, Any]:
    """Run hybrid 2-hop random walks or stratified offline spool draws."""
    seed_int, seed_label = resolve_seed(seed)
    n_hops = int(clamp(hops, 1, 3))
    per_cluster = int(clamp(items_per_cluster, 2, 4))
    n_clusters = int(clamp(clusters, 1, 6))
    df_data = load_json_resource("common_df.json")

    if mode == "harvest":
        rng = derive_rng(seed_int, "harvest")
        harvested: List[Dict[str, Any]] = []
        attempts = int(clamp(harvest_count, 1, 40))
        for _ in range(attempts):
            rec = _live_two_hop_walk(rng, timeout, df_data, n_hops, fetcher=fetcher)
            if rec:
                harvested.append(rec)
        saved = _append_to_cache_spool(harvested)
        return {
            "generator": "concept_walker",
            "seed_id": seed_label,
            "mode": "harvest",
            "attempted": attempts,
            "harvested_count": len(harvested),
            "newly_cached": saved,
            "spool_path": str(get_user_cache_dir() / "concept_spool.jsonl"),
            "sample": harvested[:3],
        }

    live_hits: List[Dict[str, Any]] = []
    if mode in ("auto", "online"):
        live_rng = derive_rng(seed_int, "live_walk")
        target_live = per_cluster if mode == "auto" else per_cluster * n_clusters
        for _ in range(target_live):
            rec = _live_two_hop_walk(live_rng, timeout, df_data, n_hops, fetcher=fetcher)
            if rec:
                live_hits.append(rec)
            elif mode == "auto":
                # Fast offline fallback on first network block inside sandbox
                break
        if live_hits:
            _append_to_cache_spool(live_hits)

    spool = _load_spool_records()
    # Partition spool by domain so each anchor inside a cluster comes from distinct domains
    by_domain: Dict[str, List[Dict[str, Any]]] = {}
    for rec in spool:
        dom = str(rec.get("domain", "general"))
        by_domain.setdefault(dom, []).append(rec)

    domains = sorted(by_domain.keys())
    out_clusters: List[Dict[str, Any]] = []
    live_cursor = 0

    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"concept_cluster:{idx}")
        anchors: List[Dict[str, Any]] = []
        used_domains: Set[str] = set()
        used_ids: Set[str] = set()

        while len(anchors) < per_cluster and live_cursor < len(live_hits):
            rec = live_hits[live_cursor]
            live_cursor += 1
            rid = str(rec.get("id", ""))
            if rid not in used_ids:
                anchors.append(rec)
                used_ids.add(rid)
                used_domains.add(str(rec.get("domain", "general")))

        avail_domains = [d for d in domains if d not in used_domains] or domains
        dom_picks = rng.sample(avail_domains, k=min(per_cluster - len(anchors), len(avail_domains)))
        for d in dom_picks:
            bucket = [r for r in by_domain[d] if str(r.get("id", "")) not in used_ids]
            if not bucket:
                continue
            weights = [max(0.25, float(r.get("idf_score", 6.0))) for r in bucket]
            picked = soft_weighted_sample(rng, bucket, weights, k=1, temperature=1.1)[0]
            anchors.append(picked)
            used_ids.add(str(picked.get("id", "")))

        out_clusters.append({
            "cluster_id": idx + 1,
            "domains_drawn": [a.get("domain") for a in anchors],
            "anchors": anchors,
        })

    return {
        "generator": "concept_walker",
        "seed_id": seed_label,
        "mode_requested": mode,
        "live_fetched": len(live_hits),
        "spool_size": len(spool),
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    if payload.get("mode") == "harvest":
        return (
            f"# Concept Walker Harvest (`{payload['seed_id']}`)\n\n"
            f"- **Attempted**: `{payload['attempted']}` | **Harvested**: `{payload['harvested_count']}` | "
            f"**Newly Cached**: `{payload['newly_cached']}`\n"
        )
    lines = [
        f"# Concept Walker Roll (`{payload['seed_id']}`)",
        f"_Live fetched: {payload['live_fetched']} | Spool size: {payload['spool_size']}_",
        "",
    ]
    for c in payload["clusters"]:
        lines.append(f"## Cluster {c['cluster_id']} ({', '.join(str(d) for d in c['domains_drawn'])})")
        for a in c["anchors"]:
            lines.append(f"- **[{a.get('domain')}] {a.get('title')}** (`{a.get('source')}`, IDF `{a.get('idf_score')}`)")
            lines.append(f"  > {a.get('verbatim')}")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Hybrid 2-hop random-walk crawler + rolling local spool for external concept anchors."
    )
    parser.add_argument("--mode", choices=["auto", "online", "offline", "harvest"], default="auto")
    parser.add_argument("--hops", type=int, default=2, help="Random-walk hop depth [1..3]")
    parser.add_argument("--items-per-cluster", type=int, default=3, help="Orthogonal anchors per cluster [2..4]")
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..6]")
    parser.add_argument("--count", type=int, default=12, help="Walks to run in harvest mode [1..40]")
    parser.add_argument("--timeout", type=float, default=4.0, help="HTTP timeout per request in seconds")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = walk_concepts(
        mode=args.mode,
        hops=args.hops,
        items_per_cluster=args.items_per_cluster,
        clusters=args.clusters,
        harvest_count=args.count,
        timeout=args.timeout,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
