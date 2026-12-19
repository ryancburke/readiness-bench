"""Replay the portable stopping checks. A failed gate raises before issuing a receipt."""

from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from ..phase4a1 import review as forms
from ..phase4a1.diagnostics import require
from . import analysis, guards, review
from .config import BLOCKS, PLAN, PROOF, STOP, VERSION
from .panel import load, verify


def match(name, result):
    raw = json_bytes(result, pretty=True)
    require(raw == (PROOF/name).read_bytes(), f"hold for review, evidence mismatch in {name}")
    return sha(raw)


def evaluate(root: Path, prior: Path):
    evidence = {}
    manifest = verify(root)
    evidence["manifest"] = match("manifest.json", manifest)
    previous = guards.predecessor(prior)
    evidence["predecessor"] = match("predecessor.json", previous)
    checks = guards.audit(*load(root))
    evidence["guards"] = match("guards.json", checks)
    evidence["screen"] = match("screen.json", analysis.screen(load(root)[0]))
    tokens = analysis.tokens(root)
    evidence["budget"] = match("budget.json", tokens)
    with TemporaryDirectory() as temp:
        packet = review.assemble(root, Path(temp)/"inspect.html")
        evidence["inspection"] = match("inspection.json", packet)
        evidence["forms"] = match("forms.json", forms.worksheets(root, Path(temp)/"blind", **review.OPTIONS))
    blocks = {}
    for block in BLOCKS:
        results = checks["blocks"][block]
        summary = results["pairs_per_view_and_guidance"]
        unchanged = sum(summary[k+".count_policy.stable"]["pairs"]
                        for k in ("irrelevant_duplicate", "irrelevant_conflict"))
        require(unchanged == 2*STOP["factories_per_generator"], "insufficient unrelated controls")
        blocks[block] = dict(factories=manifest["design_checks"][block]["factories"],
                             prompts=results["prompts_checked"], methods_exposed=len(results["faults_exposed"]),
                             unchanged_unrelated_per_view_and_guidance=unchanged,
                             meter_checks=manifest["design_checks"][block]["by_intervention"],
                             baseline_policy_counts_only=results["base_actions_per_view"]["count_policy"],
                             agreement_pairs=summary["local_agreement.count_policy.changed"])
    require(sum(b["prompts"] for b in blocks.values()) == manifest["unique_texts"], "incomplete replay")
    return dict(version=VERSION, decision="stop_for_review", scope="offline structural validation only",
                inference_authorized=False, next_phase_started=False, model_calls=PLAN["generation_budget"],
                prior_exact=sum(previous["reproduced"].values()), blocks=blocks,
                displayed_answers=packet["displayed_answers_verified"],
                minimum_token_margin=min(c["margin"] for c in tokens["models"].values()),
                evidence_sha256=evidence, human_review="pending")
