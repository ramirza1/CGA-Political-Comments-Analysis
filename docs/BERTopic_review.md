# Review of BERTopic runs

The goal here is to generate a set of keywords and topics that we can use to define political content. This informs political classification across all model runs, although for robustness we have the same BERTopic run applied to the Conversations Gone Awry (CGA) dataset. 

## Full run (r/CMV full dataset, all-mpnet-base-v2)

### Sample

1,500 comments and 1,500 submissions (posts) from each year, 2013-2026

texts_read': 20391161, 'bot_or_mod': 1867645, 'too_short': 4205037, 'discovery_half': 7158925, 'cleaned': 121591, 'too_short_after_cleaning': 1866, 'duplicates': 259, 'drawn': 42000

The whole forum is 20,391,161 texts collectively. Of which 1,867,645 are bot or moderator texts, 4,205,037 are too short (less than 20 words).

7,158,925 texts are in the 'discvery half' that we sample from, 121,591 cleaned, left with final sample fo 42,000 for topic modelling (over 14 years of data).

Given the data - it would be interesting to see a subset of how words are changing over time - but that is not the focus of the analysis here.

### Clustering metrics

| k     | silhouette | npmi  | diversity | stability |
|-------|------------|-------|-----------|-----------|
| k= 10 | 0.390      | 0.258 | 0.80      | 0.99      |
| k= 12 | 0.398      | 0.280 | 0.79      | 0.97      |
| k= 15 | 0.391      | 0.277 | 0.76      | 0.93      |
| k= 20 | 0.407      | 0.276 | 0.75      | 0.82      |
| k= 25 | 0.416      | 0.288 | 0.73      | 0.79      |

k - the number of clusters

silhouette score - measures how tightly a datapoint fits inside its own cluster compared to the nearest other cluster (separation) - higher values mean cleaner, better separated clusters. ~0.4 score is 'fair' - it means there are overlapping themes. 

npmi (normalized pointwise mutual information) - how strongly words co-occur in text corpus compared to random chance. -1 would be the words never appearing together, 0 would be random chance, and +1 would mean the words always appear together. A score of ~0.25 is coherent for open-ended text as words typically never co-occur together.

diversity - the share of distinct words amongst all topics' top words. Take top 25 terms, pool across topics, and divide the number of distinct terms by the total. ~70-80% of terms are distinct, suggesting topics are largely distinct. 

stability - measures how much runs agree with the texts that belong together, for each k, runs k-means three times on the embeddings with different seeds. Uses Adjusted Rand Index (ARI) to compare runs - measures how similar runs are, after substracting agreement you'd expect by random chance. Clusters above 0.85 are highly stable, and clusters above 0.75 are valid and stable.

Across clusters, we see that themes slightly overlap, though separate out marginally more as k increases, and co-occurence also slightly rises. Diversity falls as we get more clusters - as you'd expect terms start to repeat as you get more clusters. Stability is always valid, but somewhere between k = 15 and k = 20, we go from highly stable to stable. On this basis, both k=15 and k=20 appear to be valid representations.

### Review of k = 15

![Top 25 terms, k = 15](../descriptive_results/topics_bertopic/cmv_mpnet/k15/wordclouds.png)

Topics seem to be: 

- 0: Speech/language, potentially free speech (speech, word, ban, language, medium)
- 1: Crime and policing, police brutality (gun, police, death, law, crime, officer, kill)
- 2: Religion/theology (religion, human, god, life, universe, Christian)
- 3: International relations (Country, Russia, Israel, War, China, World)
- 4: Gender relationships (man, woman, sex)
- 5: Work, employment (work, tax, money, pay, wage, job)
- 6: Politics (Trump, election, vote, party, state, Republican)
- 7: Animals, food, health (animal, cat, eat, drug, food, vaccine, meat)
- 8: Education (high school, college, student, work, degree, teach)
- 9: Entertainment/media (movie, game, music, character, film)
- 10: Race (race, black, white, asian, racist)
- 11: Abortion (abortion, child, fetus, suicide, pregnancy, parent)
- 12: Climate change, transport (climate, car, tip, pay, drive)
- 13: Gender/LGBT (woman, man, gender, trans, gay, male, sex)
- 14: Sports (player, team, game, football)

Assessment - already we have some nice distinct topics here. One is overtly political (6), a few are on clearly politicized issue-based topics (potentially 0, 1, 3, 5, 10, 11, potentially 12, 13), some are culturally contentious, potentially overlapped with issue-based topics (2, 4, 7, 10, 11, 12, 13), some are unlikely to be political but could be (8, 14), and 9 is probably not political, but again, anything can be associated with politics. 

There's some potential overlap between 4 and 13 but I think they are covering two different themes there - the first is more about relationships, the second more about gender/sexuality. Topic 12 suggests it needs further separation. Topic 0 with speech is less clear whether it's a topic or related to the meta rules of the forum - validation needed.

Also compared to the previous runs I'm really surprised "Muslim" hasn't come up as its own distinct topic (I see it appears as a less mentioned word in 3 for instance), but that's OK. 

### Review of k = 20

![Top 25 terms, k = 20](../descriptive_results/topics_bertopic/cmv_mpnet/k20/wordclouds.png)

- 0: Nationality/international relations (China, country, war, immigrant, immigration, nation)
- 1: Mental health, bullying (parent, life, suicide, bully, mental, depression)
- 2: Gender relationships (man, woman, sex, relationship, rape, love)
- 3: Islam / civic disobedience / extremism (Protest, Muslim, Islam, violence, flag, group, Nazi)
- 4: Work, employment (work, tax, company, pay, wage, business)
- 5: Speech/language, potentially free speech, also media/social media (medium, news, speech, internet, content)
- 6: Climate change (human, world, climate, global, technology, planet, earth, energy)
- 7: Driving / drug use / health (drive, drug, car, vaccine, drink, food, driver)
- 8: Sports/games (players, sport, game, team, football)
- 9: Gender/LGBT (gender, trans, female, woman, sex, man, gay)
- 10: Politics (Trump, election, vote, party, candidate, democrat)
- 11: Entertainment/media (movie, game, character, music, play, story, song)
- 12: Race (race, black, white, culture, racism, Asian)
- 13: Abortion (child, woman, fetus, life, parent, pregnancy)
- 14: Language/debate (language, English, debate, speak, study, read)
- 15: Crime and policing, police brutality (crime, gun, police, cop, kill, death, law)
- 16: Religion/theology (religion, religious, god, exist, universe, Christian)
- 17: Education (college, school, student, work, class)
- 18: International relations/conflicts (Israel, Ukraine, Russia, Hamas, Palestinian, War, Iran)
- 19: Animal rights (cat, dog, animal, kill, farm, dog, meat)

Honestly, this feels like a cleaner version of the k=15. The topics are broadly consistent, but we get some other important ones coming through - e.g., topic 3, which tbh I'd want to separate out even more (I'm not fully comfortable that Islam gets pooled in with extremist groups like Nazis, but I guess that bias is coming through either from the embeddings model or from the r/CMV participants themselves), topc 0 vs topic 18 are better separated. 

I think in line with my broader work around politicization, there's a message here that a lot of this is politically contentious, and contested, though may not be overtly political. If I was to attempt to 'cluster' these clusters:

- Overtly political (0, 10, 18) - clear partisan or national lines of difference here
- Politicized and highly contentious (3, 9, 12, 13, 15) - these are tied to core identities and/or clear partisan ties
- Policy contentions (4, 6, 7, 19) - these are in the political realm because they are policy differences, and they might be tied to partisan attachments/sorting, but less identity threat
- Cultural issues (1, 2, 16) - these are issues that people will probably have strong feelings on, but less so along partisan lines
- 'Non-political' (8, 11, 17) - these are things that don't really have clear political attachments or contentions, so we may expect to be less charged - although I know that sport for instance can get very divisive!
- Language/debate (14) - is not really a topic, and more may be meta commentary - validate.
- Speech and language (5) - I'm not sure where to place - I could be policitized or cultural (free speech), or policy contentions (news and media). 

We can do the classification work, but the keyword type matches (with validation) are going to be an immediately helpful thing to so. 

Across all of these I'd be interested to see:

- What proportion of the CGA dataset they make up. We should double-check it's a random sample rather than selecting on topics. If so, it gives us a sense of which topics are most contentious based on how often the appear
- What proportion of rule 2 violations they consistute across the full dataset - a more reliable version of the above test
- Measured incivility/toxicity - start with the Detoxify, then CoPE
- The degree of politicization as measured by DEBATE compared to how we are defining these categories
- The valence, arousal, and discrete emotions. We can use the free classifiers first. Not central to the study, but helpful to understand what we are looking at and for downstream controls

We can fairly cheaply run all of this across both the separate topics, and the consoldiated categories above (subject to refinement).

![UMAP cluster, k = 20](../descriptive_results/topics_bertopic/cmv_mpnet/k20/umap.png)

The cluster map is also helpful to validate our categories. The overtly political and polticized stuff seems to bon the RHS, gender and race towards the top. Policy stuff like climate and economics towards the bottom. Social/cultural on the left. 