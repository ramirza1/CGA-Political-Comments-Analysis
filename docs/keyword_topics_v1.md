# Keyword topics v1 (22 Dec 2026)

Revises `keyword_topics_v0.md` after the first hand check (`keywords_wave_1_review.md`).
Dictionary: `config/topics/topic_keywords_v1.csv` (29 topics). Scripts: `9b_keyword_topics.py` (tagging), `9c_moderation_by_topic.py` (rates).

## Topics

Categories and ranks are those of `topic_categories_v1.md`. **Bold** topics are new or redefined.

| Category | Topics |
|---|---|
| 1 Overtly political | Elections, parties and politicians; Nations and geopolitics; **Israel-Palestine**; **Other international conflicts (Russia-Ukraine, Iran)** |
| 2 Politicized identity | Immigration; Feminism, sexual violence and consent; Gender identity and LGBTQ; Race and racism; Abortion; Policing and criminal justice; Guns; Islam and Muslims; Extremism, protest and political violence |
| 3 Policy contention | Economy, work and taxes; Climate and energy; Technology and AI; Health and healthcare; Drugs and alcohol; Driving and transport; **Local politics**; **Other policy and regulation** |
| 4 Cultural issue | Dating and relationships; Mental health and suicide; Religion and theology; Animals and diet |
| 5 Non-political | Sport; Entertainment and media; Education |
| Speech, media and platforms | Speech, news and social media |

## Matching rules

As v0: one **strong** term, or two different **weak** terms, tags a topic; a text can carry several topics. The `tier` column has three new values:

- **ignore:** phrases blanked out before that topic's terms are matched ("dating back", "thought police", "bad actors").
- **fold_into:** the topic is dropped from a text that also carries the topic named in `term`.
- **keep:** terms that stop the fold.

## Changes from v0

| Topic | Change | CGA comments, v0 → v1 |
|---|---|---|
| Gender identity and LGBTQ | "pronoun(s)" to weak (grammar sense); preferred/gender/neo pronouns, they/them, misgender* strong | 7,514 → 7,366 |
| Policing | ignore "thought/speech/tone/language/grammar/moral/word/fun police" | 6,091 → 6,048 |
| Guns | "ammo" and "ammunition" are one weak term | 3,947 → 3,916 |
| Drugs | "decriminaliz*" to weak and merged with "legaliz*", so the pair alone cannot tag the topic | 1,541 → 1,514 |
| Transport | "driving", "driver(s)" to weak; driving test/licence/laws/age/lessons strong; ignore "driving force/factor" | 1,654 → 1,125 |
| Dating | ignore "dating back/from" and carbon dating | 2,147 → 2,135 |
| Entertainment | "actor(s)" to weak; ignore "bad/state/political/rational... actor"; "voice actor" strong | 3,196 → 2,967 |
| Feminism | insult-like terms to weak: incel, rapist, pedophile; "rape" and "pedophilia" stay strong | 5,925 → 5,326 |
| Mental health | insult-like terms to weak: "mentally ill", "autistic"; "autism" stays strong | 2,703 → 2,527 |
| Education | "education*" to weak; education system/policy and public/sex education strong. "Educate yourself" and "educated" were never matched and are left out | 5,705 → 4,824 |
| Race | "profiling" added as weak ("racial profiling" was already strong) | 11,576 → 11,582 |
| Religion | "circumcis*" added as strong | 4,388 → 4,835 |
| Health | "circumcis*" added as strong | 5,034 → 5,448 |
| Israel-Palestine | new; split from International conflicts | 707 |
| Other international conflicts | what remains: Russia-Ukraine and Iran | 1,428 → 656 |
| Extremism | folds into Israel-Palestine, except domestic extremism (below) | 3,143 → 3,067 |
| Speech | folds into Israel-Palestine | 5,245 → 5,208 |
| Local politics | new: mayor, city council, school board, local government, zoning, HOA, property tax | 274 |
| Other policy and regulation | new: gambling, lottery, deregulation, antitrust, government regulation | 392 |

Comments with no topic: 42.0% → 42.5%.

- **Extremism and Israel-Palestine.** A text about both counts only under Israel-Palestine, unless it names domestic extremism or protest: Palestine Action, campus protests, antifa, January 6, neo-Nazis, white nationalism and similar (the `keep` rows).
- **Speech and Israel-Palestine.** Folded without exceptions: the speech topic is meant for free speech as a domestic issue.
- **"Jews" and "Jewish" are no longer weak terms.** Next to "genocide" they mostly signal the Holocaust: 40 of the 64 CGA comments with both also mention the Holocaust, Nazis or Hitler.
- **Circumcision counts under both religion and health.** Debates about it are hard to separate from religion even when a comment gives only medical arguments.
- **Other policy and regulation is on trial.** It is noisy ("gambling" is often a metaphor); the next precision check decides whether it stays.

## Checks, wave 2

The first two files are written by `9b`, the third by `9a`, to `measures/local/` (text, so local only), with a new random seed and the thread title for context. Existing check files are never overwritten.

1. **Precision:** `check_keyword_precision_wave_2.csv`, 150 comments: 10 for each of the 11 topics at 70% or below in wave 1, plus Israel-Palestine, other conflicts, local politics, and other policy and regulation. In `fit`, write one of:
   - **focal:** the comment is about this topic;
   - **invoked:** the topic is used as a frame or example for another point;
   - **passing:** mentioned in passing;
   - **wrong sense:** the matched word means something else. Only these are keyword errors.
2. **Missed topics:** `check_keyword_missed_wave_2.csv`, 100 comments of 20+ words that carry no topic. Write the topics each should have in `your_topics` and any term that would have caught it in `missing_keywords`. This finds gaps; it does not estimate overall recall.

3. **Rule 2 notices:** `check_rule2_notices_wave_2.csv`, 100 removals with readable text; usernames are replaced by [user]. Columns to fill:
   - `is_rule2_removal` (yes / no): does the notice really announce a Rule 2 removal?
   - `should_be_removed` (yes / no): your own judgement;
   - `civility_rating`: civil / borderline civil / borderline uncivil / uncivil;
   - `note`.

## Limits

Those of v0 still hold. In particular, keywords cannot tell a focal topic from one that is invoked or mentioned in passing; that is for the classification stage. Two different insult-like weak terms can still tag a topic together ("sexist incel").
