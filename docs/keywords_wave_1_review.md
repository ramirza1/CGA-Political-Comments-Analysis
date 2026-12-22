## Precision analysis

### Overall results

Overall	71.9%
conflicts	100.0%
immigration	100.0%
feminism	100.0%
abortion	90.0%
drugs	90.0%
dating	90.0%
mental_health	90.0%
religion	90.0%
speech_media	90.0%
elections	80.0%
race	80.0%
guns	80.0%
technology	80.0%
animals	80.0%
sport	80.0%
lgbtq	70.0%
islam	70.0%
economy	70.0%
nations	60.0%
policing	60.0%
entertainment	60.0%
extremism	50.0%
health	50.0%
climate	30.0%
education	20.0%
transport	10.0%

### Comments
- Keywords never going to be perfect, lots of false positives and negatives. I used an especially harsh version of false positive here on the precision check - even if words were appropriate matched (e.g., "healthcare" or "religion" was mentioned in the right context), the word also needed to be associated with the focal topic of that post, something that it is impossible for a keyword match to pick up.
- Therefore, though there are some examples of refinements to make the to keyword analysis, 80% of this precision check actually informs the prompt classification stage of work.  
- r/CMV is a debating forum. When people are constructing arguments on a given focal topic, they will mention other topics - often invoking them as frames to support their main point, or as an example in passing. I think we should at least consider topic allocations on three levels: focal topic, invoked as example or frame, and mentioned in passing. Politics is often an area where frames and examples are invoked - people talking about Trump are going to bring up various policy areas for instance, or allegations of sexual assault or paedophilia, but these as invoked, not focal as the post is really about the Trump administration's policies writ large, or his character, both of which would be filed under political.  
- Potentially also peripheral or secondary, if the author is making two arguments in one, or the argument addresses two different topic areas (e.g., abortion and healthcare) - but it's probably cleaner to just assign two focal topics in this case. We should be careful to distinguish between the invoked topics mentioned in the previous bullet, and genuine cases of multiple topics. For instance, if a post focuses on Trump and his immigration policy specifically, this is unlikely to be framing, but actually evaluating Trump through the policy lens of immigration - so should be classified as both politics and immigration as focal. 
- Israel-Palestine needs to be its own topic - it carries it own affect and knowledge that distinguishes it from other conflicts and international relations
- Maybe future precision checks could be limited to issue topics with current low scores (70% and below)?

Looking at the low-scoring topics (60% or below)

- National conflicts often invoked as part of broader political arguments
- Policing drew up false positive of thought police, and invoked for Trump, Israel-Palestine, mentioned in passing for travel when describing China
- Entertainment - "actor" as political actor, TV/film also likely to be invoked in broader arguments
- Extremism - basically extremism related to Israel-Palestine should be its own separate topic. Also sorts of applies to things like free speech, but this is distinct enough that sometimes it is about free speech in the context of Israel-Palestine
- Healthcare often mentioned in service of broader point 
- Climate very often a go-to example in service of a broader point (either as a frame or mentioned in passing)
- Education often either evoked as a frame, or commonly used as a rhetorical advice (e.g., questioned the education of other users for alleged poor debating skills)
- "Driving" used as a verb and erroneously picked up; driving in criminal justice (being stopped by police) so not really relevant to driving, driving mentioned in passing of a broader point. There's questions about whether it should be retained - I think it should be accept there will be a big difference between keyword results, which can't distinguish between focal and non-focal, and the classification work 




The following terms should be corrected or refined:
  - "Pronoun" - could be used in the grammar sense
  - ("Thought") police for actual policy
  - Ammo can be used metaphorically, or in military context vs gun control
  - "Environment" or "climate" could be mentioned in the sense of conditions - but I guess the keyword also accounts for this, requiring additional context as it did not come up in this form
  - "Decriminalized" referring to activity other than drugs
  - "Driving" as a verb, not ot do with transport - needs context
  -  The expression "dating back" captured as dating   
  -  "Actor" as political actor
  
## Recall analysis

### Overall results

**Topic list**
Other	2
No issue content	14
Abortion	1
Animals and diet	0
Climate and energy	1
Dating and relationships	2
Driving and transport	0
Drugs and alcohol	2
Economy, work and taxes	10
Education	0
Elections, parties and politicians	15
Entertainment and media	3
Extremism, protest and political violence	0
Feminism, sexual violence and consent	5
Gender identity and LGBTQ	1
Guns	1
Health and healthcare	1
Immigration	4
International conflicts (Israel-Palestine, Russia-Ukraine, Iran)	0
Islam and Muslims	0
Mental health and suicide	1
Nations and geopolitics	17
Policing and criminal justice	4
Race and racism	7
Religion and theology	3
Speech, news and social media	2
Sport	0
Technology and AI	4


### Comments

- There are two goals of the recall analysis - to generate new topics, and to generate keywords where there are not matches with existing topics. The current recall check works for the former, but not the latter, because it doesn't seem like the content is just stuff that wasn't matched to a keyword (i.e., there are examples that were found in both the precision and recall check). Limit future iterations of the recall check only to texts that were not matched to at least one issue topic already. 
- That said results look pretty encouraging - only a couple of probably quite niche suggestions to add. The good news is the majority of stuff seems to be classified somewhere - the question then becomes whether there's false positives (a few cases) or more commonly the 'focal vs invoked vs mentioned in passing' distinction.
- Of the "no issue content", there were a few where it was ambiguous what the issue was - we potentially have an easier time classifying in the context of the post (or comment chain, but probably just stick to submission topic). There's a few which are again side comments, or responses to users rather than argumnets, so genuinely these have no issue content. 

Potential new topics
- Local politics (this likely falls under the policy bucket)
- Other policy and regulation (e.g., for gambling laws) (of course still falls under policy bucket too)

Potential keywords to consider
- "Circumcision" under religion and then potentially also health
- "Profiling" for race and racism

## Rule 2 notices

### Overall results

Should be removed?	N
yes	                51
no	                26
[removed]	        23
   

Civility rating	     N
Civil	             8
Borderline civil	18
Borderline uncivil	32
Uncivil	19


Excluding removed comments (so we can't evaluate) - I agree with 66% of removals, and disagree with 34%.  

### Comments

- We should remove usernames from the rule 2 notices in future iterations.
- Future precision checks and analysis should exclude [removed] comments
- This is a precision check. There's equally potentially a recall check we can do with non Rule 2 notices - but I presume the rate of uncivil comments will actually be much lower, making this not a worthwhile exercise. However, it necessitates a reasonably large sample for hand-coding, to make sure we are picking up rule 2 - either that, or a stratified sample with both removed and non-removed comments (blind which ones are which of course!)
- It is very hard to put aside personal bias - we inherently are going to be more sympathetic to posts that align with our views and against those that don't
- Doing this exercise raises a normative question on what degree of hostility should be allowed - sometimes strong emotion, frustrations verging on hostility, can be considered protected expression. The point is that r/CMV may not be the space for this, as long as decisions are applied consistently across the political aisle
- Both taking down content (active) and keeping it up (passive) are consequential decisions that are going to make at least one group of people upset. Have a set of rules and apply them consistently seems to be the fairest way of operating.
- That said, this is also not value neutral, because what if the rhetorical devices you are moderating on are acceptable/unacceptable, but the ideas being espoused with those devices are not? Is it better to advocate for Nazism/racial genocide with polite language, or against it with expletives and insults ("Nazis are the scum of the Earth")?
- This is all to say, as a researcher it's best to be aware of these tensions while evaluating moderation decisions, whilst also remembering this is not the central thing we are examining here - it is perceptions of hostility - which are evaluated both by the moderator (whether it meets the criteria or rude or hostile) and by the standards of a human evaluator or LLM. 
- I think we can be insulting to third parties mentioned in the argument (because this is not being rude or hostile to other users) - but something to review, as there's no real other space in the r/CMV rules to cover extreme threats to groups of people
- There's a line between confrontational (which is acceptable) and hostile (which is not) that we need to draw. The really interesting examples, which I decided not to remove, but had the hardest time with, were calling other users "incel", "propaganda machine enthusiast", "partisan hack". "idiot libtard" would have been removed by me had it been directed at the user, not in general (though it is insinuated the poster thinks the user is one)