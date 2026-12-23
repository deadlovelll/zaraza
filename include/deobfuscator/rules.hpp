#pragma once

#include <array>
#include <string_view>

#include "node/node.hpp"

namespace decoding {

struct Group {
    bool members[256]{};
    consteval Group(std::string_view set) { for (unsigned char c : set) members[c] = true; }
    constexpr bool operator()(unsigned char c) const { return members[c]; }
};

inline constexpr Group mask{"*#-?"}, weak{"^`\"&"}, filler{"._~"}, rare{"hijquvwxy"};
inline constexpr Group leading{"$@+|/\\=!"}, trailing{"$+*#|<{("}, split{" -\n\t._~/"};
inline constexpr Group punctuation{"!\"#$%&()*+-./<=>?@[\\]^_`{|}~"}, latin{"dfgijlnqsuvz"}, initials{"abfns"};
constexpr std::string_view beside = "$@", between = "!|+#";

constexpr unsigned max_gap = 3, max_inner = 6, max_edge = 3, max_stem = 3, max_retry_tokens = 6;
constexpr unsigned common_words = 150, max_piece = 32, max_glued = 255;
constexpr unsigned short_joiners = 300, glue_joiners = 3000, min_long_word = 4, min_glued_word = 3;
constexpr int max_shared_edges = 5;
constexpr bool protect_known_pairs = true, protect_known_words = true, protect_common_phrases = true;

constexpr bool control(unsigned char c) { return (c && c < 9) || (c > 13 && c < 32) || c == 127; }
constexpr bool symbol(char c) { return punctuation(c) || control(c); }
constexpr bool letter(char c) { return c >= 'a' && c <= 'z'; }
constexpr bool digit(char c) { return c >= '0' && c <= '9'; }
constexpr bool upper(char c) { return c >= 'A' && c <= 'Z'; }

constexpr bool separator(char c) {
    return (c >= 9 && c <= 13) || (c >= 32 && c < 127 && !letter(c) && !digit(c));
}

enum Mark { Digit = 1, Letter = 2, Foreign = 4, Latin = 8, Upper = 16 };
inline constexpr std::array<unsigned char, 256> marks = [] {
    std::array<unsigned char, 256> table{};
    for (unsigned c = 0; c < table.size(); ++c) {
        if (digit(c)) table[c] |= Digit;
        if (letter(c)) table[c] |= Letter;
        if (c >= 128) table[c] |= Foreign;
        if (latin(c)) table[c] |= Latin;
        if (upper(c)) table[c] |= Upper;
    }
    return table;
}();

constexpr bool mixed_marks(unsigned seen) {
    return (seen & Upper) || ((seen & Digit) && (seen & (Letter | Foreign))) || ((seen & Foreign) && (seen & Latin));
}

struct Evidence {
    unsigned letters = 0, substitutes = 0, masks = 0, fillers = 0, digits = 0, weak = 0;
    bool long_number = false, stretch = false, inner_masks = false, initial = false;
};

enum class Words { reject, any, prefer_main, main_only };

enum class Verdict { reject, fallback, accept };

constexpr Verdict rank(Words policy, WordKind kind) {
    if (policy == Words::reject) return Verdict::reject;
    if (policy == Words::any || kind == WordKind::main) return Verdict::accept;
    if (policy == Words::prefer_main && kind == WordKind::ambiguous) return Verdict::fallback;
    return Verdict::reject;
}

constexpr Words select_words(const Evidence& e) {
    const unsigned limit = e.inner_masks && e.letters >= 2 ? max_inner : 2;
    bool symbols = e.substitutes && !e.digits && !e.masks && !e.fillers;
    bool heavy = e.letters + e.substitutes >= 4 && !e.weak && !e.fillers && !e.long_number
        && (e.letters < e.substitutes || (e.digits && e.letters < 3));
    bool plain = !e.substitutes && !e.masks && e.fillers < 2 && !e.stretch;
    const Words normal = e.masks ? Words::prefer_main : Words::any;
    // The first matching rule sets both the minimum letter count and the dictionary.
    struct Rule { bool applies; unsigned minimum; Words words; };
    const Rule rules[] = {
        {e.initial,                                  1, Words::prefer_main},
        {plain || e.masks > limit || e.fillers > 3,  0, Words::reject},
        {heavy,                                      1, Words::main_only},
        {symbols,                                    1, Words::any},
        {e.letters < e.substitutes,                  0, Words::reject},
        {e.weak || e.digits,                         3, normal},
        {true,                                       2, normal},
    };
    for (const Rule& rule : rules) {
        if (rule.applies) return e.letters >= rule.minimum ? rule.words : Words::reject;
    }
    return Words::reject;
}

} // namespace decoding
