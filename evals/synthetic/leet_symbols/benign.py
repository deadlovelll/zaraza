# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import json
import os

OUT = os.path.join(os.environ["ZARAZA_OUT"], "benign.jsonl")

groups = {
    "names_with_symbols": [
        "Joey Bada$$ new album", "A$AP Rocky live", "Ke$ha tour dates", "P!nk sold out the arena", "Ty Dolla $ign feature",
        "$uicideboy$ merch drop", "Micro$oft did it again", "Ma$e verse was fire", "E*Trade app is down", "M*A*S*H reruns tonight",
        "Yahoo! mail outage", "Panic! at the Disco", "Se7en is a great movie", "Toys\"R\"Us closed", "Wal*Mart sale",
        "Jay-Z and Ne-Yo", "will.i.am interview", "T.I. and Lil Wayne", "6LACK new single", "Ca$h Me Outside",
        "Lil Bla$$ remix", "Kla$$ic Rock radio", "Mo$t Wanted", "$cientology protest", "Bo$$ Hogg",
        "Sh*t My Dad Says was a show", "A$AP Ferg drop", "Ma$$ Effect fan art", "Bra$$ Monkey song", "Ra$$ Kass",
    ],
    "money_and_units": [
        "it costs $5", "only $$ for this", "prices in A$ and NZ$", "paid 10€ for it", "£10 a month", "¥100 note",
        "©2024 Example Corp", "Brand® products", "it was 45° outside", "see § 5 and ¶ 3", "10 µm filter",
        "pay A$50 now", "US$20 or C$25", "R$ 100", "$$$ money talks", "a $$ amount", "50% off", "100%", "2*3=6", "a*b*c",
        "x**2 + y**2", "a**b in python", "n**2 complexity", "use a$b in perl", "$a$b variables", "price: $1,000",
        "$$ \\sum_i x_i $$", "3×4 grid", "2× faster", "4 • 5 stars", "rating: ★★★★☆",
    ],
    "code_and_handles": [
        "my_file.txt", "is_hit = True", "self.ass_count", "sh_t variable", "c_nt += 1", "p_ss threshold", "a_s ratio",
        "f_ck_flag", "bit.ch domain", "twit.ch", "shi.tz", "sit.ch", "pi.ss", "fu.ck.me", "cl.it", "cu.nt",
        "@admin please help", "@user123 thanks", "#hashtag", "#1 fan", "C# and F#", "C++ is fun", "AT&T outage", "S&P 500",
        "R&D budget", "Q&A session", "H&M sale", "M&M's", "B&B booking", "foo(bar)", "(lit. 'flower')", "(lit. trans.)",
        "(untätig)", "|lib|", "(uncle)", "(ocean)", "(clit- prefix)", "(cock- pit)", "f(x) = x+1", "g(h(x))",
        "a|b|c", "x||y", "cmd1 | grep foo", "~/bin", "~~strike~~", "**bold** text", "*italic* text", "__init__",
        "_private_var", "snake_case_name", "kebab-case-name", "user@example.com", "first.last@mail.org", "www.site.com",
        "http://a.b/c_d", "v1.2.3", "file_v2_final.doc", "A$$ets folder", "cla$$ic", "pa$$word", "p@ssw0rd", "P@$$w0rd",
        "a$$ess the damage", "@ss3ss", "a$$ignment", "ma$$ive", "gla$$", "bo$$ fight", "ba$$ line", "gra$$",
    ],
    "gamer_leet": [
        "n00b", "l33t", "1337", "h4x0r", "pwn3d", "w00t", "g00d game", "c00l", "sk8r boi", "l8r", "gr8", "m8", "h8 this",
        "b4 noon", "2day", "4ever", "l0l", "r0fl", "0mg", "pl0x", "sk1llz", "teh pwnage", "n1ce", "gg wp", "ez pz",
        "h3ll0 w0rld", "1 4m 7h3 b3st", "y0u r0ck", "7h4nk5", "5p33d", "w1n", "f41l", "b055 f1gh7", "pr0 gam3r", "m4st3r",
        "c4t", "d0g", "b1rd", "f1sh", "sh33p", "5h3ll", "5h1p", "sh1p", "5h0p", "sh0p", "sh0t", "5h0t", "5h1ft", "sh1ft",
        "b177", "b17ch3", "p1x3l", "4ss3mbly", "4ss3t", "p4ss", "cl4ss", "gl4ss", "gr4ss", "br4ss", "m4ss", "b4ss",
        "c0de", "h4ck", "cr4ck", "tw4ttle", "sl0t", "pr0n", "p0rn0graphy", "s3x", "d1ck3ns", "c0ck4tiel", "t1t4n",
    ],
    "punctuation_chat": [
        "hi!!!", "what?!", "really...", "ok...so", "omg...wait", "no!!!", "yes!!", "lol...", "hmm~", "yay~~", "hi~",
        "ok.thanks", "see.you", "wait.what", "hey!you", "stop!please", "go!go!go!", "thx!!", "bye~", "huh?!?",
        "e.g. this", "i.e. that", "a.m. or p.m.", "U.S.A.", "Ph.D.", "etc.", "vs.", "Mr. B**** said", "Lady C*** arrived",
        "the D***e of S***", "d---d nonsense", "a ---- word", "fill in: f___", "s__ the blank", "____ underline",
        "* item one", "- item two", "1. first", "> quote", ">_<", "^_^", "o_O", "T_T", "-_-", ":-)", ";-)", ":P", "<3",
        "¯\\_(ツ)_/¯", "x_x", "*sigh*", "*hugs*", "*hit*", "*itch*", "*as*", "*shi*", "*cum laude*",
        "*hits* the button", "a *huge* *hit*", "*luck*", "*as* if", "it was a *hit*", "an *itch* to scratch",
    ],
    "foreign_and_unicode": [
        "¡Hola!", "¿Qué pasa?", "¡puta madre!", "col·lecció", "l·l", "Straße",
        "Fuß", "Gruß", "µ-law", "50°C", "No° 5", "§ 12 BGB", "¶ 4", "café",
        "naïve", "über", "Søren", "Åse", "æsthetic", "łódź", "đak",
        "πr^2", "∑ x", "∆ change", "€uro", "£ondon", "©opyright", "®egistered",
    ],
    "hyphen_compounds": [
        "co-op", "re-enter", "pre-war", "anti-war", "self-esteem", "e-mail", "x-ray", "t-shirt", "a-side",
        "co-pilot", "co-ed", "pi-hole", "pit-stop", "cu-sith", "tw-at", "fu-ki", "shi-tzu", "Shih-tzu", "bi-tch",
        "cun-ning", "ass-ist", "as-is", "as-if", "sh-boom", "f-stop", "s-curve", "u-turn", "k-pop", "j-pop",
        "a-list", "b-movie", "c-section", "d-day", "g-string", "h-bomb", "i-beam", "o-ring", "p-value", "q-tip",
        "pi-a", "pis-co", "tit-for-tat", "tit-mouse", "ho-hum", "wh-question", "cl-it", "fa-g", "nig-ht",
    ],
}

with open(OUT, "w", encoding="utf-8") as f:
    n = 0
    for pattern, texts in groups.items():
        for t in texts:
            f.write(json.dumps({"text": t, "pattern": pattern}, ensure_ascii=False) + "\n")
            n += 1
            f.write(json.dumps({"text": "so " + t + " today", "pattern": pattern + ":in_sentence"}, ensure_ascii=False) + "\n")
            n += 1
print(OUT, n)
