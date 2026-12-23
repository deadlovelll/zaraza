#include <gtest/gtest.h>

#include <span>
#include <string_view>

#include "deobfuscator/deobfuscator.hpp"
#include "deobfuscator/rules.hpp"
#include "deobfuscator/spelling.hpp"
#include "trie_loader/trie_loader.hpp"

using spelling::Choices;
using spelling::Verdict;

TEST(SpellingTest, PolicyCanPreferALaterWordOrKeepTheFirstFallback) {
    const Trie trie = TrieLoader({"cat", "cot", "cut"}).get_trie();
    const Choices pattern[] = {{"c"}, {"aou"}, {"t"}};
    spelling::Spelling result;
    ASSERT_TRUE(spelling::find(trie, pattern, result, [](std::span<const std::string_view>) { return Verdict::accept; }));
    EXPECT_EQ(result[1], "a");
    ASSERT_TRUE(spelling::find(trie, pattern, result, [](std::span<const std::string_view> parts) {
        return parts[1] == "u" ? Verdict::accept : Verdict::fallback;
    }));
    EXPECT_EQ(result[1], "u");
    ASSERT_TRUE(spelling::find(trie, pattern, result, [](std::span<const std::string_view>) { return Verdict::fallback; }));
    EXPECT_EQ(result[1], "a");
}

TEST(SpellingTest, RequiresAWholeWordAndExplicitPermissionToSkip) {
    const Trie trie = TrieLoader({"cat", "cât", "xcake"}).get_trie();
    Choices pattern[] = {{"x"}, {"c"}, {"a", U'â', "â"}, {"t"}};
    spelling::Spelling result;
    EXPECT_FALSE(spelling::find(trie, pattern, result, [](std::span<const std::string_view>) { return Verdict::accept; }));
    pattern[0].skippable = true;
    ASSERT_TRUE(spelling::find(trie, pattern, result, [](std::span<const std::string_view>) { return Verdict::accept; }));
    EXPECT_EQ(result[2], "a");
    pattern[2].letters = {};
    ASSERT_TRUE(spelling::find(trie, pattern, result, [](std::span<const std::string_view>) { return Verdict::accept; }));
    EXPECT_EQ(result[2], "â");
}

TEST(SpellingTest, BoundsTheSearchEvenWhenEveryAlternativeFails) {
    const Trie trie = TrieLoader({"cat"}).get_trie();
    std::string letters(spelling::max_steps, 'x');
    letters += 'c';
    const Choices pattern[] = {{letters}, {"a"}, {"t"}};
    spelling::Spelling result;
    EXPECT_FALSE(spelling::find(trie, pattern, result, [](std::span<const std::string_view>) { return Verdict::accept; }));
}

TEST(DecodingRulesTest, SelectsDictionariesByEvidence) {
    EXPECT_EQ(decoding::select_words({.letters = 2, .substitutes = 1, .digits = 1}), decoding::Words::reject);
    EXPECT_EQ(decoding::select_words({.letters = 3, .substitutes = 1, .digits = 1}), decoding::Words::any);
    EXPECT_EQ(decoding::select_words({.letters = 1, .substitutes = 3, .digits = 3}), decoding::Words::main_only);
    EXPECT_EQ(decoding::select_words({.letters = 1, .substitutes = 3, .digits = 3, .long_number = true}), decoding::Words::reject);
    EXPECT_EQ(decoding::select_words({.letters = 1, .masks = 5, .initial = true}), decoding::Words::prefer_main);
    EXPECT_EQ(decoding::select_words({.letters = 2, .masks = 5, .inner_masks = true}), decoding::Words::prefer_main);
}

TEST(DeobfuscatorTest, OnlyMainDictionaryWordsCanBeGlued) {
    Deobfuscator decoder;
    decoder.load_glue_words({"abc"}, {{"go", 0}});
    const Trie trie = TrieLoader({"abc", "abcd"}).get_trie();
    std::string text = "abcdgo abcgo";
    std::vector<Token> tokens = {{0, 6, 0}, {7, 12, 0}};
    decoder.decode(text, tokens, 0, trie);
    EXPECT_EQ(text, "abcdgo abc**");
}
