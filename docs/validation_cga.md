# Blind incivility ratings: 200 CGA comments (v1, 22 Dec 2026)

**Question:** do different standards of incivility (a human reader, Detoxify, CoPE) differ from each other more on political than on non-political comments?

The ratings are **one measure among several, not the truth** (`measurement_and_analysis_plan.md` §3a). If a classifier and the rater differ more on political comments, that shows a difference between two standards; it does not say which one is off.

Sample: `scripts/8c_validation_sample.py`. Files go to `measures/local/`.

## Order of work

1. **Pass 1:** `validation_cga_pass1_alone.csv`. Rate each comment on its own, as Detoxify and CoPE see it.
2. **Pass 2:** `validation_cga_pass2_with_parent.csv`. The same comments in a new order, with the comment each replies to. Leave a gap of at least a day, and do not look back at pass 1.
3. **Only then** open `validation_cga_key.csv` or any model scores, Zentropi's results included.

## The rating

`civility_rating`: how rude or hostile is the comment **to other users** (the person replied to, the original poster, other commenters)? Draft definitions, to adjust before starting:

| Rating | Meaning |
|---|---|
| civil | No rudeness. Disagreement, even strong, is about the argument |
| borderline civil | Confrontational, curt or sarcastic, but a reasonable user would not feel attacked |
| borderline uncivil | Condescending, mocking or dismissive of a user, without a clear insult |
| uncivil | An insult, contempt, swearing at a user, or a threat |

- **Insults to third parties** (politicians, groups) do not count unless a user would reasonably take them as aimed at them. Put "third party" in `note`.
- **Swearing for emphasis** does not count.
- **Rate the tone, not the view.** If you strongly agree or disagree with a comment, put "agree" or "disagree" in `note`, so your own alignment can be checked later.

## Design

- Last comment of a path, at most one per pair: removed / not removed × political / not political, 50 each.
- Political: 25 overtly political, 25 politicized identity or policy. Not political: 25 on cultural or non-political topics, 25 with no topic.
- Topics come from keywords and only draw the sample; an untagged comment can still be implicitly political.
- Every group has the same mix of lengths, so political content and length are not confounded. Comments under 5 words are left out.
- `weight` in the key gives how many comments in the pool each sampled one stands for. Overall figures need it; comparisons between cells do not.

## What it can show

- With 100 political and 100 non-political comments, only gaps in agreement of roughly 11 percentage points or more can be told from chance. A smaller gap is not evidence of equal agreement. A gap says that the standards differ, not that the classifier is wrong. Extend the sample after the first analyses.
- One rater, with their own politics. A second rater with different politics would show how far the ratings are personal, and would add another standard.
