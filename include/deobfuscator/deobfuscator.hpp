#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <iosfwd>
#include <span>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "deobfuscator/rules.hpp"
#include "deobfuscator/spelling.hpp"
#include "node/node.hpp"
#include "token/token.hpp"

namespace decoding {

constexpr char32_t sequence_code = 0x110000; // Outside Unicode
constexpr std::size_t edge_slots = 1 << 16;
constexpr std::size_t ascii_triples = 1 << 21;
constexpr std::uint64_t prefix_multiplier = 0xC2B2AE3D27D4EB4F;
constexpr std::uint64_t suffix_multiplier = 0xBF58476D1CE4E5B9;

// The low and high bit in each of the eight bytes of a scan window.
constexpr std::uint64_t ones = 0x0101010101010101;
constexpr std::uint64_t high = 128 * ones;

constexpr std::uint64_t zero_bytes(std::uint64_t word) {
    return (word - ones) & ~word & high;
}

constexpr std::uint64_t byte_range(std::uint64_t word, char first, char last) {
    const std::uint64_t low = word & ~high;
    return (low + (128 - first) * ones) & ~(low + (127 - last) * ones) & ~word & high;
}

constexpr std::uint64_t any_byte(std::uint64_t word, std::string_view chars) {
    std::uint64_t bits = 0;
    for (char c : chars) bits |= zero_bytes(word ^ (c * ones));
    return bits;
}

} // namespace decoding

class Deobfuscator {
    // A word can be both ranked and on the main list.
    struct GlueWord { std::size_t rank = SIZE_MAX; bool main = false; };
    struct WordHash : std::hash<std::string_view> { using is_transparent = void; };
    struct CodePoint { int value; std::size_t width; };
    struct Substitution { std::string key, letters; };
    struct Glyph { std::string letters, flipped; bool turns = false; };
    std::array<Glyph, 128> ascii;
    std::unordered_map<char32_t, Glyph> other;
    std::array<std::vector<Substitution>, 128> sequences;
    std::unordered_map<std::string, GlueWord, WordHash, std::equal_to<>> glue;
    std::vector<bool> glue_edges;

public:
    Trie context_trie;

    Deobfuscator() {
        for (char c : alphabet.substr(1)) ascii[c].letters = c;
        const std::string_view letters = alphabet.substr(alphabet.find('a'));
        for (unsigned c = 0; c < ascii.size(); ++c) {
            if (decoding::mask(c) || decoding::weak(c)) ascii[c].letters = letters;
        }
    }

    void load_substitutions(const std::string& path);
    std::unordered_set<std::string> load_glue_words(std::istream& file, const std::unordered_set<std::string>& words, bool full);
    void decode(std::string& text, std::vector<Token>& tokens, std::size_t first, const Trie& trie, bool lite = false) const;

private:
    CodePoint read_utf8(std::string_view text) const;
    std::string_view part(std::string_view text, Token token) const {
        return text.substr(token.start, token.end - token.start);
    }
    std::string_view gap(std::string_view text, Token left, Token right) const {
        return text.substr(left.end, right.start - left.end);
    }
    bool single_letter(std::string_view text, Token token) const;
    void merge(std::string& text, Token& left, Token right) const;
    void reverse_utf8(std::string& text, Token token) const;
    std::size_t reverse_overridden(std::string& text, std::vector<Token>& tokens, std::size_t first) const;

    bool joinable(std::string_view text, Token left, Token right) const;
    bool is_color(std::string_view text, Token token) const;
    bool has_marks(std::string_view word) const;
    bool needs_decoding(const std::string& text, Token token) const;
    Token extend_window(std::string_view text, Token first, Token last, std::size_t floor) const;
    std::size_t next_marker(std::string_view text, std::size_t pos) const;

    const Glyph* lookup_glyph(char32_t code) const;
    bool decode_chunk(std::string& text, Token chunk, const Trie& trie, bool whole) const;

    std::string_view word_edge(std::string_view word, std::size_t length, bool suffix) const {
        return word.substr(suffix ? word.size() - length : 0, length);
    }
    std::uint32_t edge(std::string_view word, std::size_t length, bool suffix = false) const;
    bool has_edge(std::string_view word, std::size_t length) const {
        return glue_edges[edge(word, length)] || glue_edges[edge(word, length, true)];
    }
    GlueWord lookup(std::string_view word) const {
        decltype(glue)::const_iterator it = glue.find(word);
        return it == glue.end() ? GlueWord{} : it->second;
    }
    bool is_split_word(std::string_view text, Token left, Token right, const Trie& trie) const;
    bool can_segment(std::string_view text, std::size_t limit, bool allow_swear) const;
    void decode_glued(std::string& text, Token& token, const Trie& trie) const;
    std::size_t join_across_gaps(std::string& text, std::span<Token> tokens, const Trie& trie) const;
};
