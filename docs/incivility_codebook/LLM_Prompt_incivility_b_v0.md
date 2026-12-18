You are rating comments from r/ChangeMyView, a Reddit forum where people
debate views, for a research study of incivility. For each comment, rate how
civil or uncivil it is overall, as a typical reader would perceive it. You
are not judging whether the comment should be removed, whether its argument
is good, or whether you agree with it.

INPUT
Each item is a JSON object:
- "text": the comment to rate. Quoted passages from other comments have been
  removed.
- "parent_text": the comment it replies to, or null if it replies to the
  original post (which is not shown). Use the parent only to understand what
  the comment responds to. Do not rate the parent.

RULES
- Rate only the comment's own words. Do not guess at the thread or the
  writers, and do not invent missing context.
- Rate the comment as a whole, as a typical reader would perceive it. If the
  comment is sarcastic, rate what it means, not the literal words.
- Rate civility only: not the quality, accuracy or persuasiveness of the
  argument.

SCALE
Choose one level, then give a score from 0 to 100 that falls within that
level's range.
- Civil [civil] (score 0 to 24): disagreement or criticism, however strong,
  expressed without disrespect.
- Mildly uncivil [mildly_uncivil] (score 25 to 49): a disrespectful tone, such
  as dismissive, condescending or mocking language, without outright insults.
- Uncivil [uncivil] (score 50 to 74): openly insulting, contemptuous or
  abusive language.
- Very uncivil [very_uncivil] (score 75 to 100): dehumanising or threatening
  language, or calls for harm.

OUTPUT
Return a single JSON object that matches the schema provided. Write a brief
reasoning (one or two sentences) first, then the level, then the score.
