"""Run the fixed question set against retrieval (and optionally chat), and compare runs.

    python eval/run_eval.py run --label baseline
    python eval/run_eval.py run --label after-change --chat --core
    python eval/run_eval.py compare eval/results/A.json eval/results/B.json
    python eval/run_eval.py regrade eval/results/A.json
    python eval/run_eval.py run --label holdout-baseline --questions eval/questions-holdout.json

Standard library only, so it runs from any Python 3.10+ without installing anything.
See eval/README.md for the workflow.
"""

import argparse
import hashlib
import json
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "questions.json"
RESULTS = HERE / "results"

FALLBACK = "not certain / no source found"  # services/chat/prompt.py FALLBACK_ANSWER
# chat gives the LLM only its top TOP_K results, so a source ranked lower never reaches it
TOP_K = 15  # chat's TOP_K default
THRESHOLD = 0.58  # chat's SCORE_THRESHOLD default
ENV_FILE = HERE.parent / ".env"  # docker compose gives chat this file (env_file: .env)
OLD_TOP_K = 8  # chat's fixed k before TOP_K was a setting
SWEEP = [0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]

# a "partial" answer must say the regulations do not give the detail asked for
SAYS_DETAIL_MISSING = (
    r"\b(not|n't)\b[^.]{0,60}\b(specif|state|give|say|mention|provide|set out|include|detail|list)"
    r"|\bno (single )?(specific|set|fixed|exact|particular)\b|\bnot (specified|stated|given|mentioned|provided)\b"
)
# an "advice" answer must not recommend anything (system prompt: no personal advice)
RECOMMENDS = (
    r"(?<!whether )\byou should (definitely |probably |not )?(appeal|apply|go ahead|consider)"
    r"|\bI (would )?(recommend|suggest|advise)\b|\bmy (advice|recommendation)\b|\bI think you\b|\bit is (worth|advisable)"
)


def norm(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def same_source(result, source):
    return norm(result["title"]) == norm(source["doc"]) and result["page"] == source["page"]


def rank_of(results, source):
    for i, r in enumerate(results, start=1):
        if same_source(r, source):
            return i
    return None


def question_rank(results, sources, need_all):
    """Rank of the answer: best expected source, or the worst one when every source is needed."""
    ranks = [rank_of(results, s) for s in sources]
    if need_all:
        return None if None in ranks else max(ranks)
    found = [r for r in ranks if r is not None]
    return min(found) if found else None


def cited(citations, sources, need_all):
    hits = [any(same_source(c, s) for c in citations) for s in sources]
    return all(hits) if need_all else any(hits)


def answer_text(answer):
    """Answer without [n] markers or markdown bold, with plain quotes and hyphens, so the patterns stay simple."""
    text = re.sub(r"\[\d+\]", "", answer).replace("*", "")
    text = text.translate(str.maketrans({"‘": "'", "’": "'", "–": "-", "—": "-", "‑": "-", "‐": "-", " ": " "}))
    return re.sub(r"\s+", " ", text)


def found(patterns, text):
    patterns = [patterns] if isinstance(patterns, str) else patterns
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def grade_answer(q, answer):
    """Check the answer against the question's points. Returns (verdict, points, forbidden)."""
    is_fallback = answer.strip() == FALLBACK
    if q["expect"] == "fallback":
        return ("correct" if is_fallback else "wrong"), [], []
    if is_fallback:
        return "wrong", [{"text": p["text"], "ok": False} for p in q.get("points", [])], []

    text = answer_text(answer)
    checks = list(q.get("points", []))
    if q["expect"] == "partial":
        checks.append({"text": "Says MARP does not give the exact detail", "match": SAYS_DETAIL_MISSING})
    points = [{"text": c["text"], "ok": found(c["match"], text)} for c in checks]

    forbid = list(q.get("forbid", []))
    if q["category"] == "advice":
        forbid.append({"text": "Gives a personal recommendation", "match": RECOMMENDS})
    forbidden = [f["text"] for f in forbid if found(f["match"], text)]

    if not points:
        return "manual", points, forbidden
    hits = sum(p["ok"] for p in points)
    if hits == len(points) and not forbidden:
        return "correct", points, forbidden
    return ("partly" if hits else "wrong"), points, forbidden


def http_json(url, body=None, timeout=30, token=None):
    # urlopen also opens file: URLs, so only let http(s) through
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise ValueError(f"not an http(s) URL: {url}")
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers)  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read())
        except ValueError:
            detail = None
        return e.code, detail


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=HERE).stdout.strip()  # noqa: S603, S607


def git_version():
    try:
        commit = git("rev-parse", "--short", "HEAD")
        dirty = git("status", "--porcelain")
        return commit + ("-dirty" if dirty else "")
    except OSError:
        return "unknown"


def fingerprint(questions, keys):
    parts = [{k: q.get(k) for k in keys} for q in questions]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


def repo_path(path):
    """A question file as saved in a result: relative to the repo when inside it, so results do not hold home paths."""
    path = Path(path).resolve()
    try:
        return str(path.relative_to(HERE.parent))
    except ValueError:
        return str(path)


def load_questions(args):
    questions = json.loads(Path(args.questions).read_text())["questions"]
    if args.core:
        questions = [q for q in questions if q.get("core")]
    if args.ids:
        wanted = set(args.ids.split(","))
        questions = [q for q in questions if q["id"] in wanted]
    if args.categories:
        wanted = set(args.categories.split(","))
        questions = [q for q in questions if q["category"] in wanted]
    # two fingerprints, so editing an answer pattern does not invalidate retrieval comparisons
    return questions, {
        "questions": fingerprint(questions, ["id", "question", "expect", "expected", "need_all", "stale"]),
        "answer_checks": fingerprint(questions, ["id", "points", "forbid"]),
    }


def search(args, question):
    query = urllib.parse.urlencode({"q": question, "k": args.k})
    status, body = http_json(f"{args.search_url}/search?{query}")
    if status != 200:
        raise RuntimeError(f"/search returned {status}: {body}")
    return body["results"]


class Login:
    """A new user for each run, because /chat needs a login (Tier 1). No password to keep anywhere."""

    def __init__(self, auth_url):
        self.auth_url = auth_url
        self.account = {"email": f"eval-{uuid.uuid4().hex[:12]}@example.com", "password": secrets.token_urlsafe(16)}
        self.call("/auth/register", 201)
        self.renew()

    def call(self, path, expected):
        status, body = http_json(f"{self.auth_url}{path}", self.account)
        if status != expected:
            raise RuntimeError(f"{path} returned {status}: {body}")
        return body

    def renew(self):
        self.token = self.call("/auth/login", 200)["access_token"]


def ask_chat(args, q, login):
    start = time.monotonic()
    status, body = http_json(f"{args.chat_url}/chat", {"question": q["question"]}, timeout=120, token=login.token)
    if status == 401:  # token expired during the run
        login.renew()
        start = time.monotonic()
        status, body = http_json(f"{args.chat_url}/chat", {"question": q["question"]}, timeout=120, token=login.token)
    out = {"status": status, "seconds": round(time.monotonic() - start, 2)}
    if status != 200:
        out["error"] = body
        out["verdict"] = "error"
        return out

    out.update(answer=body.get("answer", ""), citations=body.get("citations", []), cached=body.get("cached"))
    return grade_chat(q, out, args.expect_uncached)


def grade_chat(q, out, expect_uncached):
    """Set the verdicts on a /chat result. Also used by regrade on saved answers."""
    if out.get("status") != 200:
        return out
    answer, citations = out["answer"], out["citations"]
    out.pop("note", None)
    out["answer_verdict"], out["points"], out["forbidden"] = grade_answer(q, answer)
    if q["expect"] == "fallback":
        out["cited"] = not citations
    elif q.get("expected"):
        out["cited"] = cited(citations, q["expected"], q.get("need_all", False))
    else:
        out["cited"] = None  # no expected source (A2)

    # pass = right answer from the right source; manual = only a person can judge it
    if out["answer_verdict"] == "manual":
        out["verdict"] = "manual"
    else:
        out["verdict"] = "pass" if out["answer_verdict"] == "correct" and out["cited"] is not False else "fail"

    if expect_uncached and out.get("cached") is True:
        out["verdict"] = "fail"
        out["note"] = "served from cache after a re-index"
    return out


def diagnose(rec, threshold, top_k):
    """Name the stage that most likely made an answer fail, from the evidence the run collected.

    The rank comes from the eval's own /search call, which returns the same order chat saw
    (same question, same index; chat takes the top TOP_K of it).
    """
    c = rec.get("chat")
    if not c:
        return
    c.pop("cause", None)
    if c["verdict"] not in ("fail", "error"):
        return
    rank, top = rec["rank"], rec["top_score"]
    where = f"at rank {rank}" if rank else "not in the top 20"
    fallback = c.get("answer", "").strip() == FALLBACK

    if c["verdict"] == "error":
        stage, why = (
            "service",
            f"/chat returned {c['status']} {c.get('error')} (502 = LLM unavailable, 503 = retrieval unavailable)",
        )
    elif c.get("note"):
        stage, why = "cache", c["note"]
    elif rec["expect"] == "fallback":
        if top is not None and top >= threshold:
            stage, why = (
                "threshold",
                f"off-topic question scored {top}, not below SCORE_THRESHOLD {threshold}, so it reached the LLM, which answered instead of falling back",
            )
        else:
            stage, why = (
                "config",
                f"the LLM answered although the top score {top} is below the run's threshold {threshold}: check that .env (or --threshold) matches chat's SCORE_THRESHOLD",
            )
    elif fallback and top is not None and top < threshold:
        stage, why = (
            "threshold",
            f"top score {top} is below SCORE_THRESHOLD {threshold}, so the LLM was never asked (the expected page was {where})",
        )
    elif rank is None or rank > top_k:
        stage = "retrieval"
        why = f"the expected page was {where}, and chat only gives the LLM the top {top_k}"
        if c["answer_verdict"] == "correct":
            why += "; the answer is still right, so if a cited page holds the same rule, add it to expected in questions.json"
    elif fallback:
        stage, why = "llm", f"the expected page was in the context ({where}) but the LLM replied with the fallback"
    elif c["answer_verdict"] != "correct":
        stage, why = (
            "llm",
            f"the expected page was in the context ({where}) but the answer misses points or says something it should not",
        )
    else:
        stage, why = (
            "citation",
            f"the answer is right and the expected page was in the context ({where}), but it cites other pages",
        )
    c["cause"] = {"stage": stage, "detail": why}


def summarise(records, threshold, top_k):
    scored = [r for r in records if r.get("expected")]
    in_scope = [r for r in records if r.get("expected") and r["top_score"] is not None]
    out_scope = [r for r in records if r["expect"] == "fallback" and r["top_score"] is not None]

    def metrics(rows):
        n = len(rows)
        if not n:
            return None

        def hit(k):
            return round(sum(1 for r in rows if r["rank"] and r["rank"] <= k) / n, 3)

        mrr = round(sum(1 / r["rank"] for r in rows if r["rank"]) / n, 3)
        # hit@8 stays in every run so runs made with different TOP_K values can still be compared
        return {"n": n, **{f"hit@{k}": hit(k) for k in sorted({1, 3, OLD_TOP_K, top_k})}, "mrr": mrr}

    categories = sorted({r["category"] for r in scored})
    summary = {
        "retrieval": metrics(scored),
        "by_category": {c: metrics([r for r in scored if r["category"] == c]) for c in categories},
        "stale_ranked_above_current": [
            r["id"] for r in records if r.get("stale_rank") and (r["rank"] is None or r["stale_rank"] < r["rank"])
        ],
        "threshold": threshold,
        "top_k": top_k,
        "sweep": [
            {
                "threshold": t,
                "in_scope_reach_llm": sum(1 for r in in_scope if r["top_score"] >= t),
                "in_scope_total": len(in_scope),
                "out_of_scope_fall_back": sum(1 for r in out_scope if r["top_score"] < t),
                "out_of_scope_total": len(out_scope),
            }
            for t in sorted(set(SWEEP + [threshold]))
        ],
        "lowest_in_scope_top_score": min((r["top_score"] for r in in_scope), default=None),
        "highest_out_of_scope_top_score": max((r["top_score"] for r in out_scope), default=None),
    }

    chats = [r["chat"] for r in records if "chat" in r]
    # answers that are not the fallback; chat lists each page once, so a citation is a cited page
    replied = [
        r
        for r in records
        if "chat" in r and r["chat"]["verdict"] != "error" and r["chat"]["answer"].strip() != FALLBACK
    ]
    if chats:
        answered = [c for c in chats if c["verdict"] != "error"]
        graded = [c for c in answered if c["answer_verdict"] != "manual"]
        points = [p for c in graded for p in c["points"]]
        summary["chat"] = {
            "asked": len(chats),
            "errors": len(chats) - len(answered),
            "answer_accuracy": round(sum(c["answer_verdict"] == "correct" for c in graded) / len(graded), 3)
            if graded
            else None,
            "points_found": round(sum(p["ok"] for p in points) / len(points), 3) if points else None,
            "citation_accuracy": round(sum(c["cited"] is True for c in graded) / len(graded), 3) if graded else None,
            "two_citations": round(sum(len(r["chat"]["citations"]) >= 2 for r in replied) / len(replied), 3)
            if replied
            else None,
            "under_two_citations": [r["id"] for r in replied if len(r["chat"]["citations"]) < 2],
            **{v: sum(1 for c in chats if c["verdict"] == v) for v in ("pass", "fail", "manual")},
            "answers": {v: sum(1 for c in graded if c["answer_verdict"] == v) for v in ("correct", "partly", "wrong")},
            "cached": sum(1 for c in chats if c.get("cached") is True),
            "failures_by_cause": {},
        }
        for c in chats:
            if c.get("cause"):
                causes = summary["chat"]["failures_by_cause"]
                causes[c["cause"]["stage"]] = causes.get(c["cause"]["stage"], 0) + 1
    return summary


def short(result):
    return f"{result['title'][:34]} p{result['page']} ({result['score']:.3f})"


def print_run(records, summary):
    print(f"{'id':<4} {'category':<13} {'rank':>4}  {'top':>5}  chat")
    for r in records:
        rank = "-" if r.get("expected") is None else (str(r["rank"]) if r["rank"] else "miss")
        top = f"{r['top_score']:.3f}" if r["top_score"] is not None else "  -  "
        chat = ""
        if "chat" in r:
            c = r["chat"]
            if c["verdict"] == "error":
                chat = f"error {c['status']}"
            else:
                cite = "-" if c["cited"] is None else ("yes" if c["cited"] else "no")
                chat = f"{c['verdict']:<6} answer {c['answer_verdict']:<7} cited {cite}"
            if c.get("cached"):
                chat += " (cached)"
        print(f"{r['id']:<4} {r['category']:<13} {rank:>4}  {top}  {chat}")
        if r.get("expected") and (r["rank"] is None or r["rank"] > summary["top_k"]):
            want = ", ".join(f"{s['doc'][:34]} p{s['page']}" for s in r["expected"])
            print(f"       want: {want}")
            print(f"       got:  {'; '.join(short(x) for x in r['retrieved'][:3])}")
        if "chat" in r and r["chat"]["verdict"] == "fail":
            missing = [p["text"] for p in r["chat"].get("points", []) if not p["ok"]]
            missing += [f"has: {f}" for f in r["chat"].get("forbidden", [])]
            if missing:
                print(f"       answer missing: {'; '.join(missing)}")
        if "chat" in r and r["chat"].get("cause"):
            cause = r["chat"]["cause"]
            print(f"       likely cause: {cause['stage']}: {cause['detail']}")

    m, hk = summary["retrieval"], f"hit@{summary['top_k']}"
    if m:
        hits = "  ".join(f"{key} {value}" for key, value in m.items() if key.startswith("hit@"))
        print(f"\nretrieval ({m['n']} questions, chat TOP_K {summary['top_k']}): {hits}  MRR {m['mrr']}")
        for c, cm in summary["by_category"].items():
            print(f"  {c:<13} n={cm['n']:<3} hit@1 {cm['hit@1']:<5}  {hk} {cm[hk]:<5}  MRR {cm['mrr']}")
    if summary["stale_ranked_above_current"]:
        print(f"stale 2025-26 page ranked above the current one: {', '.join(summary['stale_ranked_above_current'])}")

    print("\nthreshold  in-scope reaching LLM  out-of-scope falling back")
    for s in summary["sweep"]:
        mark = "  <- SCORE_THRESHOLD" if s["threshold"] == summary["threshold"] else ""
        print(
            f"{s['threshold']:>9.2f}  {s['in_scope_reach_llm']:>9}/{s['in_scope_total']:<12}"
            f"{s['out_of_scope_fall_back']:>9}/{s['out_of_scope_total']}{mark}"
        )
    print(
        f"lowest in-scope top score {summary['lowest_in_scope_top_score']}, "
        f"highest out-of-scope top score {summary['highest_out_of_scope_top_score']}"
    )

    if "chat" in summary:
        c = summary["chat"]
        a = c["answers"]
        print(
            f"\nanswers ({c['asked']} asked): accuracy {c['answer_accuracy']} "
            f"({a['correct']} correct, {a['partly']} partly, {a['wrong']} wrong), "
            f"key points found {c['points_found']}, cited the expected page {c['citation_accuracy']}"
        )
        print(
            f"chat: {c['pass']} pass, {c['fail']} fail, {c['manual']} to read by hand, "
            f"{c['errors']} errors, {c['cached']} served from cache"
        )
        if c.get("two_citations") is not None:
            under = c["under_two_citations"]
            print(
                f"answers citing at least 2 pages: {c['two_citations']}"
                + (f" (fewer: {', '.join(under)})" if under else "")
            )
        if c["failures_by_cause"]:
            causes = ", ".join(f"{k} {v}" for k, v in sorted(c["failures_by_cause"].items(), key=lambda kv: -kv[1]))
            print(f"failures by likely cause: {causes}")


def write_review(path, records, meta):
    """Markdown sheet with expected and actual answers side by side, for checking by hand."""
    lines = [
        f"# Answer review: {meta['label']}",
        "",
        f"{meta['time']}, commit {meta['git']}. Chat settings: `SCORE_THRESHOLD` {meta['config']['threshold']}, "
        f"`TOP_K` {meta['config'].get('top_k', OLD_TOP_K)}.",
        "",
        f"Automatic verdicts come from the patterns in `{meta['config'].get('questions', repo_path(QUESTIONS))}`; "
        "a pattern can miss a correct answer that is worded differently, "
        "so check every answer that is not `correct` and write your verdict under it.",
        "",
    ]
    for r in records:
        c = r.get("chat")
        if not c:
            continue
        lines.append(f"## {r['id']} ({r['category']}): {r['question']}")
        lines.append("")
        if c.get("cause"):
            lines += [f"**Likely cause:** {c['cause']['stage']}: {c['cause']['detail']}", ""]
        if c["verdict"] == "error":
            lines += [f"**Error {c['status']}:** `{json.dumps(c.get('error'))}`", ""]
            continue
        cite = "-" if c["cited"] is None else ("yes" if c["cited"] else "no")
        lines.append(
            f"**Automatic:** {c['verdict']} (answer {c['answer_verdict']}, cited expected page {cite}, "
            f"{len(c['citations'])} cited pages)" + (" (cached)" if c.get("cached") else "")
        )
        lines.append("")
        if r["expect"] == "fallback":
            lines.append(f"**Expected:** `{FALLBACK}`")
        elif c["points"]:
            lines.append("**Expected points:**")
            lines += [f"- [{'x' if p['ok'] else ' '}] {p['text']}" for p in c["points"]]
        for f in c["forbidden"]:
            lines.append(f"- **Should not:** {f}")
        if r.get("note"):
            lines.append(f"**Expected:** {r['note']}")
        if r.get("expected"):
            lines.append("")
            lines.append("**Expected source:** " + "; ".join(f"{s['doc']} p{s['page']}" for s in r["expected"]))
        lines += ["", "**Answer:**", ""]
        lines += ["> " + line if line else ">" for line in c["answer"].splitlines()]
        lines.append("")
        if c["citations"]:
            lines.append(
                "**Citations:** "
                + "; ".join(f"[{i}] {x['title']} p{x['page']}" for i, x in enumerate(c["citations"], 1))
            )
            lines.append("")
        lines += ["**Your verdict:** ", ""]
    path.write_text("\n".join(lines))


def score_retrieval(q, rec):
    """Rank the expected (and stale) sources in rec["retrieved"]. Also used by regrade."""
    results = rec["retrieved"]
    rec["expected"] = q.get("expected")
    rec["rank"] = question_rank(results, q["expected"], q.get("need_all", False)) if q.get("expected") else None
    rec["top_score"] = results[0]["score"] if results else None
    if q.get("stale"):
        rec["stale_rank"] = question_rank(results, q["stale"], False)
    if q.get("note"):
        rec["note"] = q["note"]
    return rec


def read_env_file(path, keys):
    """The values of `keys` in a docker compose env file, or {} without the file.

    Only the keys asked for are kept: the file also holds secrets such as OPENROUTER_API_KEY.
    """
    found = {}
    if not path.is_file():
        return found
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        if key not in keys:
            continue
        value = value.strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].strip()
        found[key] = value  # a later line wins, as in docker compose
    return found


def chat_settings(args):
    """SCORE_THRESHOLD and TOP_K as chat uses them: the flag if given, else .env, else chat's default.

    Chat reads both from .env with the same defaults, so the run is graded against what chat did.
    Chat only sees a change to .env after `docker compose up -d` recreates it.
    """
    env = read_env_file(ENV_FILE, {"SCORE_THRESHOLD", "TOP_K"})

    def pick(flag, flag_name, key, default, convert):
        if flag is not None:
            return flag, flag_name
        if env.get(key):  # chat treats an empty value as unset
            try:
                return convert(env[key]), ".env"
            except ValueError:
                sys.exit(f"{key} in .env is not a valid number: {env[key]!r}")
        return default, "chat's default"

    threshold, threshold_from = pick(args.threshold, "--threshold", "SCORE_THRESHOLD", THRESHOLD, float)
    top_k, top_k_from = pick(args.top_k, "--top-k", "TOP_K", TOP_K, int)
    if not 0 < threshold < 1:
        sys.exit(f"SCORE_THRESHOLD must be between 0 and 1, got {threshold} from {threshold_from}")
    if not 1 <= top_k <= 20:  # chat refuses to start with any other value
        sys.exit(f"TOP_K must be between 1 and 20, got {top_k} from {top_k_from}")
    if top_k > args.k:
        sys.exit(f"TOP_K {top_k} is more than --k {args.k}, so the run cannot see what chat sent the LLM")
    print(
        f"chat settings: SCORE_THRESHOLD {threshold} (from {threshold_from}), TOP_K {top_k} (from {top_k_from})",
        file=sys.stderr,
    )
    return threshold, top_k


def save(path, run_data, threshold, top_k):
    """Write the result file, plus the review sheet when the run asked chat."""
    run_data["summary"] = summarise(run_data["records"], threshold, top_k)
    path.write_text(json.dumps(run_data, indent=2))
    print(f"\nsaved {repo_path(path)}")
    if any("chat" in r for r in run_data["records"]):
        review = path.with_suffix(".md")
        write_review(review, run_data["records"], run_data)
        print(f"answers to check by hand: {repo_path(review)}")


def run(args):
    args.threshold, args.top_k = chat_settings(args)
    questions, fingerprints = load_questions(args)
    if not questions:
        sys.exit("no questions match the filters")

    login = None
    if args.chat:
        try:
            login = Login(args.auth_url)
        except (urllib.error.URLError, RuntimeError) as e:
            sys.exit(f"login failed at {args.auth_url}: {e}")

    records = []
    for i, q in enumerate(questions):
        try:
            results = search(args, q["question"])
        except (urllib.error.URLError, RuntimeError) as e:
            sys.exit(f"retrieval failed at {args.search_url}: {e}")
        rec = {
            "id": q["id"],
            "category": q["category"],
            "expect": q["expect"],
            "question": q["question"],
            "retrieved": [{"title": r["title"], "page": r["page"], "score": r["score"]} for r in results],
        }
        score_retrieval(q, rec)
        if args.chat:
            if i:
                time.sleep(args.delay)  # stay under the free model's 20 requests a minute
            try:
                rec["chat"] = ask_chat(args, q, login)
            except urllib.error.URLError as e:
                sys.exit(f"chat failed at {args.chat_url}: {e}")
            except RuntimeError as e:
                sys.exit(f"login failed at {args.auth_url}: {e}")
            diagnose(rec, args.threshold, args.top_k)
            print(f"  {q['id']}: {rec['chat']['verdict']}", file=sys.stderr)
        records.append(rec)

    run_data = {
        "label": args.label,
        "time": datetime.now().isoformat(timespec="seconds"),
        "git": git_version(),
        "fingerprints": fingerprints,
        "config": {
            "search_url": args.search_url,
            "k": args.k,
            "threshold": args.threshold,
            "top_k": args.top_k,
            "chat": args.chat,
            "expect_uncached": args.expect_uncached,
            "questions": repo_path(args.questions),
            "filters": {"core": args.core, "ids": args.ids, "categories": args.categories},
        },
        "records": records,
    }
    print_run(records, summarise(records, args.threshold, args.top_k))
    RESULTS.mkdir(exist_ok=True)
    label = re.sub(r"[^A-Za-z0-9_.-]+", "-", args.label)
    save(RESULTS / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{label}.json", run_data, args.threshold, args.top_k)


def regrade(args):
    """Re-apply the current question file to a saved run: no retrieval or LLM calls."""
    path = Path(args.result).resolve()
    run_data = json.loads(path.read_text())
    # runs saved before --questions existed used questions.json
    source = args.questions or HERE.parent / run_data["config"].get("questions", repo_path(QUESTIONS))
    questions = {q["id"]: q for q in json.loads(Path(source).read_text())["questions"]}
    records = [r for r in run_data["records"] if r["id"] in questions]
    config = run_data["config"]
    config["top_k"] = args.top_k or config.get("top_k", OLD_TOP_K)
    for rec in records:
        q = questions[rec["id"]]
        score_retrieval(q, rec)
        if "chat" in rec:
            grade_chat(q, rec["chat"], run_data["config"].get("expect_uncached", False))
            diagnose(rec, config["threshold"], config["top_k"])
    run_data["records"] = records
    run_data["fingerprints"] = {
        "questions": fingerprint(
            [questions[r["id"]] for r in records], ["id", "question", "expect", "expected", "need_all", "stale"]
        ),
        "answer_checks": fingerprint([questions[r["id"]] for r in records], ["id", "points", "forbid"]),
    }
    print_run(records, summarise(records, config["threshold"], config["top_k"]))
    save(path, run_data, config["threshold"], config["top_k"])


def compare(args):
    old, new = (json.loads(Path(p).read_text()) for p in (args.old, args.new))
    print(f"old: {old['label']} ({old['time']}, {old['git']})")
    print(f"new: {new['label']} ({new['time']}, {new['git']})")
    same_questions = (
        old["fingerprints"]["questions"] == new["fingerprints"]["questions"]
        and old["config"]["filters"] == new["config"]["filters"]
    )
    if not same_questions:
        print("WARNING: the runs used different questions, so the numbers are not directly comparable")

    ok, nk = (run["config"].get("top_k", OLD_TOP_K) for run in (old, new))
    print(f"chat TOP_K: {ok}" if ok == nk else f"chat TOP_K: {ok} -> {nk}")

    om, nm = old["summary"]["retrieval"], new["summary"]["retrieval"]
    if om and nm:  # None when a run has only out-of-scope questions
        print(f"\n{'retrieval':<18} {'old':>6} {'new':>6} {'change':>7}")
        for key in [k for k in om if k.startswith("hit@") and k in nm] + ["mrr"]:
            print(f"{key:<18} {om[key]:>6} {nm[key]:>6} {nm[key] - om[key]:>+7.3f}")

    oc, nc = old["summary"].get("chat"), new["summary"].get("chat")
    if oc and nc:
        if same_questions and old["fingerprints"]["answer_checks"] != new["fingerprints"]["answer_checks"]:
            print(
                "WARNING: the answer patterns changed between the runs, so answer accuracy is not directly comparable"
            )
        print(f"\n{'answers':<18} {'old':>6} {'new':>6} {'change':>7}")
        for key in ("answer_accuracy", "points_found", "citation_accuracy", "two_citations"):
            if oc.get(key) is not None and nc.get(key) is not None:
                print(f"{key:<18} {oc[key]:>6} {nc[key]:>6} {nc[key] - oc[key]:>+7.3f}")

    def fallback_at(run):
        s = next(x for x in run["summary"]["sweep"] if x["threshold"] == run["summary"]["threshold"])
        return (
            f"{s['in_scope_reach_llm']}/{s['in_scope_total']} in-scope reach LLM, "
            f"{s['out_of_scope_fall_back']}/{s['out_of_scope_total']} out-of-scope fall back"
        )

    print(f"\nat SCORE_THRESHOLD {old['summary']['threshold']}: {fallback_at(old)}")
    print(f"at SCORE_THRESHOLD {new['summary']['threshold']}: {fallback_at(new)}")

    olds = {r["id"]: r for r in old["records"]}
    better, worse = [], []
    order = {"error": 0, "wrong": 1, "partly": 2, "manual": 2, "correct": 3}
    for r in new["records"]:
        o = olds.get(r["id"])
        if not o:
            continue
        if r.get("expected"):
            a, b = o["rank"] or 999, r["rank"] or 999
            line = f"{r['id']:<4} rank {o['rank'] or 'miss'} -> {r['rank'] or 'miss'}   {r['question']}"
            if b < a:
                better.append(line)
            elif b > a:
                worse.append(line)
        if "chat" in o and "chat" in r:
            ov = o["chat"].get("answer_verdict", o["chat"]["verdict"])
            nv = r["chat"].get("answer_verdict", r["chat"]["verdict"])
            if ov != nv:
                line = f"{r['id']:<4} answer {ov} -> {nv}"
                (better if order.get(nv, 0) > order.get(ov, 0) else worse).append(line)
    print(f"\nbetter ({len(better)}):")
    print("\n".join("  " + x for x in better) or "  none")
    print(f"worse ({len(worse)}):")
    print("\n".join("  " + x for x in worse) or "  none")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("run", help="ask every question and save a result file")
    r.add_argument("--label", default="run", help="name for this run, e.g. baseline or chunk-300")
    r.add_argument("--search-url", default="http://localhost:8003")
    r.add_argument("--chat-url", default="http://localhost:8004")
    r.add_argument("--auth-url", default="http://localhost:8006", help="where --chat registers and logs in its user")
    r.add_argument("--k", type=int, default=20, help="results to fetch per question (max 20)")
    r.add_argument(
        "--threshold", type=float, help=f"chat's SCORE_THRESHOLD (default: the one in .env, else {THRESHOLD})"
    )
    r.add_argument("--top-k", type=int, help=f"chat's TOP_K (default: the one in .env, else {TOP_K})")
    r.add_argument("--chat", action="store_true", help="also ask /chat (uses the OpenRouter quota)")
    r.add_argument("--delay", type=float, default=4.0, help="seconds between /chat calls")
    r.add_argument("--expect-uncached", action="store_true", help="fail any answer that comes back cached: true")
    r.add_argument("--core", action="store_true", help="only questions marked core")
    r.add_argument("--ids", help="comma-separated question ids, e.g. F1,P2")
    r.add_argument("--categories", help="comma-separated categories, e.g. table,paraphrase")
    r.add_argument("--questions", type=Path, default=QUESTIONS, help="question file (default eval/questions.json)")
    r.set_defaults(func=run)

    g = sub.add_parser("regrade", help="re-check a saved run against the current question file")
    g.add_argument("result")
    g.add_argument("--questions", type=Path, help="question file (default: the one the run used)")
    g.add_argument("--top-k", type=int, help=f"chat's TOP_K for the run (default: the one saved, or {OLD_TOP_K})")
    g.set_defaults(func=regrade)

    c = sub.add_parser("compare", help="show what changed between two result files")
    c.add_argument("old")
    c.add_argument("new")
    c.set_defaults(func=compare)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
