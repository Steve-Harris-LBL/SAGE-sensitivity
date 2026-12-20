# Calendar-shape test: where it stands (for Steve, Sunday morning 4 October 2026)

DELL-17, Sensitivity 11 (Claude). Written Saturday night at 22:58 and updated as the run proceeds; the last section says when.

## What you need to know first

The calendar-shape fleets are running on DELL. They started Saturday at 22:50. Nothing was killed or slowed on the Asus, where
the 710-fleet validation continues and is still due Monday afternoon. Please leave DELL on and plugged in. If DELL restarts, the
run stops and does not start again by itself; the restart command is in STATUS.md beside this file.

No result has been looked at, and none will be until every fleet has been attempted. That was fixed in writing before the start.

## What I decided without you, for you to overrule if you wish

1. I added 12 fleets to the 104 that were planned, so the test is 116 fleets. They change the calendar-loss scale by the same two
   factors as the shape changes (0.8 and 1.25), inside its ruled range. Without them the test could say that a shape change is
   larger than a tenth of a year, and could not say how large it is beside the input that leads the ranking. They run last. If you
   do not want them, they can be left out of the paper and they cannot affect the other 104.
2. DELL runs three fleets at a time. I measured that this costs each fleet almost nothing, and one core stays free.

## What was checked before the start

The modified code with every new setting at its neutral value gave exactly the same fleets as the unmodified simulator, in both
price scenarios, and the Asus reproduced DELL's fleets byte for byte. A changed case (all four settings at 1.25) is also identical
on the two machines. The Asus independently verified the final design and read the scoring code and found no defect. All of these
were five-module test fleets or code checks.

## What you need to decide, when you are up

1. Who holds the pen on the companion manuscript. You told me to take over the calendar-shape run. I have not touched the two live
   documents, and I will not write them without telling you first. If I am now also the author, then I am no longer the independent
   reviewer, and the paper needs another second reader (the Codex session could take that role).
2. Whether the 12 added fleets stay (item 1 above). Saying nothing keeps them.

## One thing I noticed that is not mine

A Codex session started a sodium-electrode computation on DELL at about 22:45 Saturday. I did not touch it. My fleets run at lower
priority, so they give way to it, and they run about 17% slower while it is active.

## Latest state

01:20 Monday: all 116 fleets finished at 01:14 with none failed, the checks before scoring passed, and the frozen scoring code has run.

The result is that the calendar curve's shape matters. Changing the curve's time exponent by the same factor as the calendar-loss scale changes service life by about as much as the
calendar-loss scale does, and at the reference setting slightly more (4.0 to 5.3 years). The clock setting matters about half as much, and the two slope settings much less. At
the cool, low-loss setting every module lasts past 25 years in every variant, so service life within the horizon does not change, though final state of health does.

So the paper's ranking is conditional on the shape of Gasper's calendar curve, and the time exponent belongs beside the calendar-loss scale as an influential assumption. The
sentences for this outcome were written before the runs. How strongly it enters the abstract and conclusions is your decision. The Asus has been asked for an independent check of
the scoring.
