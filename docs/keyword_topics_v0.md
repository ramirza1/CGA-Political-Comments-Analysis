# Keyword topics v0 (18 Dec 2026)

**Superseded by `keyword_topics_v1.md` (22 Dec 2026).**

The BERTopic run (full r/CMV, k = 20) is the inductive step: it shows what r/CMV discusses. Keyword topics turn
that into a transparent, fast measure that can tag every comment in the Study 3 window and every CGA comment.
Dictionary: `config/topics/topic_keywords_v0.csv`. Scripts: `9b_keyword_topics.py` (tagging), `9c_moderation_by_topic.py` (rates).

## Topics

26 topics, following the k = 20 topics and splitting those that mix distinct issues. Categories and ranks are those
of `topic_categories_v1.md`.

| Category | Topics (k = 20 source) |
|---|---|
| 1 Overtly political | Elections, parties and politicians (10); Nations and geopolitics (0); International conflicts (18) |
| 2 Politicized identity | Immigration (0); Feminism, sexual violence and consent (2); Gender identity and LGBTQ (9); Race and racism (12, plus slavery from 3); Abortion (13); Policing and criminal justice (15); Guns (15); Islam and Muslims (3); Extremism, protest and political violence (3) |
| 3 Policy contention | Economy, work and taxes (4); Climate and energy (6); Technology and AI (6); Health and healthcare (7); Drugs and alcohol (7); Driving and transport (7) |
| 4 Cultural issue | Dating and relationships (2); Mental health and suicide (1); Religion and theology (16); Animals and diet (19) |
| 5 Non-political | Sport (8); Entertainment and media (11); Education (17) |
| Speech, media and platforms | Speech, news and social media (5) |

- **Dropped:** the meta topic (14, language and debate). Its words (argument, evidence, source) are in almost every r/CMV comment.
- **Uncertain placements, kept for now:** Immigration, Guns, Technology and AI, Driving and transport.

## Matching rules

- Text: `5c`'s cleaning (quoted lines, links, user names and markdown removed), lower-cased; whole words only; stems and phrases allowed (`immigra\w*`, `gun control`).
- A topic is tagged when any **strong** term appears, or at least **two different weak** terms do.
- **Weak terms** are (a) ambiguous alone (vote, party, race, black, game, god, drive) and (b) words that double as insults (racist, nazi, fascist, sexist, misogynist, homophobic, bigot). Rule (b) keeps a topic from being tagged on an insult alone, which would tie the topic measure to incivility, the thing being explained.
- Generic words from the topic model's top terms (man, woman, life, work, country, state, government) are left out.
- A text can carry several topics, and counts once in each. Comments with none are "No topic", never Non-political.

## Checks before reading the rates

1. **Precision:** `measures/local/check_keyword_precision.csv`, 10 random tagged comments per topic with the words that matched. Mark `correct` (y/n). Terms that misfire move to weak or out.
2. **Recall:** `check_keyword_recall_texts.csv`, 100 random comments. Write the topics each should have in `your_topics` before opening `check_keyword_recall_key.csv`, which holds ours.
3. **Rule 2 notices:** `check_rule2_notices.csv` (9a), 100 notices and the comments they reply to. Mark `is_rule2_removal`.

## Limits

- **Granularity.** A topic model can always be cut finer (AI alone split into 10 to 15 policy topics in the AI discourse project). These 26 topics show the flavour of politicization, not a complete map.
- **Keywords miss implicit content** (a comment about "the bill" in a thread about abortion). The thread-level columns in `9c` (the topics of a comment's thread) partly address this; classification comes later.
- **Short comments** often carry no topic; `9c` reports rates for all comments and for those of 20+ words.
- Removed comments whose text was not archived cannot be tagged; `5_monthly_counts.csv` shows how many.
