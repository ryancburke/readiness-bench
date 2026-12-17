"""Post-scoring audit of single-feature associations across development seeds.

No fitted table or outcome from this analysis is supplied to a shortcut.
"""

from collections import Counter, defaultdict
from random import Random

from ..reference import ABSTAIN
from .evaluation import Trial
from .generation import DESIGN
from .shortcuts import parse_prompt


def features(text: str) -> dict[str, int | str]:
    evidence = parse_prompt(text)
    rows = evidence.rows
    lines = "".join(r.line for r in rows)
    normal = "".join(r.line for r in rows if r.kind == "N")
    values = {
        "policy_presence": "constant",  # availability is the common conditioning variable
        "policy_statement": evidence.rule or "absent",
        "identifiers": "".join(sorted(set(lines))),
        "observations": f"{len(rows)}/{lines.count('A')}/{normal.count('A')}",
        "first": lines[0],
        "last": lines[-1],
        "first_normal": normal[0],
        "last_normal": normal[-1],
        "line_order": lines,
        "type_order": "".join(r.kind for r in rows),
        "characters": len(text),
        "format": f"{evidence.layout}/{evidence.guided}",
    }
    for field in ("kg", "kwh"):
        a, b = ([getattr(r, field) for r in rows if r.line == label] for label in ("A", "B"))
        for statistic, transform in (("max", max), ("min", min),
                                     ("digit_count", lambda xs: sum(len(str(x)) for x in xs))):
            delta = transform(a) - transform(b)
            values[f"magnitude_{field}_{statistic}"] = (delta > 0) - (delta < 0)
    return values


def _modal(counts: Counter) -> str:
    return min(counts, key=lambda label: (-counts[label], label))


def _held_out(folds: dict[int, Counter], seed: int) -> tuple[int, int, int]:
    """Test fold contributes only to the final count. Never split siblings."""
    train = defaultdict(Counter)
    fallback = defaultdict(Counter)
    for other, table in folds.items():
        if other != seed:
            for (supplied, value, label), count in table.items():
                train[supplied, value][label] += count
                fallback[supplied][label] += count
    correct = unseen = 0
    for (supplied, value, label), count in folds[seed].items():
        cell = train.get((supplied, value))
        if not cell:
            unseen += count
            cell = fallback[supplied]
        if _modal(cell) == label:
            correct += count
    return correct, folds[seed].total(), unseen


def cue_rows(trials: list[Trial]) -> list[dict]:
    tables = defaultdict(lambda: defaultdict(Counter))
    for t in trials:
        if t.distribution == "phase1":  # a single locked seed cannot support this check
            continue
        k = t.key
        tasks = {"all": k.expected, "supplied" if k.supplied else "withheld": k.expected}
        if not k.supplied:
            tasks["hidden_ambiguity"] = "ambiguous" if k.expected == ABSTAIN else "solvable"
            if k.expected != ABSTAIN:
                tasks["stable_withheld"] = k.expected
        for task, label in tasks.items():
            tables[t.distribution, task, "unconditional"][t.seed][False, "constant", label] += 1
        for name, value in features(t.prompt).items():
            for task, label in tasks.items():
                tables[t.distribution, task, name][t.seed][k.supplied, value, label] += 1

    seeds = DESIGN["development_seeds"]
    scores = {}
    for key, folds in tables.items():
        if set(folds) != set(seeds):
            raise ValueError("cue analysis requires every development seed")
        fold_scores = {s: _held_out(folds, s) for s in seeds}
        fold_scores["pooled"] = tuple(map(sum, zip(*fold_scores.values())))
        scores[key] = fold_scores

    rows = []
    for (arm, task, name), estimates in sorted(scores.items()):
        baseline = scores[arm, task, "policy_presence"]
        positive = sum(estimates[s][0] > baseline[s][0] for s in seeds)
        kind = "magnitude" if name.startswith("magnitude_") else "nuisance"
        if name in ("policy_presence", "unconditional"):
            kind = "control"
        for seed, (correct, n, unseen) in estimates.items():
            lift = 100 * (correct - baseline[seed][0]) / n
            rows.append({
                "distribution": arm, "seed": seed, "task": task, "feature": name,
                "kind": kind, "scheduled": n, "correct": correct,
                "success_pct": round(100 * correct / n, 6), "unseen": unseen,
                "lift_pp": round(lift, 6), "positive_seeds": positive,
                "flag": seed == "pooled" and kind != "control" and lift > 5 and positive >= 4,
            })
    return rows


def order_sensitivity(trials: list[Trial], repeats: int = 50) -> list[dict]:
    """Exploratory reshuffles of the flagged cues, holding every site and key fixed."""
    sites = defaultdict(list)
    for t in trials:
        k = t.key
        if t.distribution != "phase1" and k.supplied and not k.guided and k.layout == "coded":
            lines = "".join(row.line for row in parse_prompt(t.prompt).rows)
            sites[t.distribution].append((t.seed, k.stratum, k.expected, lines))
    rows = []
    for arm, cases in sites.items():
        for repeat in range(repeats + 1):
            rng = Random(f"order-sensitivity-v1:{arm}:{repeat}")
            tables = defaultdict(lambda: defaultdict(Counter))
            for seed, group, winner, lines in cases:
                if repeat:
                    lines = "".join(rng.sample(lines, len(lines)))
                for name, value in (("last", lines[-1]), ("line_order", lines)):
                    tables["supplied", name][seed][True, value, winner] += 1
                    # The assigned and withheld winners coincide exactly on stable sites.
                    if group == "stable":
                        tables["stable_withheld", name][seed][False, value, winner] += 1
            for (task, feature), folds in sorted(tables.items()):
                hits, n, unseen = map(sum, zip(*(_held_out(folds, s) for s in folds)))
                rows.append({"distribution": arm, "shuffle": repeat, "task": task,
                             "feature": feature, "sites": n, "correct": hits,
                             "success_pct": round(100 * hits / n, 6), "unseen": unseen})
    return rows
