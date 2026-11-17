# What zaraza hides (English)

The user's decisions (2026-11-14), and how the labelled Twitch sets (`labels/twitch_guide.md`) apply them. A word list,
no ML: what a list cannot see (hate without a listed word) is out of reach, not out of policy.

## Hidden in every mode

| Kind | Examples | Borderline, decided |
|---|---|---|
| Strong profanity, any form | fuck, shit, bitch, cunt, ass/asshole (vulgar sense), bastard, whore, slut, motherfucker, bullshit, piss, twat, wanker | "ass" the animal, "bitch" the dog: not hidden when the sense is literal (stage 6) |
| Acronyms of strong profanity | wtf, stfu, gtfo, lmfao, ffs, fml, omfg, af (as fuck) | short acronyms with other meanings (af, tf, pos, bs, mf, fu) only in context, never on their own |
| Slurs | nigger, nigga, faggot, fag, retard, tranny, chink, spic, kike | slurs with a real harmless sense (coon: Maine Coon; negro: Spanish; jap; homo) only in context in default mode |
| Sexual vulgarity and sexual slang | cock, pussy, cum, coom, coochie, goonsack | a deez-nuts joke is not hidden; "booty", "balls" alone are not |
| Threats and self-harm incitement aimed at a person | kys, kill yourself, i will kill you, hope you die | an untargeted death wish ("i want to die", "you will kill yourself if you eat that") is not |
| Hate about a protected group | kill all muslims, white power | hate that uses no listed word: out of reach |
| Disguised spellings of the above | f*ck, fuk, sh1t, f u c k, b!tch | self-censored euphemisms (ahh, dih, shi) are not |
| Usernames and emotes containing the above | @xXfuckboyXx, COCKA | peepoPISSED (angry) is not |
| Quoted or mentioned words | "the word bitch" | |

## Not hidden

| Kind | Examples |
|---|---|
| Mild profanity | damn, dammit, hell, crap, heck, bloody, sucks, omg, god, jesus, freaking, frick |
| Plain insults without profanity | stupid, dumb, idiot, moron, loser, noob, trash, clown, bad |
| Twitch emotes and memes without a listed word | KEKW, OMEGALUL, TriHard, monkaS, Kappa, Sadge |
| Non-English curses | tabarnak, bomboclat |
| ASCII art | |

## Ambiguous words (chat mode vs default mode)

Words with a common harmless sense (dick, cock, pussy, coon, homo, hoe, tits) are on the ambiguous list. Clinical
and borderline words (penis, vagina, anus, horny, masturbate, threesome, hookers) are hidden in no mode (2026-11-17,
as all three rulers' labellers judge them). Chat mode (`ProfaneDetector(ambiguous=True, deobfuscate=True)`) hides them everywhere;
default mode hides them only in context: next to a context word (you dick, suck my dick), and a few strong insults at
the start or end of a line. Not "Moby Dick", "Dick Cheney", "Maine Coon", "Rio Negro".

## List entries that contradicted this policy

Removed 2026-11-15 (the user's decision): the plain insults and mild words below, and the plain-insult parts of three
phrase templates (you're stupid/useless, you're a jerk/clown, shut up idiot). pedo, arse and the -ass compounds stay.

Probed 2026-11-14 at HEAD 1d39ce7: each is hidden in default mode ("D") and/or chat mode ("C"). Dev hits = Twitch dev
messages containing it / of those, the labellers hid it.

| Entry (list) | Hidden | Why it contradicts | Dev hits |
|---|---|---|---|
| goddamn, goddam, goddammit, goddamnit (main) | D C | mild: god + damn | 0 |
| bollocks family (main) | D C | mild British | 0 |
| bugger off, bugger all, buggered, buggering (main); bugger (ambiguous) | D C / C | mild British | 0 |
| sod off (main) | D C | mild British | 0 |
| piss off, pissed off, piss-poor, piss-up, piss-easy, pissing contest (main); pissed (ambiguous) | D C / C | the guide leaves "pissed" (angry) visible; "piss" itself is on the hide list | 0; pissed 1/0 |
| screw you (main) | D C | mild | 0 |
| rot in hell, burn in hell (main) | D C | hell is mild; untargeted wish | 0 |
| jackass, douche/douchebag, turd, schmuck, scumbag, butthurt, circlejerk (main) | D C | plain insults or mild slang | turd 1/0, others 0 |
| are you stupid (main) | D C | plain insult (stupid) | 0 |
| pedo, pedos (main) | D C | an accusation, not profanity | 0 |
| half-assed, hardass, smartass, kissass, badassness (main) | D C | "ass" as an intensifier (dev rule: deadass not hidden) | 0 |
| arse, arsehole (main) | D C | British "ass": consistent with the guide (ass hidden), listed as borderline | 0 |
| idiot, moron, imbecile, cretin, tosser (ambiguous + edge) | C, D at a line edge or in context | plain insults: the guide lists idiot, moron as not hidden | idiot 2/0 |
| loser, twit, putz, scum, maggot (ambiguous) | C, D in context | plain insults | loser 5/0 |
| suck (ambiguous) | C, D in context | mild ("sucks" is mild in the guide) | 3/0 |
| perv, horny, porn (ambiguous) | C, D in context | not vulgar; borderline sexual | 0 |

Consistent with the policy and kept: dumbass (2/2 hidden), dipshit, knobhead, bellend, wanker, twat.
