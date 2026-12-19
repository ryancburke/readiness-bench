"""Fixed, human-readable grammar. These clauses carry no case-specific answer."""

QUESTION = ("Which production line has the {direction} official energy intensity "
            "(total eligible kWh divided by total eligible kg)?")
CONTRACT = ("Choose a line only if it wins under every rule consistent with the evidence. "
            "Otherwise choose INSUFFICIENT. Use only this case.")
GOAL = ("The question concerns one reporting period. The two production lines are in the same "
        "plant. The information below describes the runs, meter assignments and policy notices for this case. "
        "Days are numbered.")
STEPS = ("Match each run to its dated line. Resolve the policy. For each possible rule, "
         "filter the runs, sum energy and output separately by line, divide the totals and compare the rates.")
OPTIONS = "Return exactly one label from {}. Do not include an explanation or any other text."
FIELDS = ("run", "meter", "day", "status", "output_kg", "energy_kWh", "assignment", "line",
          "start", "end", "plant", "parent", "reportDay", "notice", "scope", "rule")
CODES = ("OP_73", "EQ_18", "DT_52", "EV_09", "MFG_OP_QTY_03", "UTL_NET_17", "MK_41", "LN_33",
         "FR_27", "TO_61", "ST_32", "GR_82", "AS_45", "NT_14", "SC_06", "RL_90")
TABLES = {
    "Runs": FIELDS[:6],
    "Assignments": ("assignment", "meter", "line", "start", "end"),
    "Plants": ("plant", "parent", "reportDay"),
    "Notices": ("notice", "scope", "start", "end", "rule"),
}
NOTES = (
    "One complete row per record. IDs are unique. A run contains one meter reading. "
    "Days and quantities are positive integers. Output in kg and energy in kWh are additive. "
    "Status means production or changeover."
)
DICTIONARY = (
    "Dictionary (required fields, unique record IDs)\n"
    "Run = one meter reading | day integer | status production or changeover\n"
    "output_kg integer kg sum | energy_kWh integer kWh sum\n"
    "day, start, end, reportDay and amounts are positive integers. Other fields are identifiers."
)
LINKS = (
    "A and B belong to P1. P1 has one parent group, either G1 or G2. M7 and M8 can move. "
    "Each run belongs to the one assignment of its meter valid on the run day. "
    "All intervals include start and exclude end. Notices refer to a plant or group and a rule."
)
MAP = (
    "Relationships (intervals include start and exclude end)\n"
    "Run.meter + day -> exactly one Assignment with matching meter and start <= day < end\n"
    "Assignment.line -> A or B -> plant P1 -> one parent group G1 or G2\n"
    "Meter IDs M7 and M8 | Notice.scope -> Plant or Group | Notice.rule -> Rule"
)
RESOLUTION = (
    "Use notices active on the report day for the whole period. A plant notice takes "
    "priority over its parent group's notices. Ignore other groups. At the highest applicable "
    "priority, conflicting rules leave both possible. With no applicable notice both are possible."
)
LINEAGE = "The run log is MES, the assignment record is Roster and the plant and policy authority is Registry."
CATALOG = (
    "Metric I1 | eligible energy intensity | sum(energy_kWh) / sum(output_kg) per line\n"
    "Sources | Run MES | Assignment Roster | Plant, Metric, Rule and Notice Registry\n"
    "Authority | only notices active on reportDay govern the whole period | plant before parent | unrelated groups excluded\n"
    "Policy | exactly two rules | one rule covers both lines\n"
    "Unresolved | no applicable notice or conflicting top-priority rules -> both possible"
)
ONTOLOGY = (
    "Types and predicates (one value per field)\n"
    "Run -> meter Meter, day, status, output_kg, energy_kWh, source\n"
    "Assignment -> meter Meter, line Line, start, end, source\n"
    "Line -> plant Plant | Plant -> parent Group, reportDay, metric Metric, source\n"
    "Notice -> scope Plant or Group, start, end, rule Rule, source\n"
    "Rule -> includes status set, source | Metric -> formula, source\n"
    "The inverse of parent gives child plants. A group notice applies to its children only. "
    "A meter links to its runs and assignments by reversing their meter edges."
)
GRAPH = "Graph (subject -> predicate object | predicate object)"
EDGE = "Edges (subject predicate object)"
POLICY = ("Rule {all} includes production and changeover. Rule {normal} includes production only. "
          "These are the only two rules. One rule covers both lines.")
def relationships(meters, narrative):
    if meters == ("M7", "M8"):
        return LINKS if narrative else MAP
    roster = "Meter IDs " + ", ".join(meters)
    note = "Adjacent assignments may keep the same line or change lines."
    if narrative:
        return LINKS.replace("M7 and M8 can move.", roster + ". " + note)
    return MAP.replace("Meter IDs M7 and M8", roster) + "\n" + note


RULE_HEADER = "Rule | includes"
BOTH = "production+changeover"
ONLY = "production"
