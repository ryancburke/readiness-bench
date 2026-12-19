"""Only issue the bounded review decision when every portable check replays."""

from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from ..phase4a1 import review as forms
from ..phase4a1.diagnostics import require
from ..phase4a1b import stopping as previous
from ..phase4a1b.guards import predecessor as two_meters
from . import analysis, guards, review
from .config import BLOCKS, PLAN, PROOF, VERSION
from .panel import load, verify


def match(name: str, result: dict) -> str:
    raw = json_bytes(result, pretty=True)
    require(raw == (PROOF/name).read_bytes(), f"hold for review, evidence mismatch in {name}")
    return sha(raw)


def evaluate(root: Path, prior: Path, v2: Path):
    evidence = {}
    manifest = verify(root)
    evidence["manifest"] = match("manifest.json", manifest)
    evidence["two_meter_regression"] = previous.match("predecessor.json", two_meters(v2))
    inherited = guards.predecessor(root, prior)
    evidence["predecessor"] = match("predecessor.json", inherited)
    panel, links = load(root)
    legacy = guards.legacy(panel, links)
    checks = guards.audit(panel, links)
    evidence["guards"] = match("guards.json", checks)
    evidence["inherited_screen"] = previous.match("screen.json", analysis.screen(panel))
    del panel, links
    tokens = analysis.tokens(root)
    evidence["budget"] = match("budget.json", tokens)
    with TemporaryDirectory() as temp:
        packet = review.assemble(root, Path(temp)/"inspect.html")
        evidence["inspection"] = match("inspection.json", packet)
        evidence["forms"] = match("forms.json", forms.worksheets(root, Path(temp)/"blind", **review.OPTIONS))

    blocks = {}
    for block in BLOCKS:
        result = checks["blocks"][block]
        pairs = result["pairs_per_view_and_guidance"]
        blocks[block] = dict(factories=manifest["design_checks"][block]["factories"],
            prompts=sum(result["scheduled"].values()),
            errors={k: sum(c.values()) for k, c in result["errors_by_method"].items()},
            clear_changes={k: pairs[k]["clear_changed_sites"] for k in guards.CORE},
            clear_controls=dict(resolvable=pairs["other_dup_date"]["clear_choices"],
                                deferral=pairs["other_opp_date"]["clear_deferrals"]))
    require(sum(v["prompts"] for v in blocks.values()) == manifest["unique_texts"], "missing prompts")
    return dict(version=VERSION, decision="stop_for_review", scope="bounded offline structural checks",
                independent_human_review="pending", model_calls=PLAN["generation_budget"],
                next_phase_started=False, inference_authorized=False, blocks=blocks,
                prompts=manifest["unique_texts"], pairs=manifest["linked_comparisons"],
                inherited=inherited["inherited_texts_and_keys"], legacy=legacy,
                minimum_token_margin=min(c["margin"] for c in tokens["models"].values()),
                displayed_answers=packet["displayed_answers_verified"], evidence_sha256=evidence)
