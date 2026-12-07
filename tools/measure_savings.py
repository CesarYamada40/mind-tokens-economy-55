#!/usr/bin/env python3
"""Mede a economia de contexto do proxy bili contra uma linha de base bruta.

Para cada sessão, reconstrói o que teria sido enviado sem compressão (todas as
mensagens de conversa até o instante de cada requisição) e compara com o input
real registrado em `egress_usage`. O resultado é uma taxa de economia de
tokens de histórico, com a ressalva de que bytes são convertidos em tokens por
uma razão fixa (padrão: 4 bytes por token).

Uso:
    python3 tools/measure_savings.py --db ~/.local/share/billion-context/sessions/index.db
    python3 tools/measure_savings.py --json /tmp/economia.json --min-requests 5

O script é somente leitura. Não altera o banco.
"""

import argparse
import json
import os
import sqlite3
import sys
from bisect import bisect_right
from collections import defaultdict

CONVERSATION_KINDS = ("text", "tool-call", "tool-result")
DEFAULT_DB = os.path.expanduser("~/.local/share/billion-context/sessions/index.db")


def load_requests(db):
    """Retorna {session_id: [(at_ms, input, cached, output), ...]} ordenado."""
    cur = db.execute(
        "SELECT session_id, at, payload FROM egress_usage "
        "WHERE row_type = 'S' AND payload IS NOT NULL"
    )
    out = defaultdict(list)
    for session_id, at, payload in cur:
        try:
            usage = json.loads(payload).get("s") or {}
        except (ValueError, AttributeError):
            continue
        tokens_in = usage.get("input")
        if not isinstance(tokens_in, int):
            continue
        out[session_id].append(
            (at, tokens_in, usage.get("cached") or 0, usage.get("output") or 0)
        )
    for rows in out.values():
        rows.sort(key=lambda r: r[0])
    return out


def load_messages(db):
    """Retorna {session_id: [(ts_ms, bytes), ...]} só de conversa, ordenado."""
    cur = db.execute(
        "SELECT m.session_id, m.ts, c.byte_len "
        "FROM messages m JOIN content c ON c.hash = m.content_hash "
        "WHERE m.ts > 0 AND m.kind IN (%s) "
        "ORDER BY m.session_id, m.ts" % ",".join("?" * len(CONVERSATION_KINDS)),
        CONVERSATION_KINDS,
    )
    out = defaultdict(list)
    for session_id, ts, size in cur:
        out[session_id].append((ts, size))
    return out


def block_compression(db):
    """Compara bytes do span de cada bloco com o conteúdo que o substitui."""
    rows = db.execute(
        "SELECT b.session_id, b.start_ref, b.end_ref, c.byte_len "
        "FROM blocks b JOIN content c ON c.hash = b.summary_hash "
        "WHERE b.active = 1 AND b.start_ref IS NOT NULL AND b.end_ref IS NOT NULL"
    ).fetchall()
    out = []
    for session_id, start_ref, end_ref, block_bytes in rows:
        span = db.execute(
            "SELECT COALESCE(SUM(c.byte_len), 0) FROM messages m "
            "JOIN content c ON c.hash = m.content_hash "
            "WHERE m.session_id = ? AND m.ref_num BETWEEN ? AND ?",
            (session_id, start_ref, end_ref),
        ).fetchone()[0]
        if span > 0:
            out.append((span, block_bytes))
    return out


def measure(requests, messages, bytes_per_token, context_window):
    """Calcula baseline e economia por sessão."""
    results = []
    for session_id, reqs in requests.items():
        msgs = messages.get(session_id)
        if not msgs or not reqs:
            continue

        stamps = [ts for ts, _ in msgs]
        cumulative = []
        total = 0
        for _, size in msgs:
            total += size
            cumulative.append(total)

        def raw_tokens(at_ms):
            idx = bisect_right(stamps, at_ms)
            if idx == 0:
                return 0.0
            return cumulative[idx - 1] / bytes_per_token

        rows = []
        for at, tokens_in, cached, output in reqs:
            rows.append(
                {
                    "at": at,
                    "actual": tokens_in,
                    "cached": cached,
                    "output": output,
                    "raw": raw_tokens(at),
                }
            )

        first = rows[0]
        overhead = max(0.0, first["actual"] - first["raw"])

        baseline_sum = 0.0
        actual_sum = 0
        saved_sum = 0.0
        capped_sum = 0.0
        saved_capped = 0.0
        capped_hits = 0
        cached_sum = 0
        for r in rows:
            baseline = r["raw"] + overhead
            capped = min(baseline, context_window)
            if baseline > context_window:
                capped_hits += 1
            r["baseline"] = baseline
            r["capped"] = capped
            r["saved"] = baseline - r["actual"]
            r["saved_capped"] = capped - r["actual"]
            baseline_sum += baseline
            capped_sum += capped
            actual_sum += r["actual"]
            saved_sum += r["saved"]
            saved_capped += r["saved_capped"]
            cached_sum += r["cached"]

        results.append(
            {
                "session": session_id,
                "requests": len(rows),
                "actual": actual_sum,
                "baseline": baseline_sum,
                "saved": saved_sum,
                "saved_capped": saved_capped,
                "capped": capped_sum,
                "capped_hits": capped_hits,
                "cached": cached_sum,
                "overhead": overhead,
                "rate": (saved_sum / baseline_sum) if baseline_sum else 0.0,
                "rate_capped": (saved_capped / capped_sum) if capped_sum else 0.0,
            }
        )
    return results


def fmt_m(tokens):
    return "%.1f M" % (tokens / 1_000_000)


def report(results, min_requests, bytes_per_token, context_window, blocks):
    usable = [r for r in results if r["requests"] >= min_requests]
    if not usable:
        print("Nenhuma sessão com %d ou mais requisições." % min_requests)
        return

    print()
    print("Sessão (8)                 req    atual    baseline    teto     taxa")
    print("-" * 78)
    for r in sorted(usable, key=lambda x: -x["capped"]):
        print(
            "%-24s %5d  %8s  %8s  %8s  %5.1f%%"
            % (
                r["session"][:24],
                r["requests"],
                fmt_m(r["actual"]),
                fmt_m(r["baseline"]),
                fmt_m(r["capped"]),
                100 * r["rate_capped"],
            )
        )

    actual = sum(r["actual"] for r in usable)
    baseline = sum(r["baseline"] for r in usable)
    capped = sum(r["capped"] for r in usable)
    saved_capped = sum(r["saved_capped"] for r in usable)
    hits = sum(r["capped_hits"] for r in usable)
    cached = sum(r["cached"] for r in usable)
    requests = sum(r["requests"] for r in usable)

    print("-" * 78)
    print("%-24s %5d  %8s  %8s  %8s  %5.1f%%"
          % ("TOTAL", requests, fmt_m(actual), fmt_m(baseline), fmt_m(capped),
             100 * saved_capped / capped if capped else 0))
    print()
    print("Requisições em que o histórico bruto passaria da janela de %s: %d (%.1f%%)"
          % (fmt_m(context_window), hits, 100 * hits / requests if requests else 0))
    print("Taxa sem teto (artefato): %.1f%% — o bruto cresce sem limite e não é"
          % (100 * sum(r["saved"] for r in usable) / baseline if baseline else 0))
    print("o que aconteceria sem compressão; use a taxa com teto.")
    print()
    print("Cache: %s de %s lidos do provedor (%.1f%%)"
          % (fmt_m(cached), fmt_m(actual), 100 * cached / actual if actual else 0))
    print()
    print("Leitura:")
    print("- 'economia' = baseline bruto menos input real, somado por requisição.")
    print("- baseline = todas as mensagens de conversa até a requisição + overhead fixo")
    print("  estimado na primeira requisição (system prompt e ferramentas).")
    print("- tokens estimados por %.1f bytes/token; não é o tokenizador do modelo."
          % bytes_per_token)
    print("- não mede rtk (a saída já chega filtrada) nem plugins do harness")
    print("  (não aparecem nas mensagens). Para esses canais, ver docs/metodologia.md.")
    print()
    if blocks:
        span = sum(b[0] for b in blocks)
        stored = sum(b[1] for b in blocks)
        ratios = sorted(1 - b[1] / b[0] for b in blocks)
        n = len(ratios)
        print("Compressão por bloco (span substituído):")
        print("  %d blocos, %s -> %s (redução agregada %.1f%%)"
              % (n, fmt_m(span / 4), fmt_m(stored / 4), 100 * (1 - stored / span)))
        print("  mediana %.1f%%  p10 %.1f%%  p90 %.1f%%"
              % (100 * ratios[n // 2], 100 * ratios[int(n * 0.1)],
                 100 * ratios[int(n * 0.9)]))
        print("  spans podem se sobrepor; a mediana é mais estável que o agregado.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=DEFAULT_DB, help="caminho do index.db")
    parser.add_argument("--min-requests", type=int, default=3,
                        help="sessões com menos requisições são ignoradas")
    parser.add_argument("--bytes-per-token", type=float, default=4.0,
                        help="razão bytes/token usada na estimativa")
    parser.add_argument("--context-window", type=int, default=256000,
                        help="janela de contexto usada como teto do contrafactual")
    parser.add_argument("--json", metavar="ARQUIVO", help="salva o resultado em JSON")
    args = parser.parse_args()

    if not os.path.exists(args.db):
        sys.exit("banco não encontrado: %s" % args.db)

    db = sqlite3.connect("file:%s?mode=ro" % args.db, uri=True)
    requests = load_requests(db)
    messages = load_messages(db)
    blocks = block_compression(db)
    db.close()

    results = measure(requests, messages, args.bytes_per_token, args.context_window)
    report(results, args.min_requests, args.bytes_per_token, args.context_window, blocks)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, ensure_ascii=False, indent=2)
        print("\nJSON salvo em %s" % args.json)


if __name__ == "__main__":
    main()
