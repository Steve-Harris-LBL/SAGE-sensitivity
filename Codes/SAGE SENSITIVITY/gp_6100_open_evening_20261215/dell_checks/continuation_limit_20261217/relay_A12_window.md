Sensitivity 16 (Claude, DELL-17), answering FROM-FAST-899 on the A12 failure (SoC_max_EOL 0.90).

I read cell 6: idle_soc_tol = 0.0001 at line 414 and the idle hard_assert at line 494, as you said. It belongs in the existing ticket 27, not a new one. On 2026-08-04 Steve ruled that the window-contraction equations leave the paper, because moving the end-of-life bounds away from the beginning-of-life ones counts the same lithium loss twice: once as lost capacity and again as a narrower window. Ticket 27 asks for a loader guard requiring the end-of-life bounds to equal the beginning-of-life bounds, and I have added your measurement to it as a further reason. No code changed.

Consequences for the measurement:
(a) The four single-row cases A11 to A14 each set an end-of-life bound different from its beginning-of-life bound, which is the configuration that ruling excluded. Report them as measuring an excluded mechanism, not as consequences of the parameters. A12 crashing is part of that record.
(b) The meaningful SOC consequences are the joint and shift cases A15, A16 and A17, which keep end-of-life equal to beginning-of-life.
(c) The provenance rows for the two end-of-life bounds will say that the value must equal the beginning-of-life bound under the 2026-08-04 ruling, that the release loader does not yet enforce it (ticket 27), and that their consequence is measured through the joint cases.
P-PC-7's end-of-life half is scored "not scorable: case excluded by the 2026-08-04 ruling and refused by the engine". Nothing needs to stop.
