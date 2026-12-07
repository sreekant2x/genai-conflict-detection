"""Assignment 1: detect scientific conflicts between paper pairs with prompting.

Usage:
  python conflict_detect.py fetch                       # download abstracts from the arXiv API into data/abstracts/
  python conflict_detect.py run --backend replay        # rebuild outputs from the saved raw responses (no API key)
  python conflict_detect.py run --backend anthropic     # call the Claude API (needs ANTHROPIC_API_KEY)
  python conflict_detect.py run --backend manual        # write prompts only; paste answers into responses/

Every run writes the exact prompt to prompts/rendered/<strategy>/<pair_id>.txt, the raw model text to
responses/<strategy>/<pair_id>.txt and the parsed JSON to outputs/<strategy>/<pair_id>.json.
"""
import argparse
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PROMPTS = ROOT / "prompts"
RESPONSES = ROOT / "responses"
OUTPUTS = ROOT / "outputs"

STRATEGIES = ["zero_shot", "structured_fewshot"]
CONFLICT_TYPES = [
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
]
DEFAULT_MODEL = "claude-opus-5-5"


def load_pairs():
    return json.loads((DATA / "pairs.json").read_text(encoding="utf-8"))


def abstract_path(arxiv_id):
    return DATA / "abstracts" / f"{arxiv_id}.txt"


def fetch(refresh=False):
    """Fetch abstracts from the arXiv export API (cached in data/abstracts)."""
    import requests

    ids = [p[k]["arxiv_id"] for p in load_pairs() for k in ("paper_a", "paper_b")]
    todo = [i for i in ids if refresh or not abstract_path(i).exists()]
    if not todo:
        print("All abstracts cached; use --refresh to download again.")
        return
    url = "https://export.arxiv.org/api/query"
    r = requests.get(url, params={"id_list": ",".join(todo), "max_results": len(todo)}, timeout=60)
    r.raise_for_status()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in ET.fromstring(r.text).findall("a:entry", ns):
        arxiv_id = entry.find("a:id", ns).text.rsplit("/", 1)[-1].split("v")[0]
        summary = " ".join(entry.find("a:summary", ns).text.split())
        abstract_path(arxiv_id).write_text(summary + "\n", encoding="utf-8")
        print("saved", arxiv_id)


def render_prompt(strategy, pair):
    template = (PROMPTS / f"{strategy}.txt").read_text(encoding="utf-8")
    a, b = pair["paper_a"], pair["paper_b"]
    return template.format(
        title_a=a["title"],
        title_b=b["title"],
        abstract_a=abstract_path(a["arxiv_id"]).read_text(encoding="utf-8").strip(),
        abstract_b=abstract_path(b["arxiv_id"]).read_text(encoding="utf-8").strip(),
        types=", ".join(CONFLICT_TYPES),
    )


def call_anthropic(prompt, model):
    import anthropic

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=model,
        max_tokens=1200,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(block.text for block in msg.content if block.type == "text")


def parse_json(text):
    """Take the last {...} object in the response and check the required keys."""
    candidates = re.findall(r"\{.*\}", text, flags=re.S)
    if not candidates:
        raise ValueError("no JSON object in response")
    obj = json.loads(candidates[-1])
    for key in ("conflicting_claim", "conflict_type", "explanation"):
        if key not in obj:
            raise ValueError(f"missing key {key}")
    obj["conflict_type_valid"] = obj["conflict_type"] in CONFLICT_TYPES
    return obj


def run(backend, strategies, model):
    pairs = load_pairs()
    for strategy in strategies:
        for pair in pairs:
            pid = pair["pair_id"]
            prompt = render_prompt(strategy, pair)
            prompt_file = PROMPTS / "rendered" / strategy / f"{pid}.txt"
            prompt_file.parent.mkdir(parents=True, exist_ok=True)
            prompt_file.write_text(prompt, encoding="utf-8")

            resp_file = RESPONSES / strategy / f"{pid}.txt"
            resp_file.parent.mkdir(parents=True, exist_ok=True)
            if backend == "anthropic":
                text = call_anthropic(prompt, model)
                resp_file.write_text(text, encoding="utf-8")
                time.sleep(1)
            elif backend == "manual":
                print(f"[manual] prompt written to {prompt_file.relative_to(ROOT)}; "
                      f"paste the model's answer into {resp_file.relative_to(ROOT)}")
                continue
            if not resp_file.exists():
                print(f"[skip] no response for {strategy}/{pid}")
                continue
            text = resp_file.read_text(encoding="utf-8")

            out = parse_json(text)
            out = {"pair_id": pid, "strategy": strategy, "backend": backend, **out}
            out_file = OUTPUTS / strategy / f"{pid}.json"
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[ok] {strategy}/{pid}: {out['conflict_type']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--refresh", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--backend", choices=["replay", "anthropic", "manual"], default="replay")
    r.add_argument("--strategy", choices=STRATEGIES + ["all"], default="all")
    r.add_argument("--model", default=os.environ.get("CLAUDE_MODEL", DEFAULT_MODEL))
    args = ap.parse_args()
    if args.cmd == "fetch":
        fetch(args.refresh)
    else:
        if args.backend == "anthropic" and not os.environ.get("ANTHROPIC_API_KEY"):
            sys.exit("Set ANTHROPIC_API_KEY to use --backend anthropic (or use --backend replay).")
        strategies = STRATEGIES if args.strategy == "all" else [args.strategy]
        run(args.backend, strategies, args.model)


if __name__ == "__main__":
    main()
