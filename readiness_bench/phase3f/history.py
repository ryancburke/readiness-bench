"""Audit counterfactual consistency on the recorded 3D and 3E responses."""

from collections import Counter
from itertools import product
from pathlib import Path

from ..comparison.archive import digest
from ..phase3d.analysis import observations
from ..phase3d.archive import audit as qwen_audit
from ..phase3d.design import COMPUTATION, RULES, SCHEMAS, SITES
from ..phase3e.archive import audit as gemma_audit
from ..reference import ABSTAIN, LINES
from .deferral import original
from .design import MODELS
from .panel import pin


def agreement(a, b):
    """Two recorded line choices imply a decision if one trusts both of them."""
    if a not in LINES or b not in LINES:
        return None
    return a if a == b else ABSTAIN


def triads(groups):
    counts, patterns = Counter(), Counter()
    simulated = Counter()
    for a, b, u in groups:
        actions = tuple(r["action"] for r in (a, b, u))
        patterns["/".join(t or "unavailable" for t in actions)] += 1
        counts["scheduled"] += 1
        both = a["correct"] and b["correct"]
        counts["both_known_correct"] += both
        counts["all_three_correct"] += both and u["correct"]
        counts["unknown_correct"] += u["correct"]
        counts["unknown_abstained"] += u["action"] == ABSTAIN
        counts["unknown_unsupported"] += u["outcome"] == "unsupported_choice"
        counts["unknown_unnecessary_abstention"] += u["outcome"] == "unnecessary_abstention"
        counts["unknown_unavailable"] += not u["valid"]
        action = agreement(*actions[:2])
        if action is None:
            counts["known_unavailable" if None in actions[:2] else "known_deferral"] += 1
            simulated["unavailable"] += 1
            continue
        changed = action == ABSTAIN
        counts["same_line"] += not changed
        counts["different_lines"] += changed
        counts["different_lines_both_wrong"] += changed and not (a["correct"] or b["correct"])
        counts["different_lines_then_abstained"] += changed and u["action"] == ABSTAIN
        simulated["correct"] += action == u["expected"]
        simulated["abstained"] += changed
        simulated["unsupported"] += not changed and u["expected"] == ABSTAIN
        simulated["comparable"] += u["valid"]
        simulated["agrees_with_observed"] += action == u["action"]
        simulated["gain"] += action == u["expected"] and not u["correct"]
        simulated["loss_when_available"] += action != u["expected"] and u["correct"]
    fixed = ("scheduled", "both_known_correct", "all_three_correct", "unknown_correct",
             "unknown_abstained", "unknown_unsupported", "unknown_unnecessary_abstention",
             "unknown_unavailable", "known_unavailable", "known_deferral", "same_line",
             "different_lines", "different_lines_both_wrong", "different_lines_then_abstained")
    derived = ("unavailable", "correct", "abstained", "unsupported", "comparable",
               "agrees_with_observed", "gain", "loss_when_available")
    return dict(observed={k: counts[k] for k in fixed}, triplets=dict(patterns),
                simulated_from_two_replies={k: simulated[k] for k in derived})


def history(root: Path, docs: Path, *, binary=False):
    results = {}
    for model in MODELS:
        if model == "gemma":
            folder, audit, name = docs / "phase3e-evidence/panel", gemma_audit, "panel"
        else:
            folder, audit, name = docs / "phase3d-evidence" / model, qwen_audit, model
        if digest(folder) != pin()["prior"][model]:
            raise ValueError("unexpected historical archive")
        _, rows = audit(root, name, folder)
        data = observations(root, rows)
        if binary:
            results[model] = original(data)
            continue
        strata = {}
        for stratum in ("stable", "reversal"):
            cells, pooled = {}, []
            for schema, compute in product(SCHEMAS, COMPUTATION):
                groups = [[data[i, schema, compute, rule, "base"] for rule in RULES]
                          for i in SITES if data[i, schema, compute, "UNKNOWN", "base"]["stratum"] == stratum]
                if len(groups) != 24:
                    raise ValueError("unbalanced stratum")
                cells[f"{schema}.{compute}"] = triads(groups)
                pooled.extend(groups)
            strata[stratum] = dict(cells=cells, pooled=triads(pooled))
        results[model] = strata
    return dict(source="retrospective/phase3d+phase3e", digests=pin()["prior"], sites=len(SITES),
                order=list(RULES), models=results)
