"""Codebook criterion and matrix anchors for the Study 2 feedback-tool audit."""

CODES = {
    '2': 'Criterion met as documented or observed.',
    '1': 'Partly met, or met only with a workaround, registration, permission grant or restriction.',
    '0': 'Not met: the evidence shows the tool-mode lacks the property.',
    'NA': 'Not applicable: the criterion cannot apply to this tool-mode by its nature (C4 for a cost-only tool; C6 for a mode with no observed data stream). NA is a statement about applicability, not a judgement.',
    'U': 'Unknown/unverifiable: the criterion applies, but the decisive fact is not publicly documented or could not be observed. U is never used for "not met".',
}

ANCHORS = {
    'C1': ('Latency from design change to signal',
           'Time from a student changing a design (or a deployed configuration) to the tool showing the consequence, '
           'within the same tool-mode. 2 = within 1 hour (same working session). 1 = more than 1 hour and up to 7 days '
           '(before the next weekly session of a course stage). 0 = more than 7 days. The thresholds are contiguous. '
           'Record the basis: documented_schedule (a provider publication cutoff, e.g. "by the 21st"), documented_design '
           '(the documentation describes an interactive or per-run result), inferred_design, or observed_handson (measured). '
           'For monthly reports, latency is computed from the scheduled cutoff and the day of the change.'),
    'C2': ('Granularity',
           'Finest unit to which the signal is attributed. 2 = per resource or per configured design element (instance, '
           'DB instance, IaC resource, calculator line, manifest node). 1 = per service x region x account (or project), '
           'or one computation per form. 0 = account- or workload-level only.'),
    'C3': ('Pre-deployment counterfactual capability (this mode)',
           '2 = this mode estimates an arbitrary undeployed design from a specification, with no deployed resources. '
           '1 = limited what-ifs on deployed resources (rightsizing, idle shutdown), a qualitative design review, or an '
           'arbitrary design only through a manual workaround. 0 = this mode reports observed usage only.'),
    'C4': ('Accounting basis and scopes (carbon)',
           '2 = basis explicitly disclosed, location-based figures available, embodied (Scope 3 hardware) emissions included. '
           '1 = basis disclosed but location-based figures missing/undocumented, or embodied emissions or a material boundary '
           'element (e.g. PUE) omitted, or the basis depends on user choices. 0 = no carbon accounting, or basis undisclosed. '
           'NA = cost-only tool-mode.'),
    'C5': ('Transparency of method and uncertainty',
           '2 = method fully documented or open AND either quantitative uncertainty (ranges) reported or the signal is a '
           'metered billing record. 1 = method documented or open but point estimates without ranges, or reliant on '
           'user-supplied usage assumptions, or method only summarised. 0 = opaque.'),
    'C6': ('Data lag and resolution of observed data (this mode)',
           'Concerns a stream the mode observes after deployment. 2 = lag of at most 1 hour and sub-daily resolution. '
           '1 = lag of more than 1 hour and up to 7 days, or daily resolution. 0 = lag of more than 7 days or monthly '
           'resolution only. NA = the mode observes no data (design-time estimator or simulation). Thresholds match C1. '
           'Record whether the lag is a documented schedule or observed.'),
    'C7': ('Access requirements',
           '2 = student self-serve: usable by an individual student at no cost with no registration and no cloud account '
           '(public web tool or local open-source install). 1 = needs one of: a free third-party account or API key; the '
           "student's own cloud account with ordinary IAM permissions; or instructor provisioning documented as possible "
           '(IAM/billing-role grant, organisation opt-in). 0 = needs payer/management or billing privileges that cannot be '
           'delegated to a learner account, or a paid licence only. U = the decisive requirement is undocumented. '
           'Learner Lab (sandbox) entitlement is recorded separately as available / unavailable / unknown / not needed.'),
    'C8': ('Coverage of the seven assignment decisions (derived)',
           'Computed from the decision-coverage matrix for the tool-mode\'s primary signal. Each decision is coded '
           'E (explicit: every level is an input, or the deployed level is attributable), A (approximated: proxy input, '
           'at least half the levels, manual workaround, or aggregate-only attribution), Z (valid zero by construction: '
           'the signal correctly does not depend on the decision, e.g. carbon vs purchase option), N (not representable: '
           'fewer than half the levels and no proxy), U (unknown). Score S = count(E,Z) + 0.5 x count(A). '
           'C8 = 2 if S >= 6; 1 if 3 <= S < 6; 0 if S < 3; U if the U cells could move the code across a threshold. '
           'NA for cross-provider illustrations, which cannot represent an AWS assignment.'),
}

MATRIX_CODES = {
    'E': 'Represented explicitly: every level of the decision is an input that changes the signal, or (post-deployment) the deployed level is attributable in the signal.',
    'A': 'Approximated: a proxy input, at least half of the levels, a manual workaround, or aggregate-only attribution.',
    'Z': 'Valid zero by construction: the signal correctly does not depend on this decision (e.g. carbon does not depend on payment terms).',
    'N': 'Not representable: fewer than half of the levels and no proxy, or the component is outside the tool scope.',
    'U': 'Unknown: documentation does not settle the question.',
}
