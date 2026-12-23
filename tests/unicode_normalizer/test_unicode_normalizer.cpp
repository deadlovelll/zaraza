#include <gtest/gtest.h>
#include <clocale>
#include <initializer_list>
#include <vector>

#include "combining_marks.hpp"
#include "unicode_normalizer/unicode_normalizer.hpp"

static std::string utf8(char32_t code_point) {
    if (code_point < 0x80) {
        return std::string(1, static_cast<char>(code_point));
    }
    if (code_point < 0x800) {
        return {static_cast<char>(0xC0 | (code_point >> 6)), static_cast<char>(0x80 | (code_point & 0x3F))};
    }
    if (code_point < 0x10000) {
        return {
            static_cast<char>(0xE0 | (code_point >> 12)), static_cast<char>(0x80 | ((code_point >> 6) & 0x3F)),
            static_cast<char>(0x80 | (code_point & 0x3F))
        };
    }
    return {
        static_cast<char>(0xF0 | (code_point >> 18)), static_cast<char>(0x80 | ((code_point >> 12) & 0x3F)),
        static_cast<char>(0x80 | ((code_point >> 6) & 0x3F)), static_cast<char>(0x80 | (code_point & 0x3F))
    };
}

class UnicodeNormalizerTest : public ::testing::Test {
protected:
    UnicodeNormalizer normalizer;
};

TEST_F(UnicodeNormalizerTest, NumbersAndSymbolsUnchanged) {
    std::string text = "1234!@#$%^&*()";
    std::string expected = text;
    text = normalizer.normalize(text);
    EXPECT_EQ(text, expected);
}

TEST_F(UnicodeNormalizerTest, ByteLengthChanges) {
    // U+023E (2 bytes) lowercases to U+2C66 (3 bytes)
    std::string text = "Ⱦ";
    text = normalizer.normalize(text);
    EXPECT_EQ(text, "ⱦ");
}

TEST_F(UnicodeNormalizerTest, EmojiAndCjkUnchanged) {
    std::string text = "😀 漢字";
    std::string expected = text;
    text = normalizer.normalize(text);
    EXPECT_EQ(text, expected);
}

TEST_F(UnicodeNormalizerTest, InvalidUtf8BytesPreserved) {
    // stray continuation byte, invalid 0xFF and a truncated 2-byte sequence at the end
    std::string text = std::string("A\x80" "B\xFF" "C\xC3", 6);
    text = normalizer.normalize(text);
    EXPECT_EQ(text, std::string("a\x80" "b\xFF" "c\xC3", 6));
    std::string three = std::string("\xE0\x80\x80" "\xED\xA0\x80" "x\xE3\x81\x82", 10);
    EXPECT_EQ(normalizer.normalize(std::string_view(three).substr(0, 9)), three.substr(0, 9));
}

TEST_F(UnicodeNormalizerTest, AllAsciiCharacters) {
    std::string text;
    std::string expected;
    for (int c = 0; c < 128; ++c) {
        text.push_back(static_cast<char>(c));
        expected.push_back(static_cast<char>(c >= 'A' && c <= 'Z' ? c - 'A' + 'a' : c));
    }
    text = normalizer.normalize(text);
    EXPECT_EQ(text, expected);
}

TEST_F(UnicodeNormalizerTest, IndependentOfTurkishLocale) {
    const char* previous = std::setlocale(LC_CTYPE, nullptr);
    std::string saved = previous ? previous : "C";

    const char* turkish = nullptr;
    for (const char* name : {"tr_TR.ISO8859-9", "tr_TR.ISO-8859-9", "tr_TR", "tr_TR.UTF-8"}) {
        turkish = std::setlocale(LC_CTYPE, name);
        if (turkish) break;
    }
    if (!turkish) {
        GTEST_SKIP() << "no Turkish locale installed";
    }

    std::string text = "I";
    text = normalizer.normalize(text);
    std::setlocale(LC_CTYPE, saved.c_str());
    EXPECT_EQ(text, "i");
}

TEST_F(UnicodeNormalizerTest, CyrillicAndEmojiKept) {
    std::string text = "дядя 😀 漢字";
    std::string expected = text;
    text = normalizer.normalize(text);
    EXPECT_EQ(text, expected);
}

TEST_F(UnicodeNormalizerTest, GreekFinalSigma) {
    std::string text = "ΚΟΣΜΟΣ κόσμος";
    text = normalizer.normalize(text);
    // koomoo koomoo: Σ and ς fold to σ, which looks like o. Κ and Μ look like K and M, small κ and μ follow them
    EXPECT_EQ(text, "koomoo koomoo");
}

TEST_F(UnicodeNormalizerTest, CyrillicLettersWithMarkKept) {
    std::string text = "хуй ХУЙ ў Ў ї Ї";
    text = normalizer.normalize(text);
    // xyй xyй ў ў ї ї: х and у look like Latin x and y, й, ў, ї keep their marks
    EXPECT_EQ(text, "xyй xyй ў ў ї ї");
}

TEST_F(UnicodeNormalizerTest, CompatibilityFormsStableOnSecondPass) {
    std::vector<char32_t> changed;
    for (char32_t code_point : {
        U'\u03F2', U'\U0001D6A6', U'\U0001D6D3', U'\U0001D70D', U'\U0001D747', U'\U0001D781', U'\U0001D7BB', U'\U0001DF95'
    }) {
        std::string once = normalizer.normalize(utf8(code_point));
        if (normalizer.normalize(once) != once) {
            changed.push_back(code_point);
        }
    }
    EXPECT_EQ(changed, std::vector<char32_t>{});
}

TEST_F(UnicodeNormalizerTest, SourceSpansPointToOriginalCharacters) {
    std::string text = "Ｆu​ß";
    EXPECT_EQ(normalizer.normalize(text), "fuss");
    EXPECT_EQ(normalizer.map_to_source(text, {{0, 4, '\0'}}, {}), (std::vector<SourceSpan>{{0, 9, 3}}));
    EXPECT_EQ(normalizer.map_to_source(text, {{1, 3, '\0'}}, {}), (std::vector<SourceSpan>{{3, 9, 2}}));
    EXPECT_EQ(normalizer.map_to_source(text, {{0, 1, '\0'}, {2, 4, '\0'}}, {}), (std::vector<SourceSpan>{{0, 3, 1}, {7, 9, 1}}));

    std::string decomposed = "хй";
    EXPECT_EQ(normalizer.map_to_source(decomposed, {{0, 3, '\0'}}, {}), (std::vector<SourceSpan>{{0, 6, 2}}));
}

TEST_F(UnicodeNormalizerTest, AsciiSpansKeepDoubtAndAccountForTrailingMarks) {
    std::vector<Token> tokens = {{0, 3, 0, 1}};
    EXPECT_EQ(normalizer.map_to_source("ABC more", tokens, {}), (std::vector<SourceSpan>{{0, 3, 3, 1}}));
    EXPECT_EQ(normalizer.map_to_source("ABC\u200B", tokens, {}), (std::vector<SourceSpan>{{0, 6, 3, 1}}));
}

TEST_F(UnicodeNormalizerTest, SpacedWordAndItsSuffixShareTheFinalBoundary) {
    std::vector<Token> tokens = {{0, 5, ' '}, {2, 5, ' '}};
    EXPECT_EQ(normalizer.map_to_source("a b c", tokens, {}), (std::vector<SourceSpan>{{0, 5, 5}}));
}

TEST_F(UnicodeNormalizerTest, ShortAsciiBatchAppendsOnlyItsInput) {
    for (std::size_t n = 1; n < 64; ++n) {
        std::string text = "x" + std::string(n, 'A');
        std::string result = "x";
        EXPECT_EQ(normalizer.normalize_batch(text, 1, result), text.size());
        EXPECT_EQ(result, "x" + std::string(n, 'a'));
    }
}

TEST_F(UnicodeNormalizerTest, OverridePagesKeepOrdinaryMappings) {
    UnicodeNormalizer decoded(true);
    EXPECT_EQ(normalizer.normalize("ß © ﬃ 🇩🇪"), "ss © ffi 🇩🇪");
    EXPECT_EQ(decoded.normalize("ß © ﬃ 🇩🇪"), "B C ffi 🇩🇪");
}

TEST_F(UnicodeNormalizerTest, NestedMatchPreservesSharedExpansion) {
    std::vector<Token> tokens = {{0, 3, 0}, {1, 2, 0}, {2, 6, 0}};
    EXPECT_EQ(normalizer.map_to_source("abﬃx", tokens, {}), (std::vector<SourceSpan>{{0, 6, 4}}));
}

TEST_F(UnicodeNormalizerTest, SharedExpansionIncludesInvisibleSuffix) {
    std::vector<Token> tokens = {{0, 1, 0, 2}, {1, 3, 0, 1}};
    EXPECT_EQ(normalizer.map_to_source("ﬃ\u200B", tokens, {}), (std::vector<SourceSpan>{{0, 6, 1, 2}}));
}

TEST_F(UnicodeNormalizerTest, MarkUsesLastEmittedLetterAcrossDroppedBytes) {
    std::string text = "ب\u200B\u064E X";
    EXPECT_EQ(normalizer.normalize(text), "ب\u064E x");
    EXPECT_EQ(normalizer.map_to_source(text, {{0, 4, 0}, {5, 6, 0}}, {}),
              (std::vector<SourceSpan>{{0, 7, 2}, {8, 9, 1}}));
}

TEST_F(UnicodeNormalizerTest, BatchesWithAsciiBlocksMatchWholeText) {
    std::string ascii;
    for (int i = 0; i < 20; ++i) {
        ascii += "@AZ[`az{ ";
    }
    std::vector<std::string> texts = {ascii, "\u0301" + ascii};
    for (std::size_t before : {63u, 64u, 65u, 128u}) {
        for (const std::string& piece : {"\u0301", "\u0E48", "\u00DF", "\uFB01", "\U0001F1FA\U0001F1F8", "\xff", "\u0438\u0306"}) {
            texts.push_back(std::string(before, 'A') + piece + std::string(70, 'B'));
        }
    }
    for (const std::string& text : texts) {
        std::string batched;
        for (std::size_t pos = 0; pos < text.size();) {
            pos = normalizer.normalize_batch(text, pos, batched);
        }
        EXPECT_EQ(batched, normalizer.normalize(text)) << text;
    }
}

TEST_F(UnicodeNormalizerTest, SourceSpansFromBatchStartsMatchWholeText) {
    std::string text = "Ｆu​ß fuß";
    std::vector<Token> tokens = {{0, 4, '\0'}, {5, 9, '\0'}};
    std::vector<SourceSpan> spans = {{0, 9, 3}, {10, 14, 3}};
    EXPECT_EQ(normalizer.map_to_source(text, tokens, {}), spans);
    EXPECT_EQ(normalizer.map_to_source(text, tokens, {{10, 5}}), spans);
    EXPECT_EQ(normalizer.map_to_source(text, tokens, {{9, 4}, {11, 6}}), spans);
    EXPECT_EQ(normalizer.map_to_source(text, {{6, 9, '\0'}}, {{11, 6}}), (std::vector<SourceSpan>{{11, 14, 2}}));
}

TEST_F(UnicodeNormalizerTest, MarksOfOwnScriptKept) {
    std::string text = "ไม้ ส้้ كُسّ か\u3099 क\u093E";
    std::string expected = text;
    text = normalizer.normalize(text);
    EXPECT_EQ(text, expected);
}

TEST_F(UnicodeNormalizerTest, EveryMarkRemovedInsideLatinWord) {
    std::vector<char32_t> kept;
    for (const CombiningMarks& marks : combining_marks) {
        for (char32_t mark = marks.first; mark <= marks.last; ++mark) {
            std::string text = "s" + utf8(mark) + "hit";
            text = normalizer.normalize(text);
            if (text != "shit") {
                kept.push_back(mark);
            }
        }
    }
    EXPECT_EQ(kept, std::vector<char32_t>{});
}

TEST_F(UnicodeNormalizerTest, EveryMarkKeptAfterLetterOfItsScript) {
    std::vector<char32_t> removed;
    for (const CombiningMarks& marks : combining_marks) {
        for (char32_t mark = marks.first; marks.letter != 0 && mark <= marks.last; ++mark) {
            std::string expected = utf8(marks.letter);
            expected = normalizer.normalize(expected);
            std::string text = utf8(marks.letter) + utf8(mark);
            text = normalizer.normalize(text);
            if (text != expected + utf8(mark)) {
                removed.push_back(mark);
            }
        }
    }
    EXPECT_EQ(removed, std::vector<char32_t>{});
}

TEST_F(UnicodeNormalizerTest, FlagsKept) {
    std::string text = "\U0001F1FA\U0001F1F8 \U0001F1E6\U0001F1F7\U0001F1F8\U0001F1EA";  // 🇺🇸 🇦🇷🇸🇪, letters would spell arse
    std::string expected = text;
    text = normalizer.normalize(text);
    EXPECT_EQ(text, expected);
}

struct NormalizationCase {
    const char* name;
    const char* input;
    const char* expected;
};

class NormalizationTest : public testing::TestWithParam<NormalizationCase> {};

TEST_P(NormalizationTest, Normalizes) {
    auto [name, input, expected] = GetParam();
    EXPECT_EQ(UnicodeNormalizer().normalize(input), expected);
}

static const NormalizationCase cases[] = {
    {"AllUppercase", "HELLO", "hello"},
    {"MixedCase", "HeLLo WoRLd", "hello world"},
    {"AlreadyLowercase", "already lowercase", "already lowercase"},
    {"MixedLettersAndSymbols", "Sh!Th0u$e @2026", "sh!th0u$e @2026"},
    {"EmptyString", "", ""},
    {"CyrillicUppercase", "БЛЯТЬ", "бляtb"},  // Т and Ь look like Latin T and b
    {"CyrillicAndLatinMixed", "ПрИвЕт WoRLd", "пpиbet world"},  // пpиbet world: р, в, Е, т look like Latin p, b, e, t
    {"LatinDiacriticsStripped", "ÜBER ÇA ÉTÉ", "uber ca ete"},
    {"Greek", "ΣΟΦΊΑ", "ooφia"},  // ooφia: σ, Ο, ι, Α look like Latin o, o, i, a
    {"TurkishDottedCapitalI", "İ", "i"},
    {"FullwidthLetters", "ＦＵＣＫ ｆｕｃｋ", "fuck fuck"},
    {"PlainAsciiUnchanged", "fuck you", "fuck you"},
    {"OnlyInvisibleChars", "​‌‍﻿", ""},
    {"ZeroWidthSpace", "f​u​c​k", "fuck"},
    {"ZeroWidthJoinerAndNonJoiner", "f‌uc‍k", "fuck"},
    {"SoftHyphen", "fu­ck", "fuck"},
    {"WordJoiner", "sh⁠it", "shit"},
    {"ByteOrderMarkAtStartAndInside", "﻿fu﻿ck", "fuck"},
    {"BidiEmbeddingsAndOverrides", "‪fu‮ck‬", "fuck"},
    {"BidiIsolatesAndMarks", "⁦f‎u‏c⁩k", "fuck"},
    {"VariationSelectors", "f️u︀ck", "fuck"},
    {"VariationSelectorSupplement", "fu\U000E0100ck", "fuck"},
    {"TagCharacters", "f\U000E0001u\U000E0041ck", "fuck"},
    {"HangulFiller", "fㅤuck", "fuck"},
    {"EmojiVariationSelectorRemoved", "☺️", "☺"},
    {"WhitespaceKeptNoBreakSpaceBecomesSpace", "a b\tc\nd\u00A0e", "a b\tc\nd e"},
    {"InvisibleCharsInsideUppercaseLatin", "F\u200BU\u00ADC\u2060K", "fuck"},
    {"InvisibleCharsInsideUppercaseCyrillic", "\uFEFFСУ\u200BКА\u202E", "cyka"},  // С, У, К, А look like Latin C, y, K, A
    {"MathematicalBoldItalicScript", "𝐟𝐮𝐜𝐤 𝙛𝙪𝙘𝙠 𝓯𝓾𝓬𝓴", "fuck fuck fuck"},
    {"MathematicalFrakturDoubleStruckMonospace", "𝔣𝔲𝔠𝔨 𝕗𝕦𝕔𝕜 𝚏𝚞𝚌𝚔", "fuck fuck fuck"},
    {"MathematicalBoldCapitalsAreLowered", "𝐅𝐔𝐂𝐊", "fuck"},
    {"CircledLetters", "ⓕⓤⓒⓚ ⒻⓊⒸⓀ", "fuck fuck"},
    {"SquaredLetters", "🄵🅄🄲🄺", "fuck"},
    {"ParenthesizedLettersLoseParentheses", "⒡⒰⒞⒦ 🄕🄤🄒🄚", "fuck fuck"},
    {"ParenthesizedMultiDigitNumberKept", "⑽", "(10)"},
    {"SuperscriptModifierLetters", "ᶠᵘᶜᵏ", "fuck"},
    {"Ligatures", "ﬁnger ﬀ ﬆ", "finger ff st"},
    {"MiscCompatibilitySymbols", "™ ½ ㎏ Ⅳ ① ℌ ſ …", "tm 1\u20442 kg iv 1 h s ..."},
    {"SpecialSpacesBecomeSpace", "a\u2002b\u3000c", "a b c"},
    {"SeparatorsAndBrailleBlankBecomeSpace", "a\u2000b\u1680c\u2028d\u2029e\u2800f", "a b c d e f"},
    {"CompatibilityLettersWithInvisibleChars", "Ｓ\u200BＨ\u00ADＩＴ", "shit"},
    {"TitlecaseDigraphLosesCaron", "ǅ", "dz"},
    {"SharpS", "ß ẞ", "ss ss"},
    {"SharpSInsideWords", "STRAẞE Straße", "strasse strasse"},
    {"GreekCapitalWithProsgegrammeni", "ᾈ", "a"},
    {"CherokeeFoldsToCapitals", "ꭰ Ꭰ", "d d"},  // both fold to Ꭰ, which looks like Latin D
    {"KelvinAndAngstromSigns", "\u212A \u212B", "k a"},
    {"AccentedObfuscation", "fùck fúck fûck fück fŭck fǔck", "fuck fuck fuck fuck fuck fuck"},
    {"MultipleMarksOnOneLetter", "ǖ ǛȐ", "u ur"},
    {"CyrillicYoBecomesYe", "ЁБАНЫЙ ёб", "eбahый eб"},  // eбahый eб: е, А, Н look like Latin e, A, H
    {"DecomposedCyrillicLettersWithMarkKept", "хуи\u0306 ХУИ\u0306 у\u0306 У\u0306 і\u0308 І\u0308 и\u0323\u0306 и\u0301\u0306", "xyй xyй ў ў ї ї й и"},
    {"CanonicalSingletonsReplaced", "\u037E \u2329 \uF900", "; \u3008 \u8C48"},
    {"StrikethroughAndUnderline", "f\u0336u\u0336c\u0336k\u0336 s\u0332h\u0332i\u0332t\u0332", "fuck shit"},
    {"ZalgoText", "f\u0315\u0321\u0358u\u035Ec\u0489\u0483k", "fuck"},
    {"DecomposedAccentsStripped", "fu\u0300ck E\u0301TE\u0301", "fuck ete"},
    {"IndicMarksKept", "चूतिया क़", "चूतिया क़"},
    {"MarksOfOtherScriptsRemoved", "s\u0E48hit s\u0E48\u0E48hit f\u064Fuck с\u0650ука क\u0E48 s\u093Ehit", "shit shit fuck cyka क shit"},
    {"HangulUnchanged", "한국어", "한국어"},
    {"ChurchSlavonicCombiningMarks", "сⷠу꙰к꙼аꚞ", "cyka"},  // cyka: с, у, к, а look like Latin c, y, k, a
    {"CyrillicLookalikeInLatinWord", "fuсk", "fuck"},  // Cyrillic с
    {"UppercaseCyrillicLookalikes", "ВІТСН", "bitch"},  // ВІТСН, all Cyrillic
    {"GreekLookalikes", "ΤΙΤ", "tit"},  // ΤΙΤ, all Greek
    {"LookalikeWithDiacritic", "fùсk", "fuck"},  // ù and Cyrillic с
    {"LookalikeAfterCaseFolding", "ꭰ", "d"},  // Cherokee small letter a folds to Ꭰ, which looks like D
    {"CyrillicWordWithoutLookalikesUnchanged", "дядя", "дядя"},
    {"LookalikesIndependentOfCase", "сука СУКА Сука", "cyka cyka cyka"},
    {"SmallCapitals", "ꜰᴜᴄᴋ", "fuck"},
    {"NegativeCircledLetters", "🅕🅤🅒🅚", "fuck"},
    {"NegativeSquaredLetters", "🅵🆄🅲🅺", "fuck"},
    {"RegionalIndicatorsSeparatedByInvisibleChars", "\U0001F1EB​\U0001F1FA​\U0001F1E8​\U0001F1F0", "fuck"},  // 🇫 🇺 🇨 🇰 split by ZWSP
    {"RegionalIndicatorsSeparatedBySpaces", "\U0001F1EB \U0001F1FA \U0001F1E8 \U0001F1F0", "f u c k"},  // 🇫 🇺 🇨 🇰
    {"RegionalIndicatorNextToLetters", "\U0001F1EBuck", "fuck"},  // 🇫uck
    {"SpacingAccentsInsideWord", "f\u00B4uck fu\u02DCck", "fuck fuck"},
    {"CaseFoldingLosesDiacritics", "\u01F0erk \u1E97wat \u0390", "jerk twat i"},
};

INSTANTIATE_TEST_SUITE_P(Examples, NormalizationTest, testing::ValuesIn(cases),
    [](const testing::TestParamInfo<NormalizationCase>& info) { return info.param.name; });
