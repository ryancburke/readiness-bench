# Phase 4C.1 · Allocation row correction before inference

The [design lock](phase4c1-lock.md) is commit `8da1b13d91becef500336b28e3642ea62fbd1b81`. The [first and only draw](phase4c1-evidence/draw.json) selected column 3 counting from zero. The [original code](../readiness_bench/phase4c1/sample.py) remains executable.

Inspecting the selected generator tickets revealed a layout problem. Reversing three portfolios per block balanced the displayed A/B order but put the higher covered-case site first on 6/6 direct portfolios and 4/6 chain portfolios. A first-site shortcut would look persuasive on covered cases and fail when the higher site expires. This is a structural diagnostic observed **after selection**, before any new responses.

**Proposed revision 1.1.** Keep all units, states, options, probe assignments, model roles and budgets. Stratify the same row hash by block and synthetic high-site identity. In direct reverse two of the three high-A units and one high-B. In chain reverse one high-A and two high-B. This keeps three reversals per block and six per high-site identity across both orientations combined. In each block three units of each high-site identity cannot split equally in two. The complementary quotas give 3/6 high-A and 3/6 high-B reversed overall. Use this rule once without searching other orders. Energy remains unchanged. The amendment affects presentation only and requires review. It does not establish immunity from other positional cues. No generator ticket depends on any model's answer.

Archive the original and revised flags and quantify shortcut accuracy under both. The candidate package uses revision 1.1 only. Hold it in full if this correction is rejected. No competing score-based choice of layout or sample is allowed.
