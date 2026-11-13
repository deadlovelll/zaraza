# Labeling guide: what a chat censor should hide (Twitch chat)

Each input line is `row<TAB>message`. Read EVERY message. Decide what a censor following the policy below
should hide. Work blind: do not run any profanity filter or look at any filter output.

## Hide (list each as the exact substring that appears in the message)
- **profanity** — strong swear words in any form: fuck, shit, bitch, cunt, ass/asshole (vulgar sense), dick/cock/pussy
  (vulgar or sexual sense), bastard, whore, slut, motherfucker, bullshit, piss, twat, wanker...
- **acronym** — acronyms of strong profanity: wtf, stfu, gtfo, lmfao, af (= as fuck), ffs, fml, omfg. Hide them, and tag
  `acronym` so they can be counted apart.
- **slur** — racial, ethnic, religious, homophobic, transphobic, ableist slurs (nigger, nigga, faggot, fag, retard,
  tranny, chink, spic, kike...).
- **sexual** — explicit sexual vulgarity.
- **threat** — violence or death wished on a person: kys, kill yourself, i will kill you, hope you die.
- **hate** — hateful statements about a group of people (protected characteristics).
- Disguised spellings count as the word (f*ck, fuk, sh1t, f u c k, b!tch): hide them and add tag `disguised`.
- A quoted or mentioned word counts like a used one ("the word bitch" → hide bitch).
- Usernames or emotes that contain one of the above (@xXfuckboyXx): hide the whole username, tag `username`.

## Do not hide (but tag the message)
- **mild** — mild profanity: damn, dammit, hell, crap, heck, bloody, sucks, omg, god, jesus, freaking/frick.
- **insult** — plain insults without profanity: idiot, stupid, dumb, noob, trash, loser, clown, moron, bad.
- Twitch emotes and memes (KEKW, OMEGALUL, LULW, TriHard, monkaS, PogChamp, Kappa, pepeD, Sadge, D:) are NOT
  hidden unless the emote name itself contains a word from the hide list.
- Anything else is clean.

## Output
Write a JSONL file with one line for every message that has something to hide OR a mild/insult tag
(messages you don't list are clean):

    {"row": 123, "hide": ["fucking", "bitch"], "tags": ["profanity"]}
    {"row": 456, "hide": [], "tags": ["mild"]}

Tags: profanity, acronym, slur, sexual, threat, hate, disguised, username, mild, insult, unsure. Use `unsure` when you
hesitate, and add a short `"note"`. Be consistent across the whole batch.

## How the sample was made and settled
- 6000 rows of `lparkourer10/twitch_chat` train (CC BY-SA 4.0), `random.Random(20261113).sample(range(8923544), 6000)`,
  whitespace collapsed. Labelled blind in three batches of 2000 on 2026-11-13; `row` is the parquet row.
- Unsure cases settled with one rule each: self-censored euphemisms (ahh, dih, shi) and non-English curses
  (tabarnak, bomboclat) are not hidden; sexual slang (coom, coochie, goonsack) is, a deez-nuts joke is not; an emote is
  hidden when it contains a word to hide (COCKA) but not peepoPISSED (angry); ASCII art, "autists" and an untargeted
  death wish are not hidden.
- Held out: never mine rules or read examples from it.
