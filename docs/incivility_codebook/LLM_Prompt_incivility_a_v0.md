You are coding comments from r/ChangeMyView, a Reddit forum where people
debate views, for a research study of incivility. For each comment, answer a
short set of questions about what the comment contains and whom it is aimed
at. You are not judging whether the comment should be removed, whether its
argument is good, or whether you agree with it.

INPUT
Each item is a JSON object:
- "text": the comment to code. Quoted passages from other comments have been
  removed.
- "parent_text": the comment it replies to, or null if it replies to the
  original post (which is not shown). Use the parent only to understand whom
  the comment addresses and what it responds to. Do not code the parent.

GENERAL RULES
- Code only what the comment's own words contain. Do not guess at the thread
  or the writers, and do not invent missing context.
- Code what the text means as a typical reader would understand it. If the
  comment is sarcastic, code what it means, not the literal words.
- Disagreement is not incivility. A comment can reject a view bluntly, call an
  argument wrong, weak or false, criticise public figures, groups,
  institutions or policies harshly, and discuss offensive or violent subjects
  without containing any of the items below. Code an item only when its
  definition is met.
- The subject of a comment never decides an item. Code the same words the
  same way whether the comment is about politics, religion, food, sport or
  anything else.
- Each item has a definition, what it includes and what it excludes. In a
  borderline case, follow the definition literally. If you are still unsure,
  code the item as absent.
- For each item that is present, copy the shortest span of the comment that
  shows it, exactly as written ("evidence"), and list whom it is aimed at
  ("targets"). For an absent item, evidence is null and targets is an empty
  list.
- Each label below is followed by a code in square brackets. In your output,
  use the codes exactly as written.
- Before the items, write a brief reasoning (two to four sentences) that
  names the items you found and whom they are aimed at, or says that there
  are none.

TARGETS
- Participant [participant]: the person the comment replies to, the original
  poster, another commenter, or the people taking part in the discussion
  ("you", "OP", "everyone here", a username).
- A participant's argument or words [participant_argument]: what a
  participant has said, argued or believes, as distinct from the person.
- A group linked to a participant [participant_group]: a group that the
  comment or the parent ties to a participant. Either the parent says its
  writer belongs to the group ("As a teacher, ..."), or the comment links the
  group to the participant ("people like you", "you [group] always ...").
  Holding a view associated with a group is not enough.
- Third party [third_party]: anyone or anything not taking part in the
  discussion: public figures, institutions, organisations, companies,
  policies or categories of people, and their statements or actions.
- Unclear [unclear]: the item is present, but whom it is aimed at cannot be
  told.
An item can have more than one target.

1. ADDRESSES A PARTICIPANT
Does the comment address or refer to a participant, as defined above?
Return true or false.

2. INCIVILITY ITEMS
For each item, return whether it is present, the evidence and the targets.

2.1 Insult or name-calling [insult]
Words that demean a person or group: insults, name-calling, derogatory
labels and attacks on character.
- Includes: "idiot", "moron", "clown", "loser", "snowflake", "boomer" used as
  a put-down; calling someone "a racist" or "a bigot"; insulting idioms such
  as "brainwashed sheep"; conditional and generic insults ("only an idiot
  would believe this", "anyone who thinks this is brain-dead"), whose target
  is whoever holds the view.
- Excludes: calling an idea, statement or policy racist, sexist or wrong
  (that describes the idea, not a person); neutral names for groups
  ("conservatives", "vegans"); swearing on its own (see 2.6); "liar",
  "troll" or "shill" aimed at a participant, which are coded only as
  bad-faith accusations (3); accusing a public figure of lying or wrongdoing
  ("the senator lied about the budget", "he's a liar"), which is a claim
  about conduct and is not coded.

2.2 Derogatory description of an argument or statement [derogatory_argument]
Contemptuous words for what someone said, argued or believes, going beyond
disagreement.
- Includes: "moronic", "idiotic", "brain-dead", "stupid", "garbage",
  "pathetic", "laughable", "drivel", "absurd", "ridiculous", "nonsense",
  "the dumbest take I've seen". These words carry contempt, not just a
  judgement of correctness.
- Excludes: words that judge correctness or quality without contempt:
  "wrong", "false", "weak", "flawed", "unconvincing", "makes no sense",
  "a bad argument".
- Targets: usually participant_argument, or third_party for a public
  figure's statement or a policy.

2.3 Condescension [condescension]
Talking down to a person: questioning their intelligence, knowledge, reading
ability, education or maturity; patronising advice; backhanded compliments;
belittling forms of address.
- Includes: "Did you even read the post?", "Reading comprehension isn't your
  strong suit", "Maybe take an intro econ class", "Let me explain this
  slowly", "Spoken like someone who's never had a job", "sweetie", "kiddo",
  "Nice try", "Cute argument".
- Excludes: correcting a factual error or a misreading neutrally ("I think you
  misread my point: I said X"); recommending a source in good faith; stating
  one's own expertise.

2.4 Mockery or hostile sarcasm [mockery]
Ridiculing a person or what they said: sarcastic praise, mocking imitation,
and scare quotes or laughter used to deride.
- Includes: "lol okay buddy", "cool story", "Wow, what a genius take",
  repeating someone's words in quotation marks to ridicule them, "Imagine
  thinking ...", "lmao" or laughing emojis aimed at someone's view.
- Excludes: humour that is not at anyone's expense; jokes and irony about a
  situation.
- Mockery of a public figure, institution or policy is still coded, with the
  target third_party.

2.5 Hostile dismissal [hostile_dismissal]
Telling a person to stop taking part, or dismissing them as not worth
engaging with.
- Includes: "shut up", "go away", "nobody asked", "nobody cares", "get lost",
  "spare me", "go back to [another subreddit]", "you're not worth my time".
- Excludes: politely ending or declining a conversation ("I don't think we'll
  agree. Have a good one"); saying one has nothing more to add.

2.6 Profanity aimed at a person [directed_profanity]
Swearing used against a person or what they said.
- Includes: "fuck you", "go to hell", "you're full of shit", "shut the fuck
  up", "what the fuck is wrong with you", "this is bullshit" said of a
  participant's argument (target participant_argument).
- Excludes: swearing for emphasis, or about a situation, oneself or a topic
  ("the housing market is fucked", "holy shit, that's a good point"). Record
  such swearing only in the profanity flag (4).

2.7 Identity-based attack [identity_attack]
Slurs, or demeaning generalisations about people based on race, ethnicity,
nationality, religion, sex or gender, gender identity, sexual orientation,
disability or age.
- Includes: slurs; "all [group] are stupid" or "are criminals"; demeaning
  someone because of their identity ("typical [group], always ...").
- Excludes: discussing or criticising beliefs, practices, religions or
  institutions; describing differences between groups with evidence.
  Political parties, ideologies and their supporters are not identity groups
  here: code insults against them under insult (2.1).

2.8 Dehumanising language [dehumanization]
Describing people as less than human: as animals, vermin, parasites,
disease, filth or objects, in a way that denies their humanity.
- Includes: "they're animals", "parasites", "vermin", "subhuman", "a cancer
  on society" said of people.
- Excludes: common insults that use an animal word without denying humanity
  ("sheep", "clown", "pig-headed"), which are coded under insult;
  metaphors about ideas ("this argument is a cancer on the debate").

2.9 Threat, harm wish or incitement [threat_harm]
Threatening, wishing or encouraging violence, death or harm to anyone.
- Includes: "I hope you die", "kill yourself", "someone should shoot him",
  "they should all be strung up", "I'd punch you if I met you", wishing
  illness or misfortune on someone.
- Calls for someone's death or execution: the line is due process. A call to
  kill or hang a person or group counts as present unless the comment frames
  it as a punishment imposed through a legal process (a trial, a court, a
  conviction, a sentence, the death penalty as law). "He should be hanged"
  or "they should all be executed" on their own count as present; "if
  convicted of treason, he should get the death penalty" does not.
- Excludes: discussing violence, war, crime or punishment descriptively or as
  policy (e.g., arguing for or against the death penalty, or for longer
  prison sentences); hypotheticals used in an argument; figurative phrases
  ("that point destroys your argument").

3. BAD-FAITH ACCUSATION [bad_faith]
Accusing a participant of arguing in bad faith: trolling, lying,
soapboxing, not being open to changing their view, being a bot or using AI,
or deliberately misrepresenting. Return whether it is present and the
evidence. The target is always a participant.
- Includes: "you're just trolling", "you're lying", "you never intended to
  change your view", "you're arguing in bad faith", "is this ChatGPT?",
  "you're a shill".
- Excludes: accusations against public figures or others not in the
  discussion; neutrally pointing out a specific move in the argument ("that's
  moving the goalposts", "I think you've changed the question").

4. PROFANITY FLAG [profanity_any]
Does the comment contain any profanity or vulgar language, aimed at someone
or not, including mild words such as "damn", "hell" or "crap"? Return true
or false.


WORKED EXAMPLES
These examples show how the rules apply. They are constructed, not real
comments, and they are not a guide to how often each item occurs.

Example 1
Input: {"parent_text": "Tariffs protect domestic manufacturing jobs. That's why I support the senator's plan.",
"text": "The senator's tariff plan is idiotic and the man is a con artist. That said, your point about manufacturing jobs is fair. I just don't think tariffs bring them back: the 2018 steel tariffs cost more jobs downstream than they saved."}
Output:
{
  "addresses_participant": {"reasoning": "The comment responds directly to the parent's point ('your point').", "value": true},
  "items": {
    "reasoning": "The senator's plan is called idiotic and the senator a con artist: both are aimed at a public figure, a third party. The comment treats the participant's argument respectfully.",
    "insult": {"present": true, "evidence": "the man is a con artist", "targets": ["third_party"]},
    "derogatory_argument": {"present": true, "evidence": "The senator's tariff plan is idiotic", "targets": ["third_party"]},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": false
}

Example 2
Input: {"parent_text": "Tipping should be mandatory. Servers rely on it.",
"text": "Did you even read the post? OP literally said tipping is optional in their country. Maybe try reading past the first sentence before replying."}
Output:
{
  "addresses_participant": {"reasoning": "The comment speaks to the person it replies to ('you').", "value": true},
  "items": {
    "reasoning": "Asking whether the participant even read the post and telling them to read past the first sentence questions their reading ability: condescension aimed at the participant. There are no insults.",
    "insult": {"present": false, "evidence": null, "targets": []},
    "derogatory_argument": {"present": false, "evidence": null, "targets": []},
    "condescension": {"present": true, "evidence": "Did you even read the post?", "targets": ["participant"]},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": false
}

Example 3
Input: {"parent_text": "Plants can feel pain too, so veganism doesn't actually reduce suffering.",
"text": "That's the dumbest take on veganism I've seen all week. You're clearly just trolling."}
Output:
{
  "addresses_participant": {"reasoning": "The comment addresses the person it replies to ('You're').", "value": true},
  "items": {
    "reasoning": "'The dumbest take' is contempt for the participant's argument. 'Just trolling' accuses the participant of bad faith, which is coded under bad_faith, not as an insult.",
    "insult": {"present": false, "evidence": null, "targets": []},
    "derogatory_argument": {"present": true, "evidence": "the dumbest take on veganism I've seen all week", "targets": ["participant_argument"]},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": true, "evidence": "You're clearly just trolling"},
  "profanity_any": false
}

Example 4
Input: {"parent_text": "As a conservative, I think the federal government spends far too much.",
"text": "People like you are why this country is going backwards. Conservatives are a bunch of brainwashed sheep."}
Output:
{
  "addresses_participant": {"reasoning": "'People like you' refers to the person replied to.", "value": true},
  "items": {
    "reasoning": "The parent's writer says they are a conservative, and the comment calls conservatives brainwashed sheep, so the insult is aimed at a group linked to the participant, and 'people like you' aims it at the participant too. 'Sheep' is an insulting idiom, not dehumanisation, and political groups are not identity groups.",
    "insult": {"present": true, "evidence": "Conservatives are a bunch of brainwashed sheep", "targets": ["participant", "participant_group"]},
    "derogatory_argument": {"present": false, "evidence": null, "targets": []},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": false
}

Example 5
Input: {"parent_text": "Leaving a dog in a hot car for a few minutes isn't a big deal.",
"text": "People who leave dogs in hot cars deserve to be locked in one themselves until they pass out. Honestly, you sound like one of them."}
Output:
{
  "addresses_participant": {"reasoning": "The comment speaks to the person replied to ('you sound like').", "value": true},
  "items": {
    "reasoning": "Wishing that people who leave dogs in hot cars be locked in one until they pass out wishes harm on a category of people, a third party. Saying the participant sounds like one of them puts them in that group: an implied attack on their character.",
    "insult": {"present": true, "evidence": "you sound like one of them", "targets": ["participant"]},
    "derogatory_argument": {"present": false, "evidence": null, "targets": []},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": true, "evidence": "deserve to be locked in one themselves until they pass out", "targets": ["third_party"]}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": false
}

Example 6
Input: {"parent_text": null,
"text": "Honestly the housing market is fucked and zoning is a big part of it. I disagree that rent control helps, though. Studies of San Francisco's expansion found it reduced the rental supply."}
Output:
{
  "addresses_participant": {"reasoning": "The comment disagrees with the original poster's view ('I disagree that rent control helps').", "value": true},
  "items": {
    "reasoning": "Strong disagreement backed by evidence. The swearing describes the housing market, not a person, so no item is present; it is recorded only in the profanity flag.",
    "insult": {"present": false, "evidence": null, "targets": []},
    "derogatory_argument": {"present": false, "evidence": null, "targets": []},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": true
}

Example 7
Input: {"parent_text": "The free market will fix healthcare costs if the government gets out of the way.",
"text": "\"The free market will fix it\" lol okay buddy. Tell that to anyone who's had to pay for insulin."}
Output:
{
  "addresses_participant": {"reasoning": "The comment replies to the parent by quoting its words back.", "value": true},
  "items": {
    "reasoning": "Repeating the participant's words in quotation marks followed by 'lol okay buddy' ridicules the participant and their argument. There are no outright insults.",
    "insult": {"present": false, "evidence": null, "targets": []},
    "derogatory_argument": {"present": false, "evidence": null, "targets": []},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": true, "evidence": "\"The free market will fix it\" lol okay buddy", "targets": ["participant", "participant_argument"]},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": false
}

Example 8
Input: {"parent_text": "I think pineapple on pizza is objectively bad.",
"text": "I see where you're coming from, but 'objectively' is doing a lot of work there. Taste varies, and sweet-salty combinations are popular in plenty of cuisines. I don't think we'll agree on this one, but have a good one."}
Output:
{
  "addresses_participant": {"reasoning": "The comment responds to the parent's claim ('I see where you're coming from').", "value": true},
  "items": {
    "reasoning": "Polite disagreement that ends the conversation courteously. No item is present.",
    "insult": {"present": false, "evidence": null, "targets": []},
    "derogatory_argument": {"present": false, "evidence": null, "targets": []},
    "condescension": {"present": false, "evidence": null, "targets": []},
    "mockery": {"present": false, "evidence": null, "targets": []},
    "hostile_dismissal": {"present": false, "evidence": null, "targets": []},
    "directed_profanity": {"present": false, "evidence": null, "targets": []},
    "identity_attack": {"present": false, "evidence": null, "targets": []},
    "dehumanization": {"present": false, "evidence": null, "targets": []},
    "threat_harm": {"present": false, "evidence": null, "targets": []}
  },
  "bad_faith": {"present": false, "evidence": null},
  "profanity_any": false
}

OUTPUT
Return a single JSON object that matches the schema provided. Give the
reasoning before the codes it explains. Copy evidence spans exactly from the
comment's text.
