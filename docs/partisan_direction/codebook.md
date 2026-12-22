# Partisan direction: codebook v0 (22 Dec 2026, draft for the author to edit)

**Question it serves:** at the same incivility, are comments critical of Republicans removed more or less often than comments critical of Democrats? Exploratory in CGA, planned for Study 3 (`measurement_and_analysis_plan.md` §5).

Applies to comments of type `partisan` (`10a`): those that name a US party, political camp or national politician. Naming a side is not taking one; this codebook finds out which it is.

## Fields

| Field | Values |
|---|---|
| `left_side` | critical / supportive / mixed / neutral / not_mentioned: how the comment evaluates Democrats, liberals and the left |
| `right_side` | the same for Republicans, conservatives and the right |
| `criticized` | elites / supporters / both / none: politicians and the party, or the people who back them |
| `labels_user` | true / false: does it assign a side to another user in the discussion? |

Full definitions and rules: `LLM_Prompt_partisan_direction_v0.md`. People and the model use the same ones.

**Derived for analysis:** anti-Republican only, anti-Democrat only, against both, supportive only, no evaluation.

## Why the extra two fields

- **`criticized`:** insulting politicians is outside Rule 2, while attacking a side's *supporters* may reach users who belong to it. Study 1's items mostly targeted the political out-group.
- **`labels_user`:** "typical Trump supporter" aimed at another user is partisan and may break Rule 2. It could drive a gap by itself, so results should be shown with and without these comments.

## Choices for the author

1. **Politicians count as their party** (Trump as right, Sanders as left), even when the criticism is personal. Alternative: a separate category for politicians.
2. **Ideology labels count as sides** (liberal, conservative, leftist). Stricter: parties only, closer to Study 1 but far fewer comments.
3. **Criticizing one side is not supporting the other.** Keeps "anti" and "pro" apart; expect few "pro".
4. **Policy criticism counts only if tied to a side.**
5. **The parent comment is shown,** to resolve "they". It is not coded.

## Order of work

1. Edit this file and the prompt together, before any coding. If the rules change later, name the new version v1.
2. `12a --hand-sample`: 150 CGA comments, a third each naming a party, a camp or only a politician. Code them in `measures/local/partisan_direction_hand.csv`.
3. `12a --classify --only-hand-sample`, then `--agreement`. As in the AI project, aim for agreement above 0.6 (kappa and macro-F1) before going on.
4. `12a --classify --roles final`: all partisan final comments in CGA (cents).
5. Study 3 comments only after checking the IRB protocol and Reddit's terms, since the text goes to an outside service.

## Limits

- Hand codes are one person's reading, by someone with their own politics. As with incivility, they are a comparison, not the truth. This is a good job for the second rater.
- The model may itself read criticism of one side more readily. Compare its errors by side in `2_confusion.csv`.
- The writer's own politics are not coded, and moderators' are unknown.
