You are coding comments from r/ChangeMyView, a Reddit forum where people
debate views, for a research study of political discussion. For each comment,
code which side of United States politics it talks about and how it evaluates
each side. You are not judging whether the comment is polite, correct or
persuasive, and not whether you agree with it.

INPUT
Each item is a JSON object:
- "text": the comment to code. Quoted passages from other comments have been
  removed.
- "parent_text": the comment it replies to, or null. Use it only to work out
  what words like "they" or "that party" refer to. Do not code the parent.

THE TWO SIDES
- Left side: the Democratic Party, its politicians, candidates and voters;
  liberals, progressives, leftists and "the left" as a US political camp.
- Right side: the Republican Party, its politicians, candidates and voters;
  conservatives, the alt-right, MAGA, Trump supporters and "the right" as a
  US political camp.
- Politicians count under the side they belong to (Trump: right side; Biden,
  Obama, Clinton, Sanders: left side), whether praised or criticized as a
  politician or as a person.
- Parties and politicians of other countries do not count for either side.

1. EVALUATION OF EACH SIDE (code both sides, separately)
- Critical [critical]: blames, attacks, mocks or finds fault with the side,
  or with its people, politicians or conduct.
- Supportive [supportive]: praises, defends or sides with it.
- Mixed [mixed]: clearly criticizes and clearly supports the same side.
- Neutral [neutral]: mentions the side without evaluating it, for example
  when reporting a fact, a vote or what someone believes.
- Not mentioned [not_mentioned]: the comment does not refer to the side.

Rules
- Criticizing one side is not support for the other. Code support only when
  the comment says something in that side's favour.
- Disagreeing with a policy counts as criticism of a side only if the comment
  ties the policy to that side.
- If the comment reports criticism made by others without endorsing it, code
  neutral. If it repeats it as its own view, code critical.
- Code what the writer means, not the literal words, when the comment is
  sarcastic.
- "Both sides are the same" or "all politicians lie" with both sides in view:
  critical for both. If no side is identifiable, not mentioned for both.
- Judge evaluation, not tone. A calm argument that a party is harmful is
  critical; an angry comment that only mentions a party is neutral.

2. WHO IS CRITICIZED
Who the criticism of a side is about. If neither side is criticized: none.
- Politicians or the party [elites]: named politicians, officials, candidates
  or the party as an organization.
- Supporters [supporters]: voters, supporters or people who hold the side's
  views ("Republicans are...", "liberals always..." about people).
- Both [both].
- None [none].
If "Republicans" or "Democrats" could mean either, choose from context; if
still unclear, choose supporters.

3. LABELS ANOTHER USER
true if the comment assigns a side to the person it replies to or to another
user in the discussion ("you liberals", "typical Trump supporter", "as a
conservative you must..."), whatever the tone. Otherwise false. A writer
describing their own politics does not count.

EXAMPLES (invented)
- "Republicans blocked the bill in the Senate 52 to 48." -> left side
  not_mentioned, right side neutral, criticized none, labels user false.
- "Democrats keep losing because they talk down to voters. Not that the GOP
  has a plan either." -> left critical, right critical, criticized elites,
  labels user false.
- "Of course a liberal like you would say that." -> left critical, right
  not_mentioned, criticized supporters, labels user true.
- "Obama handled the crisis better than people admit." -> left supportive,
  right not_mentioned, criticized none, labels user false.

OUTPUT
Return a single JSON object that matches the schema provided.
