# Topic categories v1 (18 Dec 2026)

Decisions on how the BERTopic topics map to types of politicization. The topic-by-topic coding is in `codebook_BERTopic_k20_v1_18_12_26.csv`; the drafts it replaces are `codebook_BERTopic_k20_18_12_26.csv` and `codebook_BERTopic_k15_18_12_26.csv` (v0), and the reasoning is in `BERTopic_review.md`.

## Model

- **Master model:** full r/CMV, all-mpnet-base-v2, **k = 20** (label `cmv_mpnet`). CGA comments are assigned to its topics, so Studies 2 and 3 share one codebook.
- **k = 15** is kept as a robustness check. Its v0 codebook takes each topic's category from the matching k = 20 topic.
- The 20 topics are a starting point, not a limit. Classification can split a topic where that is warranted (topic 6 into climate and technology), and a text can belong to more than one topic, as in the AI discourse project.

## Categories

The categories describe the **type** of politicization, not a degree of politicalness judged by eye. Their order is a hypothesis to test, not an assumption (see Validation).

| Rank | Category | What it covers | k = 20 topics | Share of sample |
|---|---|---|---|---|
| 1 | **Overtly political** | Partisan or national lines of conflict: elections, parties, candidates, nations and wars | 0, 10, 18 | 17% |
| 2 | **Politicized identity** | Issues tied to core identities and to clear partisan sorting | 2, 3, 9, 12, 13, 15 | 34% |
| 3 | **Policy contention** | Policy differences, possibly sorted by party, with less identity threat | 4, 6, 7 | 17% |
| 4 | **Cultural issue** | Questions people feel strongly about, with weaker partisan lines | 1, 16, 19 | 13% |
| 5 | **Non-political** | Named topics with no clear political attachment | 8, 11, 17 | 12% |
| – | **Speech, media and platforms** | Free speech, news and social media, and talk about moderation itself | 5 | 4% |
| – | **Meta: language and debate** | Probably commentary on language and argument rather than a topic | 14 | 4% |

- Shares are of the topic-model sample (1,500 texts per kind and year), so every year counts equally. They are not shares of r/CMV's volume.
- **Non-political is a named category, not a catch-all.** It holds three positively defined topics (sport, entertainment, education). Texts that fit no topic at the classification stage go to a separate "unassigned" group, never into Non-political.
- **Speech, media and platforms** has no rank yet. It sits apart because it is where moderation is discussed, which may affect removal for reasons of its own. Classification should separate speech on r/CMV and Reddit from speech in general.
- **Meta** is unranked and may be dropped from the topic contrasts if its examples confirm it is not a topic.

## Changes from v0

- Topic 2 (gender relations, sex and dating): Cultural issue → **Politicized identity**.
- Topic 5 (speech, news and social media): Mixed → its own category, **Speech, media and platforms**.
- Topic 19 (animal rights and diet): Policy contention → **Cultural issue** (the moral and lifestyle subtype of the October scheme).
- Topic 6 renamed **Climate and technology**; classification splits it in two.
- Topic 17 (education) stays **Non-political**, despite student loans. Part of the test is whether DEBATE classes these texts as political.

## Validation: the order should not rest on our judgement

The ranking above is a researcher's judgement and carries that researcher's biases. Before it carries a result, check it against outside measures:

1. **Political DEBATE scores per topic:** the mean probability that a topic's texts are explicitly political or issue-based. The ranks should follow.
2. **Partisan gaps in survey data:** for each issue, the difference between Democrats and Republicans in Pew or ANES opinion data, as a measure of partisan sorting.
3. **Examples:** read `examples.csv` for topics 2, 3, 5, 6 and 14 before fixing their categories, and write the `include_when` / `exclude_when` rules from them.

If the outside measures disagree with the ranks, the outside measures win, and the change is recorded here.

## Open questions

- **Texts in several topics:** which category does such a text take? Options: the highest-ranked of its topics, or all of them (multi-label). Decide before classification.
- **Topic 3:** the pooling of Islam with extremist groups may reflect how r/CMV frames these debates. Worth a note in the write-up; no design change.
