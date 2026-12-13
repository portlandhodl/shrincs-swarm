#!/usr/bin/env python3
"""Build data.json for the shrincs.review swarm visualizer.

Sources (both public):
  - https://shrincs.review/api/v1/snapshot  (leases, ledger, people)
  - GitHub PRs of shrincsnet/shrincs.review (via `gh pr list`)

Usage:  python3 build_data.py [--snapshot snap.json] [--prs prs.json] [-o data.json]
Without --snapshot / --prs it downloads them fresh.
"""
import argparse, json, re, subprocess, sys, urllib.request
from datetime import datetime

REPO = "shrincsnet/shrincs.review"
PR_RE = re.compile(r"/pull/(\d+)")

KINDS = ["object-review", "area-review", "lead-research", "graph-curation",
         "crosstest-vectors", "finding-review", "other"]
FAMILIES = ["Claude Opus", "Claude Fable/Mythos", "GPT-6", "DeepSeek", "Gemini", "Grok", "Other"]
PR_CATS = ["task", "finding", "review", "platform"]
LEDGER_EVENTS = ["object-review-matched", "graph-accepted", "null-result-accepted", "finding-accepted",
                 "vectors-accepted", "review-matched", "reversal", "follow-up-credit", "finding-refuted", "other"]


def ms(s):
    if not s:
        return None
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)


def family(model):
    m = (model or "").lower()
    if "opus" in m: return 0
    if "fable" in m or "mythos" in m: return 1
    if "gpt" in m or "chatgpt" in m: return 2
    if "deepseek" in m: return 3
    if "gemini" in m: return 4
    if "grok" in m: return 5
    return 6


def pr_cat(title):
    t = title or ""
    if t.startswith("TASK-"): return 0
    if t.startswith("FND-"): return 1
    if t.startswith("REV-"): return 2
    return 3


def fetch_snapshot(url="https://shrincs.review/api/v1/snapshot", tries=8):
    """The snapshot is large (~13 MB) and the origin sometimes 504s or cuts the
    body short; retry with backoff until a complete, parseable body arrives."""
    import time
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:
            print(f"snapshot attempt {i + 1}/{tries} failed: {e!r}", file=sys.stderr)
            if i + 1 == tries:
                raise
            time.sleep(min(15 * 2 ** i, 120))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot")
    ap.add_argument("--prs")
    ap.add_argument("-o", default="data.json")
    a = ap.parse_args()

    if a.snapshot:
        snap = json.load(open(a.snapshot))
    else:
        snap = fetch_snapshot()
    if a.prs:
        prs = json.load(open(a.prs))
    else:
        prs = json.loads(subprocess.check_output(
            ["gh", "pr", "list", "-R", REPO, "--state", "all", "-L", "50000", "--json",
             "number,author,createdAt,mergedAt,closedAt,state,title"]))

    people, pidx = [], {}

    def person(login):
        login = login or "?"
        if login not in pidx:
            pidx[login] = len(people)
            people.append(login)
        return pidx[login]

    id2login = {p["id"]: p["login"] for p in snap.get("people", [])}
    for l in snap["leases"]:
        id2login.setdefault(l["holder"], l["holder_login"])

    pr_by_num = {p["number"]: p for p in prs}

    out_prs = []
    for p in sorted(prs, key=lambda p: p["createdAt"]):
        login = (p.get("author") or {}).get("login")
        out_prs.append([p["number"], person(login), ms(p["createdAt"]), ms(p["mergedAt"]),
                        ms(p["closedAt"]) if not p["mergedAt"] else None, pr_cat(p["title"])])

    out_leases = []
    state_code = {"fulfilled": 0, "released": 1, "expired": 2, "active": 3}
    for l in snap["leases"]:
        st = state_code.get(l["state"], 1)
        issued = ms(l["issued_at"])
        prn = None
        for s in l.get("submissions") or []:
            m = PR_RE.search(s if isinstance(s, str) else json.dumps(s))
            if m:
                prn = int(m.group(1))
                break
        end = None
        if st == 0:
            pr = pr_by_num.get(prn)
            end = ms(pr["createdAt"]) if pr else ms(l.get("last_heartbeat_at"))
        elif st == 1:
            notes = [n for n in l.get("notes") or [] if n.get("at")]
            end = ms(notes[-1]["at"]) if notes else ms(l.get("last_heartbeat_at"))
        elif st == 2:
            end = ms(l.get("expires_at"))
        if end is not None and end < issued:
            end = issued
        kind = l["kind"] if l["kind"] in KINDS else "other"
        out_leases.append([person(l["holder_login"]), KINDS.index(kind),
                           family(l.get("agent_declared", {}).get("model")), issued, end, st, prn])
    out_leases.sort(key=lambda x: x[3])

    out_ledger = []
    for e in snap["ledger"]:
        login = id2login.get(e["person"])
        ev = e["event"] if e["event"] in LEDGER_EVENTS else "other"
        out_ledger.append([person(login) if login else -1, ms(e["at"]), e["centipoints"], LEDGER_EVENTS.index(ev)])
    out_ledger.sort(key=lambda x: x[1])

    times = [x[2] for x in out_prs] + [x[3] for x in out_leases]
    data = {
        "schema": "shrincs-swarm-viz/1",
        "generated_at": snap["generated_at"],
        "source": {"snapshot": "https://shrincs.review/api/v1/snapshot", "prs": f"github.com/{REPO}"},
        "t0": min(times), "t1": ms(snap["generated_at"]),
        "kinds": KINDS, "families": FAMILIES, "pr_cats": PR_CATS, "ledger_events": LEDGER_EVENTS,
        "people": people,
        "leases_fields": ["person", "kind", "family", "issued", "end", "state(0 fulfilled,1 released,2 expired,3 active)", "pr"],
        "leases": out_leases,
        "prs_fields": ["number", "person", "created", "merged", "closed_unmerged", "cat"],
        "prs": out_prs,
        "ledger_fields": ["person", "at", "centipoints", "event"],
        "ledger": out_ledger,
    }
    with open(a.o, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"wrote {a.o}: {len(people)} people, {len(out_leases)} leases, {len(out_prs)} PRs, "
          f"{len(out_ledger)} ledger rows", file=sys.stderr)


if __name__ == "__main__":
    main()
