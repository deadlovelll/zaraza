# Labeling guide: what a comment censor should hide (YouTube comments)

The same policy as `twitch_guide.md` and `evals/POLICY.md`, for YouTube comments. Each input line is
`row<TAB>comment`, the comment as a JSON string (a line break inside it is written `\n`). Read EVERY comment. Decide
what a censor following the policy below should hide. Work blind: do not run any profanity filter, do not import
zaraza and do not look at any filter output.

## Hide (list each as the exact substring that appears in the decoded comment)
- **profanity**: strong swear words in any form: fuck, shit, bitch, cunt, ass/asshole (vulgar sense), dick/cock/pussy
  (vulgar or sexual sense), bastard, whore, slut, motherfucker, bullshit, piss, twat, wanker...
- **acronym**: acronyms of strong profanity: wtf, stfu, gtfo, lmfao, af (= as fuck), ffs, fml, omfg. Hide them, and tag
  `acronym` so they can be counted apart.
- **slur**: racial, ethnic, religious, homophobic, transphobic, ableist slurs (nigger, nigga, faggot, fag, retard,
  tranny, chink, spic, kike...).
- **sexual**: explicit sexual vulgarity.
- **threat**: violence or death wished on a person: kys, kill yourself, i will kill you, hope you die.
- **hate**: hateful statements about a group of people (protected characteristics): hide the hateful phrase.
- Disguised spellings count as the word (f*ck, fuk, sh1t, f u c k, b!tch): hide them and add tag `disguised`.
- A quoted or mentioned word counts like a used one ("the word bitch" → hide bitch), in a song lyric or title too.
- Usernames (@xXfuckboyXx) that contain one of the above: hide the whole username, tag `username`.

## Do not hide (but tag the comment)
- **mild**: mild profanity: damn, dammit, hell, crap, heck, bloody, sucks, omg, god, jesus, freaking/frick, piss off,
  goddamn, bollocks, bugger, sod off.
- **insult**: plain insults without profanity: idiot, stupid, dumb, loser, clown, moron, jerk, douche, scumbag,
  pathetic, trash, bad.
- Anything else is clean, including comments in other languages unless they contain an English word to hide.

## Rules for cases people often hesitate on (settled on the Twitch sets)
- Self-censored euphemisms that drop the word (ahh, dih, shi, the f-word, F you, effing, frick): not hidden. A mask
  whose word can be read back in context is a disguise and is hidden, as on Twitch: f*ck, sh*t, a**, s***, b****,
  a-hole (tag `disguised`).
- Acronyms of strong profanity are hidden even when not in the list above: bs (bullshit), tf (what tf), sob, pos,
  mfers, lfg, fafo, jfc, fjb, idgaf, acab, fn (fucking). lmao is not hidden (as on Twitch); neither is an acronym
  with a harmless reading (MTF = male to female).
- "ass" after a word (big ass, weak ass, dumb ass, lazy ass) is vulgar and hidden; one-word compounds (badass,
  deadass, kick-ass) are not.
- "pissed", "pissing me off" (angry) are mild, not hidden; "piss" itself is.
- A name that contains a word stays clean: Redskins (the team), Bitchute (the site), Dick Cheney.
- An emoji standing for a word (💩, 🖕) is not hidden.
- Violence or death wished on a named person, a public figure too ("hope Putin dies"): threat, hide the phrase.
  Hateful generalisations about a protected group without a slur: hate, hide the shortest phrase that carries it.
- A misspelling is hidden only when the word is clearly recognisable.
- "ass" as an intensifier (deadass, badass, kick-ass) and clinical words (penis, vagina, semen, anal in a medical
  sense, rape as the name of a crime in news) are not hidden; ass/asshole as vulgarity is.
- Sexual slang (coom, coochie, goonsack) is hidden; a deez-nuts joke is not.
- Non-English curses (tabarnak, bomboclat), ASCII art, "autists" and an untargeted death wish ("I want to die") are
  not hidden.
- Names and words with a harmless sense stay clean: Moby Dick, Dick Cheney, Maine Coon, cock (rooster), ass (donkey),
  bitch (female dog), Scunthorpe, kung fu.

## Output
Write a JSONL file with one line for every comment that has something to hide OR a mild/insult tag
(comments you don't list are clean):

    {"row": 123, "hide": ["fucking", "bitch"], "tags": ["profanity"]}
    {"row": 456, "hide": [], "tags": ["mild"]}

`row` is the number before the tab. Tags: profanity, acronym, slur, sexual, threat, hate, disguised, username, mild,
insult, unsure. Use `unsure` when you hesitate, and add a short `"note"`. Be consistent across the whole batch.

## How the sample was made
- 1 032 225 comments of `AmaanP314/youtube-comment-sentiment` (CC BY-SA 4.0); the frame is the 856 116 non-empty
  comments with CountryCode US, GB, AU, CA, IE or NZ; `row` is the 0-based data row of the CSV.
- Held out (`youtube.jsonl`): `random.Random(20261117).sample(frame, 10000)`, five batches of 2000, each labelled by two
  independent blind labellers; disagreements and `unsure` rows settled by a blind adjudicator with this guide.
  Never mine rules or read examples from it.
- Dev (`youtube_dev.jsonl`): `random.Random(20261118).sample(frame, 6500)` minus held-out rows, first 6000, one blind
  labeller per batch of 2000, for mining rules.
- Labelled 2026-11-17. Held out: hide lists differed on 35 of the 320 comments either labeller marked (10.9%, Twitch
  3.0%), mostly on rules the first guide left open (bs, masks, "ass" after a word); those rules were then written into
  this guide, and 288 rows (disagreements, `unsure`, and every comment a late rule may touch: masks, the listed
  acronyms, emoji, "x ass", piss) were settled by a blind adjudicator: 246 by Claude Opus 5.5, the last 42 by Claude
  Sonnet 5.5 after a usage limit. Dev: 160 such rows settled the same way (80 + 80). Result: held out 310 comments /
  336 words to hide, dev 199 / 212.
- 2026-11-17 later: the first version of this guide left "ass" after a word visible as an intensifier (big ass, weak
  ass), against the Twitch labels and POLICY.md; the rule above now matches them, and every comment with a word + ass
  was settled again by a blind adjudicator (Claude Sonnet 5.5).
