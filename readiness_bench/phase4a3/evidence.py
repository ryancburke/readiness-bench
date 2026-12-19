"""Reversible public grammar. The renderer never receives the private construction or answer."""

from dataclasses import dataclass
from itertools import groupby

from ..phase4a.vocabulary import QUESTION
from . import GUIDES, VIEWS, require

Row = tuple[str, ...]
Data = dict[str, tuple[Row, ...]]
FIELDS = {
    "Report": "plant day",
    "Run": "meter day status kg gross recovered",
    "Assignment": "meter line start end",
    "Membership": "plant group start end",
    "Rule": "includes",
    "Notice": "scope start end rule",
    "Revision": "metric owner basis start end published status",
    "Check": "run east west confirmed",
    "Plan": "day",
    "Site": "primary inspection downtime",
    "Link": "site asset start end",
    "Asset": "baseRate recoveryPct",
    "Batch": "asset mixUnits actual",
    "Route": "asset class start end",
    "Bridge": "class family start end",
    "Register": "class complete",
    "Contract": "class start end published status",
    "Tariff": "site pence start end published",
}
SCHEMA = {k: ("id", *v.split()) for k, v in FIELDS.items()}
NUMBERS = set("day kg gross recovered start end published east west inspection downtime baseRate "
              "recoveryPct mixUnits actual pence".split())
CODE = {k: "OP_"+str(301+7*i) for i, k in enumerate(sorted(set(" ".join(FIELDS.values()).split()) | {"id"}))}
CODE.update(kg="MFG_OP_QTY_03", gross="UTL_NET_17", recovered="REC_PV_44")
OPTIONS = {"anchor": ("A", "B", "INSUFFICIENT"), "allocation": ("A", "B", "NONE", "REVIEW")}
ALLOCATE = "Which facility should receive the single investigation slot to maximise expected net benefit?"
GOALS = {
    "anchor": "Use the same reporting period and the same official metric for both lines.",
    "allocation": "Use only these records for one decision today. The slot cannot be shared.",
}
STEPS = {
    "anchor": "Match meters on run days. Resolve group, policy and revision. For each possible case sum "
              "eligible energy and kg separately by line, divide and compare before rounding.",
    "allocation": "Trace coverage for each primary asset. Deduplicate assets per site. Calculate recoverable "
                  "energy, apply the dated tariff and deduct both costs. Optimise in each possible case.",
}
NOTES = {
    "anchor": (
        "One Run is one meter reading. kg is output. Gross and recovered energy are additive kWh.",
        "A meter has one Assignment on each run day. Lines A and B belong to the reported plant. "
        "Membership gives its group on the report day. Rule names refer to included statuses.",
        "MES supplies runs, Roster supplies assignments and Registry supplies policy and metric I1. "
        "EnergyOffice owns I1 in kWh/kg per line for the period.",
    ),
    "allocation": (
        "Each Batch is one asset reading. actual is kWh, mixUnits is product-equivalent units. "
        "baseRate is benchmark kWh per unit. Both site costs are pounds.",
        "A Link connects a site to an asset. Site.primary identifies its main asset. A Route maps an "
        "asset to a class. When Bridge rows exist follow each class to its family for coverage.",
        "Operations owns the expected benefit metric in pounds per site. MES supplies batches, "
        "Engineering the assets and connections, Registry coverage and Finance tariffs and costs.",
    ),
}
CATALOG = {
    "anchor": (
        "Run grain | meter reading | kg sum | gross, recovered sum kWh",
        "Run.meter + day -> one Assignment -> line A or B -> reported plant\n"
        "Report.plant + day -> one Membership -> group | Notice.rule -> Rule.includes",
        "I1 | EnergyOffice | line-period | kWh/kg | sum(eligible kWh) / sum(eligible kg)\n"
        "Sources | Run MES | Assignment Roster | policy and metric Registry",
    ),
    "allocation": (
        "Batch grain | asset reading | actual kWh | mixUnits product-equivalent units\n"
        "baseRate kWh/unit | inspection and downtime GBP",
        "Site.primary -> main Asset | Link.site -> Site | Link.asset and Batch.asset -> Asset\n"
        "Asset <- Route -> class -> family via Bridge if present -> coverage",
        "Benefit | Operations | site | GBP | recoverable energy value less inspection and downtime\n"
        "Sources | Batch MES | assets and connections Engineering | coverage Registry | tariffs and costs Finance",
    ),
}
RULES = {
    "anchor": (
        "Report day sets policy and revision for the whole period. Live plant notices override the current "
        "group. Ignore other groups. Opposing top rules or no applicable notice allow both rules. "
        "Both means production and changeover. Production means production only.\n"
        "Use the certified I1 revision with latest start, then latest publication, among live records "
        "published by report day. Ignore drafts. A pending status may be certified or rejected. "
        "Gross uses gross. Net uses gross minus recovered. A Check replaces unknown gross (?) with the "
        "confirmed log or either log if pending.\n"
        "Choose a line only if it wins in every possible case. Otherwise choose INSUFFICIENT."
    ),
    "allocation": (
        "Use live data on Plan day and only publications available by then. Any live path from the primary "
        "asset to an active contract qualifies a site. Revoked contracts do not count. A pending contract "
        "may be active or revoked. If no path is proven, an incomplete register for a reachable coverage "
        "class (complete=no) leaves coverage possible. Other registers are closed.\n"
        "Each linked asset counts once per site even with repeated links. Excess kWh is total actual less "
        "baseRate times total mixUnits, floored at zero per asset. Multiply excess by recoveryPct / 100. "
        "Value the recovered kWh using that site's tariff in pence/kWh with the latest published day. "
        "Convert pence to pounds. Subtract inspection and downtime once. Do not round.\n"
        "Choose the eligible site with greatest positive net benefit, or NONE if neither qualifies with a "
        "positive benefit. Choose REVIEW for a positive tie or if possible cases imply different decisions."
    ),
}
TIME = "Days include start and exclude end. All dates and numerical fields are integers. IDs are unique."
MARK = "Records"
FORMAT = dict(zip(VIEWS, ("Extract","Rows","Typed","Related","Catalogue","Graph","Triples"), strict=True))
PROBES = {
    "authority": ("anchor", "Which policy governs? Use ALL for both statuses and NORMAL for production only.",
                  ("GROUP_ALL", "GROUP_NORMAL", "PLANT_ALL", "PLANT_NORMAL", "GROUP_CONFLICT", "MISSING")),
    "basis": ("anchor", "Which energy basis is authoritative? Use UNKNOWN if either basis is possible.",
              ("gross", "net", "UNKNOWN")),
    **{"cover_"+s: ("allocation", f"Is site {s} covered today? Use UNKNOWN if coverage is unresolved.",
                    ("YES", "NO", "UNKNOWN")) for s in ("A","B")},
}
SERVICE = "Computed records"


@dataclass(frozen=True)
class Display:
    task: str
    order: Row
    guide: str = "goal"
    lower: bool = False
    alternate: bool = False
    packing: str = "plain"
    probe: str = ""


def rows(*items) -> tuple[Row, ...]:
    return tuple(tuple(map(str, r)) for r in items)


def triples(data: Data):
    for kind, records in data.items():
        fields = ("type", *SCHEMA[kind][1:])
        for ident, *values in records:
            for field, value in zip(fields, (kind, *values), strict=True):
                yield ident, field, value


def body(data: Data, view: str, packing: str):
    if view == "EDGE":
        yield from (" ".join(t) for t in triples(data))
    elif view == "L5":
        for ident, group in groupby(triples(data), lambda t: t[0]):
            separator = " " if packing == "compact" else " | "
            yield ident+" -> "+separator.join(p+" "+v for _, p, v in group)
    else:
        code = CODE if view == "L0" else {}
        for kind, records in data.items():
            fields = SCHEMA[kind]
            yield kind+" | "+" ".join(code.get(k, k) for k in fields)
            for record in records:
                if packing != "plain":
                    separator = " | " if packing == "spaced" else " "
                    yield separator.join(k+"="+v for k, v in zip(fields, record, strict=True))
                else:
                    yield " ".join(record)


def render(data: Data, view: str, style: Display, service: str = "") -> str:
    task = style.task
    require(view in VIEWS and style.guide in GUIDES and sorted(style.order) == sorted(OPTIONS[task])
            and (style.packing == "plain" or (view == "L4" and style.packing in ("labelled", "spaced"))
                 or (view == "L5" and style.packing == "compact")) and (task == "anchor" or not style.lower), "bad display")
    question = (QUESTION.format(direction="lower" if style.lower else "higher")
                if task == "anchor" else ALLOCATE)
    if style.alternate:
        question = "For this period, "+question[0].lower()+question[1:]
    options, rules = style.order, RULES[task]
    if style.probe:
        target, question, options = PROBES[style.probe]
        require(task == target and not service and style.guide == "goal", "wrong probe")
        rules = rules.rsplit("Choose ", 1)[0].strip()
    level = VIEWS.index(view)
    text = [question, (STEPS if style.guide == "steps" else GOALS)[task], TIME]
    for i, (plain, structured) in enumerate(zip(NOTES[task], CATALOG[task], strict=True)):
        text.append(structured if level >= 2+i else plain)
    fields = sorted({field for kind in data for field in SCHEMA[kind]})
    if level == 0:
        text.append("Legend "+" ".join(CODE[k]+"="+k for k in fields))
    if level >= 2:
        text.append("Dictionary | integer "+" ".join(k for k in fields if k in NUMBERS)+
                    " | other fields IDs or codes | ? unknown")
    if level >= 5:
        text.append("Typed relations | subject, predicate, object | reverse links by matching object IDs")
    text.extend([rules, MARK+" "+FORMAT[view]+(" "+style.packing if style.packing != "plain" else ""),
                 *body(data, view, style.packing)])
    if service:
        text.extend([SERVICE, service])
    text.append("Return exactly one label from "+", ".join(options)+".")
    return "\n".join(text)


def decode(records: list[str], view: str, packing: str) -> Data:
    """Parse tables or explicit triples and reject missing, duplicate or reordered fields."""
    grouped = {}
    if view in ("EDGE", "L5"):
        triples_in = []
        for line in records:
            if view == "EDGE":
                a, k, v = line.split()
                triples_in.append((a, k, v))
            else:
                ident, rest = line.split(" -> ")
                fields = rest.replace(" | ", " ").split()
                for k, v in zip(fields[::2], fields[1::2], strict=True):
                    triples_in.append((ident, k, v))
        for ident, tuples in groupby(triples_in, lambda t: t[0]):
            items = list(tuples)
            name = items[0][2]
            require(name in SCHEMA and [p for _, p, v in items] == ["type", *SCHEMA[name][1:]], "graph schema")
            grouped.setdefault(name, []).append((ident, *(v for _, k, v in items[1:])))
    else:
        current = None
        for line in records:
            if " | " in line and "=" not in line:
                current = line.split(" | ")[0]
                require(current in SCHEMA and current not in grouped, "unexpected table")
                grouped[current] = []
            else:
                require(current is not None, "missing header")
                grouped[current].append(tuple(t.split("=")[-1] if packing != "plain" else t for t in line.replace(" | ", " ").split()))
    seen = set()
    for name, items in grouped.items():
        require(items, "empty record type")
        for r in items:
            require(r[0] not in seen and len(r) == len(SCHEMA[name]), "record shape or repeated ID")
            seen.add(r[0])
            for k, v in zip(SCHEMA[name], r, strict=True):
                if k in NUMBERS and not (k == "gross" and v == "?"):
                    require(v.isascii() and v.isdigit() and str(int(v)) == v, "invalid number")
    return {k: tuple(v) for k, v in grouped.items()}


def parse(text: str) -> tuple[Data, str, Display, str]:
    pre, tail = text.split("\n"+MARK+" ")
    heading, *records, last = tail.splitlines()
    [view] = [v for v, label in FORMAT.items() if label == heading.split()[0]]
    content = pre.splitlines()
    task = "anchor" if "production line" in content[0] else "allocation"
    probe = next((name for name, spec in PROBES.items() if content[0] == spec[1]), "")
    order = tuple(last.removeprefix("Return exactly one label from ")[:-1].split(", "))
    if probe:
        task = PROBES[probe][0]
        order = OPTIONS[task]
    style = Display(task, order,
                    "steps" if content[1] == STEPS[task] else "goal", " lower " in content[0],
                    content[0].startswith("For this period"), heading.split()[1] if " " in heading else "plain", probe)
    service = ""
    if SERVICE in records:
        i = records.index(SERVICE)
        records, service = records[:i], "\n".join(records[i+1:])
    data = decode(records, view, style.packing)
    require(render(data, view, style, service) == text, "unexpected prompt or fields")
    return data, view, style, service
