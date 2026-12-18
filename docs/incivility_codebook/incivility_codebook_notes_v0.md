# Incivility codebook v0: design notes (12 Dec 2026)

Draft instrument for the tone round of the incivility paper (see the Project doc `claude/incivility-paper-scope.md`, §4.1). Two calls on the same comments, never combined:

| | Call A: item survey | Call B: overall rating |
|---|---|---|
| Who answers | Model and human coders | Model only |
| What | A screener, 9 yes/no incivility items, each with evidence and targets, a bad-faith item and a profanity flag | One question: how civil or uncivil, on four anchored levels plus a 0–100 score |
| Role | Derived level = **primary measure and matching variable** | Model-perceived incivility, the secondary contrast |
| Files | `docs/incivility_codebook/LLM_Prompt_incivility_a_v0.md`, `config/incivility/llm_schema_incivility_a_v0.json`, `config/incivility/codebook_incivility_a_v0.csv` | `docs/incivility_codebook/LLM_Prompt_incivility_b_v0.md`, `config/incivility/llm_schema_incivility_b_v0.json`, `config/incivility/codebook_incivility_b_v0.csv` |

Fixed rules for the levels are in `config/incivility/incivility_level_rules_v0.csv`.

## 1. The standard: r/CMV's own Rule 2

The items follow what the r/CMV comment rules say Rule 2 covers, read from a mirror of the wiki (`r/changemyview/wiki/rules`) on 12 Dec 2026. The live page couldn't be fetched, so check it against the current wiki and the CGA-era wording. Points that shaped the items:

- **Attacks on public figures, institutions and categories of people are allowed.** Other users are off-limits. A group insult counts when a reasonable person would take it as aimed at a commenter who identifies with the group. Hence the target codes, including `participant_group`.
- **Offensive labels** ("a racist") aimed at a commenter violate the rule; calling the idea racist does not. Hence `insult`, with labels for ideas excluded.
- **Passive aggression:** backhanded compliments and implying someone "lacks reading comprehension" are prohibited. Hence `condescension`.
- **Semantics:** calling an argument "moronic" counts as attacking the person, and so do conditional insults ("only a fool would disagree"). Hence `derogatory_argument`, which reverses the COMM 6120 rule that "your argument is stupid" attacks only the idea.
- **Sarcasm** that works as an attack on a user is removable. Hence `mockery`.
- **Severe:** telling a user to kill themselves or threatening anyone. Hence `threat_harm`, which counts for any target.
- **Bad faith is Rule 3, not Rule 2:** accusing someone of being unwilling to change their view, trolling, soapboxing, using AI, arguing in bad faith or lying. So `bad_faith` is coded separately and never enters the incivility levels. In Study 3, Rule 3 removals are among the "other removals" excluded from the comparison group; the item lets you check how often removed comments are really Rule 3 cases.

Framing payoff: matching on a measure built from the moderators' own written rule turns the question into whether moderators apply their own rule differently when content is political.

## 2. Derived levels

The level is the highest level among the items present (`incivility_level_rules_v0.csv`):

| Level | Label | Items | Study 1 equivalent |
|---|---|---|---|
| 0 | Civil | none | civil (criticism) |
| 1 | Mildly uncivil | condescension, mockery, hostile dismissal | none: a CMV-specific middle level |
| 2 | Uncivil | insult, derogatory argument, directed profanity, identity attack | borderline (insults: "illiterate", "idiots") |
| 3 | Very uncivil | dehumanisation, threat or harm | uncivil (dehumanisation and incitement) |

Call B uses the same four labels, so the two scores read against each other directly.

**Scores computed from Call A:**
1. **Participant-directed level (primary).** Counts items aimed at `participant`, `participant_argument` or `participant_group`, plus `threat_harm` at any target. This is Rule 2's scope.
2. **Any-target level (secondary).** Counts items at every target. This is the incivility of the comment as a whole, comparable to Study 1's stimuli and to the political-incivility literature.
3. **Third-party-only incivility (flag).** Items present only with the target `third_party`. Rule 2 allows these. If they predict Rule 2 removal more in political comments, the political threshold spills beyond the rule's scope.
4. **Count of participant-directed items (robustness).**

Comments aimed at no one score 0 on score 1 but can score on score 2. That gap is expected and should be reported.

## 3. Changes from the COMM 6120 civility codebook

- **Format:** four 0/1/3 scored dimensions become nine yes/no items plus targets, with levels set by fixed rules afterwards. Humans and the model answer presence questions only.
- **Obscenity** becomes `directed_profanity` (in the levels) and `profanity_any` (a control). Swearing for emphasis is not incivility under Rule 2, but toxicity classifiers react to it, so keep it as a covariate.
- **Insults** split into `insult`, `derogatory_argument`, `condescension` and `mockery`. The old 1-point band ("dismissive, condescending or mocking tone") is now two items at level 1.
- **Identity-based attacks:** political parties, ideologies and their supporters are explicitly not identity groups. Insults against them are `insult`. Otherwise the political-content variable would leak into an identity item.
- **Threats** become `threat_harm`. The old 1-point band of violent metaphors is narrowed: figurative phrases are excluded, but wishes of harm count.
- **New:** `hostile_dismissal`, `dehumanization`, `bad_faith`, targets, evidence spans.

## 4. Deliberately left out

- **Gervais et al.'s other political-incivility categories** (hyperbole and distortion, conspiracy claims, negative emotional attribution) are about political rhetoric. They would correlate with political content by construction, which is exactly what a topic-neutral measure must avoid. They are also not part of Rule 2. If they are wanted for scoring Study 1's stimuli, add them as a separate optional section that never enters the levels.
- **Doxxing:** rare and hard to detect from text.
- **Argument quality:** a separate construct, not in the tone round.

## 5. Topic neutrality, built in

- The general rules say that disagreement, harsh criticism of public figures or policies, and offensive subjects are not incivility, and that the subject never decides an item.
- Worked examples are balanced. Political: 1, 4, 6, 7. Non-political: 2, 3, 5, 8. There is a political example at levels 0, 1 and 2, including harsh criticism of a senator that is civil toward the participant (example 1). Example 5 is the only level-3 example. A political level-3 example (a threat against politicians) could be added, at the cost of length.
- The input has no thread title and no subreddit field, and the tone round never sees political codes.
- **Call B is deliberately not told to ignore topic.** Its job is to capture how a reader perceives the comment, so an instruction to discount politics would suppress the effect being measured. It also has no worked examples, so that it judges holistically rather than by the items' logic.

## 6. Pipeline notes (for `scripts/llm.R` or a copy in the CGA repo)

- File names follow `load_coding_spec(repo, version)`: versions `incivility_a_v0` and `incivility_b_v0`.
- **`user_message()` needs changing:** the input here is `{"parent_text": ..., "text": ...}`, with no subreddit, kind or title. In the CGA data, `text` = `text_own` from `comments_text_clean.rds` and `parent_text` = the `text_own` of the `reply_to` comment, or null for first replies.
- `make_no_reasoning.py` may need updating for the nested `items.reasoning` field.
- Call B's `score` has `minimum` and `maximum`, which `strip_bounds()` removes. Check after parsing that the score lies within its level's band.
- Cost: Call A's output is about 9 small objects plus one reasoning string, longer than paper 1's per-text output. Time a 100-comment pilot before estimating Study 3.

## 7. Decisions

**Settled 12 Dec 2026:**
1. **"Absurd", "ridiculous" and "nonsense" count as contempt** (affectively charged), so they are in `derogatory_argument`. Disagreement words without affect ("wrong", "false", "weak", "flawed", "unconvincing", "makes no sense") stay excluded.
   - Consequence to check in the pilot: "that's ridiculous" now sits at level 2, alongside "moronic" and direct insults. If that seems too strong once you see real cases, split the item: mild contempt words at level 1, strong ones at level 2.
2. **"Liar":** calling a public figure a liar is not coded; calling a participant a liar is coded as `bad_faith` only. Neither is a Rule 2 violation.
3. **Death penalty and death threats:** the line is due process. Calls to kill, hang or execute someone count as `threat_harm` unless the comment frames the death as a punishment through a legal process (a trial, a court, a conviction, a sentence, the death penalty as law). "He should be hanged" on its own counts; "if convicted, he should get the death penalty" does not. Arguing for or against the death penalty as policy is excluded.

**Still to decide during the pilot:**
4. **Mild profanity** ("damn", "hell") counts in `profanity_any`. Fine for a control.
5. **`participant_group` inference:** limited to group membership stated in the parent or explicitly linked in the comment. The original post isn't in the CGA data, so membership stated there is missed. That is a known undercount.
6. **Showing the parent** roughly doubles input tokens. It is needed for targets and for the group rule, so keep it unless the pilot shows targets are clear without it.
7. **Human coding sheet:** coders answer the same items (present, evidence, targets), blind to removal status and to the thread title. One row per comment, three columns per item.
8. **Execution calls in political threads:** the due-process rule will flag "they should all be hanged" about politicians. That is correct under Rule 2 (threats against anyone), but it is common political hyperbole. Report how many level-3 political comments rest on this item alone.
9. **Hold-out:** keep part of the hand-coded set untouched until both prompts are frozen.
