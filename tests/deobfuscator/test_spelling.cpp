#include <gtest/gtest.h>
#include <sstream>

#include "deobfuscator/deobfuscator.hpp"
#include "deobfuscator/rules.hpp"
#include "deobfuscator/spelling.hpp"
#include "trie_loader/trie_loader.hpp"

using spelling::Choices;

TEST(SpellingTest, PolicyCanPreferALaterWordOrKeepTheFirstFallback) {
    const WordLists lists{{"cut"}, {"cat", "cot", "cut"}, true};
    const Trie trie = TrieLoader({"cat", "cot", "cut"}, lists).get_trie();
    const Choices pattern[] = {{"c"}, {"aou"}, {"t"}};
    spelling::Spelling result;
    ASSERT_TRUE(spelling::find(trie, pattern, result, decoding::Words::any));
    EXPECT_EQ(result[1], "a");
    ASSERT_TRUE(spelling::find(trie, pattern, result, decoding::Words::prefer_main));
    EXPECT_EQ(result[1], "u");
    EXPECT_TRUE(spelling::find(trie, pattern, result, decoding::Words::main_only));
    const Choices fallback[] = {{"c"}, {"ao"}, {"t"}};
    ASSERT_TRUE(spelling::find(trie, fallback, result, decoding::Words::prefer_main));
    EXPECT_EQ(result[1], "a");
    EXPECT_FALSE(spelling::find(trie, fallback, result, decoding::Words::main_only));
}

TEST(SpellingTest, VariantIsNotAMaskFallbackUnlessTheMainListIsEmpty) {
    const Choices pattern[] = {{"c"}, {"a"}, {"t"}};
    spelling::Spelling result;
    const Trie restricted = TrieLoader({"cat", "cot"}, {{"cot"}, {}}).get_trie();
    EXPECT_FALSE(spelling::find(restricted, pattern, result, decoding::Words::prefer_main));
    EXPECT_TRUE(spelling::find(restricted, pattern, result, decoding::Words::any));
    const Trie unrestricted = TrieLoader({"cat"}).get_trie();
    EXPECT_TRUE(spelling::find(unrestricted, pattern, result, decoding::Words::prefer_main));
    EXPECT_FALSE(spelling::find(unrestricted, pattern, result, decoding::Words::reject));
}

TEST(SpellingTest, RequiresAWholeWordAndExplicitPermissionToSkip) {
    const Trie trie = TrieLoader({"cat", "cât", "xcake"}).get_trie();
    Choices pattern[] = {{"x"}, {"c"}, {"a", U'â', "â"}, {"t"}};
    spelling::Spelling result;
    EXPECT_FALSE(spelling::find(trie, pattern, result, decoding::Words::any));
    pattern[0].skippable = true;
    ASSERT_TRUE(spelling::find(trie, pattern, result, decoding::Words::any));
    EXPECT_EQ(result[2], "a");
    pattern[2].letters = {};
    ASSERT_TRUE(spelling::find(trie, pattern, result, decoding::Words::any));
    EXPECT_EQ(result[2], "â");
}

TEST(SpellingTest, BoundsTheSearchEvenWhenEveryAlternativeFails) {
    const Trie trie = TrieLoader({"cat"}).get_trie();
    std::string letters(spelling::max_steps, 'x');
    letters += 'c';
    const Choices pattern[] = {{letters}, {"a"}, {"t"}};
    spelling::Spelling result;
    EXPECT_FALSE(spelling::find(trie, pattern, result, decoding::Words::any));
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
    const WordLists lists{{"abc"}, {}};
    std::istringstream ranks("go\n");
    decoder.load_glue_words(ranks, lists.main, true);
    const Trie trie = TrieLoader({"abc", "abcd"}, lists).get_trie();
    std::string text = "abcdgo abcgo";
    std::vector<Token> tokens = {{0, 6, 0}, {7, 12, 0}};
    decoder.decode(text, tokens, 0, trie);
    EXPECT_EQ(text, "abcdgo abc**");
}

TEST(DeobfuscatorTest, RankedWordsKeepBothRoles) {
    const WordLists lists{{"abc", "abcd", "abcde", "xyz"}, {}};
    const Trie trie = TrieLoader(lists.main, lists).get_trie();
    Deobfuscator decoder;
    std::istringstream ranks("go\nabc\n");
    decoder.load_glue_words(ranks, lists.main, true);
    std::string text = "abcgo xyzabc ab cd abc de";
    std::vector<Token> tokens = {{0, 5, 0}, {6, 12, 0}, {13, 15, 0}, {16, 18, 0}, {19, 22, 0}, {23, 25, 0}};
    decoder.decode(text, tokens, 0, trie);
    EXPECT_EQ(text, "abcgo xyz*** ab*cd abc de");
}
