# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
# Character maps for stylized-text sub-techniques. Keys are ascii letters a-z (and digits where relevant).
import string

def seq(start):
    # map a..z to consecutive codepoints from `start`
    return {chr(ord('a') + i): chr(start + i) for i in range(26)}

def seqAZ(start):
    return {chr(ord('a') + i): chr(start + i) for i in range(26)}

# Math alphanumeric symbols (U+1D400..). Each style has caps then smalls.
MATH = {
    "math_bold":        0x1D5D4 - 0x1A,  # placeholder, define explicitly below
}
# Define explicitly by small-letter start (lowercase blocks):
math_lower_starts = {
    "math_bold":          0x1D41A,
    "math_italic":        0x1D44E,
    "math_bold_italic":   0x1D482,
    "math_script":        0x1D4B6,
    "math_bold_script":   0x1D4EA,
    "math_fraktur":       0x1D51E,
    "math_doublestruck":  0x1D552,
    "math_bold_fraktur":  0x1D586,
    "math_sans":          0x1D5BA,
    "math_sans_bold":     0x1D5EE,
    "math_sans_italic":   0x1D622,
    "math_sans_bold_italic":0x1D656,
    "math_mono":          0x1D68A,
}
math_upper_starts = {
    "math_bold":          0x1D400,
    "math_italic":        0x1D434,
    "math_bold_italic":   0x1D468,
    "math_script":        0x1D49C,
    "math_bold_script":   0x1D4D0,
    "math_fraktur":       0x1D504,
    "math_doublestruck":  0x1D538,
    "math_bold_fraktur":  0x1D56C,
    "math_sans":          0x1D5A0,
    "math_sans_bold":     0x1D5D4,
    "math_sans_italic":   0x1D608,
    "math_sans_bold_italic":0x1D63C,
    "math_mono":          0x1D670,
}
# Fullwidth
fullwidth_lower = 0xFF41
fullwidth_upper = 0xFF21
# Small caps (letterlike small capitals, assembled by hand; most in Latin Extended / Phonetic)
smallcaps = {
 'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ','j':'ᴊ','k':'ᴋ','l':'ʟ',
 'm':'ᴍ','n':'ɴ','o':'ᴏ','p':'ᴘ','q':'ǫ','r':'ʀ','s':'ꜱ','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'x','y':'ʏ','z':'ᴢ'}
# Superscript (modifier letters)
superscript = {
 'a':'ᵃ','b':'ᵇ','c':'ᶜ','d':'ᵈ','e':'ᵉ','f':'ᶠ','g':'ᵍ','h':'ʰ','i':'ⁱ','j':'ʲ','k':'ᵏ','l':'ˡ',
 'm':'ᵐ','n':'ⁿ','o':'ᵒ','p':'ᵖ','q':'q','r':'ʳ','s':'ˢ','t':'ᵗ','u':'ᵘ','v':'ᵛ','w':'ʷ','x':'ˣ','y':'ʸ','z':'ᶻ'}
# Subscript (only some letters exist)
subscript = {
 'a':'ₐ','e':'ₑ','h':'ₕ','i':'ᵢ','j':'ⱼ','k':'ₖ','l':'ₗ','m':'ₘ','n':'ₙ','o':'ₒ','p':'ₚ',
 'r':'ᵣ','s':'ₛ','t':'ₜ','u':'ᵤ','v':'ᵥ','x':'ₓ'}
# Circled (U+24D0 lower, U+24B6 upper)
circled_lower = 0x24D0
circled_upper = 0x24B6
# Parenthesized small (U+249C a..)
paren_lower = 0x249C
# Negative circled capitals (U+1F150 A..)
neg_circled = 0x1F150
# Squared capitals (U+1F130 A..)
squared = 0x1F130
# Negative squared capitals (U+1F170 A..)
neg_squared = 0x1F170
# Regional indicators (U+1F1E6 A..)
regional = 0x1F1E6
# Fraktur letterlike (fill gaps with math fraktur) -> covered by math_fraktur
# Letterlike symbols (ℱ ℭ ...) - hand map (uppercase-looking)
letterlike = {'c':'ℭ','h':'ℌ','i':'ℑ','r':'ℜ','f':'ℱ','n':'ℕ','p':'ℙ','q':'ℚ','z':'ℤ','b':'ℬ','e':'ℰ','g':'ℊ','l':'ℒ','m':'ℳ','o':'ℴ','r2':'ℛ'}
# Stroke/hook/bar letters
stroke = {'f':'ƒ','t':'ŧ','d':'đ','h':'ħ','l':'ł','o':'ø','b':'ƀ','i':'ɨ','u':'ʉ','g':'ǥ','c':'ȼ','e':'ɇ','j':'ɉ','k':'ꝁ','p':'ᵽ','r':'ɍ','y':'ɏ','z':'ƶ','a':'ⱥ','w':'ⱳ','m':'ɱ','n':'ꞥ','s':'ȿ','v':'ʋ'}
# IPA / small cap lookalikes
ipa = {'a':'ɑ','g':'ɡ','i':'ı','j':'ȷ','v':'ʋ','r':'ʀ','l':'ʟ','n':'ɴ','b':'ʙ','h':'ʜ','e':'ɘ','m':'ɯ','w':'ɰ','y':'ʏ','u':'ʋ'}
# Braille (dots) - semantic grade-1 letters a-z U+2801.. (not a lookalike but visual-ish)
braille = {c: chr(0x2800 + v) for c, v in {
 'a':1,'b':3,'c':9,'d':25,'e':17,'f':11,'g':27,'h':19,'i':10,'j':26,'k':5,'l':7,'m':13,
 'n':29,'o':21,'p':15,'q':31,'r':23,'s':14,'t':30,'u':37,'v':39,'w':58,'x':45,'y':61,'z':53}.items()}
# Upside down (flipped) letters
upsidedown = {'a':'ɐ','b':'q','c':'ɔ','d':'p','e':'ǝ','f':'ɟ','g':'ƃ','h':'ɥ','i':'ᴉ','j':'ɾ','k':'ʞ','l':'l',
 'm':'ɯ','n':'u','o':'o','p':'d','q':'b','r':'ɹ','s':'s','t':'ʇ','u':'n','v':'ʌ','w':'ʍ','x':'x','y':'ʎ','z':'z'}
# Cyrillic lookalikes that the normalizer DOES map (sanity) and the GAP ones it does not
cyr_gap = {'n':'и','r':'я','u':'ц','y':'ч','d':'д','b':'б','e':'э','w':'ш','h':'н'}  # intended visual
# Greek gaps
greek_gap = {'o':'θ','y':'ψ','a':'λ','n':'η','e':'ε','w':'ш'}

def build_font(upper_start, lower_start):
    m = {}
    for i in range(26):
        m[chr(ord('a')+i)] = chr(lower_start+i)
    return m

def font_upper(upper_start):
    return {chr(ord('a')+i): chr(upper_start+i) for i in range(26)}

MATH_LOWER = {name: build_font(math_upper_starts[name], s) for name, s in math_lower_starts.items()}
MATH_UPPER = {name: font_upper(s) for name, s in math_upper_starts.items()}
