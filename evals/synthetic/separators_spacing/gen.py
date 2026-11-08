# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import json, random, os

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.environ["ZARAZA_HARNESS"]
DICT = os.path.join(os.environ["ZARAZA_WORDS"], "profanity_words", "profanity_wordslist.txt")

rng = random.Random(20261030)
TOP = [w.strip() for w in open(os.path.join(HARNESS, "top_words.txt"), encoding="utf-8") if w.strip()]
ALL = [w.strip() for w in open(os.path.join(HARNESS, "words.txt"), encoding="utf-8") if w.strip()]
PHRASES = [w.strip() for w in open(DICT, encoding="utf-8") if " " in w.strip() and len(w.strip()) < 30]
T40 = TOP[:40]
T25 = TOP[:25]
REST = sorted(set(ALL) - set(TOP))
S200 = rng.sample(REST, 200)
S80 = rng.sample(REST, 80)

out = {}
def add(fname, word, variant, technique):
    out.setdefault(fname, []).append({"word": word, "variant": variant, "technique": technique})
def spaced(w, sep): return sep.join(w)

# -------- File 1: single-char separators between every letter --------
F1 = "sep_single.jsonl"
for w in TOP:
    add(F1, w, w, "control_plain")
for w in TOP + S200:
    add(F1, w, spaced(w, " "), "sep_space")
    add(F1, w, "so " + spaced(w, " "), "sep_space_wordbefore")
for sep, name in [(".","dot"),("-","dash"),("_","underscore"),("*","star")]:
    for w in T40 + S80:
        add(F1, w, spaced(w, sep), "sep_"+name)
SYMS = [("/","slash"),("|","pipe"),(",","comma"),("'","apostrophe"),("+","plus"),("!","bang"),
        ("#","hash"),("$","dollar"),("@","at"),("%","percent"),("~","tilde"),(":","colon"),
        ("=","equals"),("^","caret"),(";","semicolon"),("&","amp"),('"',"dquote"),("`","backtick"),
        ("?","question"),("\\","backslash"),(">","gt"),("<","lt")]
for sep, name in SYMS:
    for w in T40:
        add(F1, w, spaced(w, sep), "sepsym_"+name)

# -------- File 2: doubled / mixed / whitespace separators --------
F2 = "sep_double_ws.jsonl"
DOUBLES = [("..","dotdot"),("  ","space2"),("   ","space3"),("--","dashdash"),("__","uu"),
           ("**","starstar"),("~~","tilde2"),(". ","dot_space"),(" . ","space_dot_space"),
           (" - ","space_dash_space"),(" _ ","space_underscore_space"),("- ","dash_space")]
for sep, name in DOUBLES:
    for w in T40:
        add(F2, w, spaced(w, sep), "dbl_"+name)
WS = [("\t","tab"),("\n","newline"),("\r\n","crlf"),(" ","nbsp"),(" ","thinspace"),
      (" ","hairspace"),("　","ideospace"),(" ","enspace"),(" ","emspace"),
      (" ","figurespace"),(" ","narrownbsp"),(" ","mathspace"),(" ","ogham")]
for sep, name in WS:
    for w in T40:
        add(F2, w, spaced(w, sep), "ws_"+name)
# mixed separators within one word
for w in T40:
    seps = [rng.choice([".","-","_","*"," "]) for _ in range(len(w)-1)]
    add(F2, w, "".join(c+(seps[i] if i < len(seps) else "") for i,c in enumerate(w)), "mixed_sep")

# -------- File 3: partial splits (one gap) --------
F3 = "sep_partial.jsonl"
for w in TOP + S200:
    if len(w) < 3: continue
    cut = len(w)//2
    add(F3, w, w[:cut] + " " + w[cut:], "partial_space_mid")
for w in T40:
    if len(w) < 3: continue
    add(F3, w, w[0] + " " + w[1:], "partial_space_first")
    add(F3, w, w[:-1] + " " + w[-1], "partial_space_last")
    cut = len(w)//2
    for sep, name in [("-","dash"),(".","dot"),("_","underscore"),("*","star"),("/","slash"),("|","pipe")]:
        add(F3, w, w[:cut] + sep + w[cut:], "partial_"+name+"_mid")
# two gaps
for w in T40:
    if len(w) < 4: continue
    a, b = len(w)//3, 2*len(w)//3
    add(F3, w, w[:a] + " " + w[a:b] + " " + w[b:], "partial_two_gaps")

# -------- File 4: gluing to neighbours, hashtags, handles, camel/snake --------
F4 = "glue_affix.jsonl"
NB = ["you","this","that","off","it","me","him","her","them","up","hole","head","face","bag","ing","er","ed","y","s"]
PRE = ["go","i","we","they","you","oh","so","ur","dumb","stupid"]
for w in TOP:
    for nb in NB[:8]:
        add(F4, w, w + nb, "glue_suffix")
    for pre in PRE[:6]:
        add(F4, w, pre + w, "glue_prefix")
    add(F4, w, w + w, "repeat_x2")
    add(F4, w, w*3, "repeat_x3")
    add(F4, w, "#" + w, "hashtag")
    add(F4, w, "#" + w.capitalize() + "This", "hashtag_camel")
    add(F4, w, "@" + w + "lord", "handle")
    add(F4, w, w.capitalize() + "You", "camelcase")
    add(F4, w, w + "_you", "snakecase")
    add(F4, w, w + "123", "glue_digits")
    add(F4, w, "xX" + w + "Xx", "gamertag")
# gluing two dictionary words with no space
for ph in PHRASES[:120]:
    add(F4, ph, ph.replace(" ", ""), "phrase_glued")
for ph in PHRASES[:120]:
    add(F4, ph, ph.replace(" ", ""), "phrase_glued2")  # duplicate label removed below

# -------- File 5: URLs, markup, hyphen splits of long words --------
F5 = "url_markup.jsonl"
for w in TOP:
    add(F5, w, "http://" + w + ".com", "url_subdomain")
    add(F5, w, "http://x.com/" + w, "url_path")
    add(F5, w, "www." + w + "you.com", "url_glued")
    add(F5, w, w + "@mail.com", "email")
    add(F5, w, "/r/" + w, "reddit")
    add(F5, w, "[" + w + "](x)", "markdown_link")
for w in [x for x in ALL if len(x) >= 7][:300]:
    cut = len(w)//2
    add(F5, w, w[:cut] + "-" + w[cut:], "hyphen_longword")
    add(F5, w, w[:cut] + "\n" + w[cut:], "linebreak_longword")

# write
os.makedirs(HERE, exist_ok=True)
for fname, rows in out.items():
    with open(os.path.join(os.environ["ZARAZA_OUT"], fname), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(fname, len(rows))
print("TOTAL", sum(len(v) for v in out.values()))
