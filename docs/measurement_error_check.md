# Measurement-error check (22 Dec 2026)

**Question:** how much of a political gap in removals could come from a noisy incivility measure alone, with moderators treating every comment the same? Script: `scripts/10c_measurement_error.py`. Background: `measurement_and_analysis_plan.md` §3a and the author's own derivation for the yes/no case.

## What it reports

| Table | Read it as |
|---|---|
| `1_false_gap.csv` | At each assumed quality of the measure: the gap we observe, the gap noise alone would give (`false_gap`), and what is left (`corrected_gap`, with a 95% interval) |
| `2_tipping_point.csv` | How poor the measure would have to be for noise alone to explain the whole gap (`tipping_reliability`), and where the corrected gap stops being clearly different from zero |
| `3_reliability.csv` | How good the measures plausibly are, judged from how well they agree |

**Reading a result.** Suppose the tipping point is 0.35 and the evidence puts the measure's reliability at 0.6 or above. Then noise alone cannot explain the gap. If the tipping point is 0.75, it could.

## The three unknowns

- **Reliability:** the share of the score's variation, among comments of one type, that is true incivility. 1 is perfect, 0 is useless.
- **Lean:** how much too harshly the measure scores political comments, in SD. Tried from −0.2 to 0.2.
- **Shared cues:** how far moderators react to the same surface features that mislead the measure, such as swearing aimed at nobody. Tried at 0, 0.25 and 0.5. This one *reduces* the false gap, because what looks like error in the measure then does help explain removals.

## Limits

- Reliability is never observed. `3_reliability.csv` gives a lower bound only if the measures' errors are unrelated. Measures that share blind spots agree too well and look more reliable than they are.
- The hand ratings come from different pairs, so reliability is judged across threads. Within a pair it is probably lower, since comments in one thread are more alike. Take the lower end of the plausible range.
- Errors are assumed to be roughly bell-shaped and equally large for every type.
- The corrected gap leans slightly towards zero, as any logit coefficient does when part of what drives the outcome is unmeasured.
- It covers noise in the incivility measure, not errors in the topic keywords.

## Check of the formula

`--check` simulates 400,000 pairs with no enforcement gap in eight situations. The largest difference between the fitted false gap and the formula was 0.010 (log odds), about the size of the simulation's own noise.

---

**The derivation follows. Stop here if you are still working it out by hand.**

---

## Derivation

Within a pair, let *U* be a comment's true incivility, *S* its score, and *T* = 1 for the political type.

1. Political comments are truly less civil by δ, and scored too harshly by *m*: the mean of *U* is δT and the mean of *S* is (δ + m)T. So the score difference we can see is d = δ + m.
2. Within a type, *S* varies with variance 1, of which a share λ (the reliability) is true incivility.
3. Moderators respond only to *U*: log odds of removal rise by *b* per unit of *U*, with no term for *T*.
4. We condition on *S*, not *U*. The best guess of *U* given the score is
   E(U | S, T) = δT + λ(S − dT) = λS + (δ − λd)T.
5. Removal therefore follows b·λ·S + b(δ − λd)·T, up to a common shrinking factor. The score's coefficient is bλ and the type's is b(δ − λd).
6. Dividing one by the other removes both *b* and the shrinking factor:

   > false gap = slope × [ (d − m) / λ − d ]

With no lean this is slope × d × (1 − λ) / λ: how strongly removal follows the score, times how much the groups differ on it, times how noisy it is. The yes/no formula has the same structure: (r₁ − r₀) is the strength, and the difference in predictive values is what is left of the incivility gap after conditioning on the measure.

**Shared cues.** If moderators also respond to the measure's error, with strength *c* relative to true incivility, replace λ by k = λ + c(1 − λ).

**Tipping point.** Set the false gap equal to the observed gap (no lean, nothing shared) and solve for λ: λ* = d / (d + gap / slope). It exists only when the gap and *d* have the same sign: noise cannot make a type look over-removed if that type scores as *more* civil.
