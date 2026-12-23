#pragma once

#include <span>
#include <string>
#include <string_view>
#include <unordered_set>
#include <vector>

#include "deobfuscator/rules.hpp"
#include "node/node.hpp"
#include "profane_search/profane_search.hpp"
#include "source_span/source_span.hpp"

class SwearWordHider {
public:
    void find_profane_tokens(const std::string& text, std::vector<Token>& tokens, const Trie& trie, ProfaneSearch& search);
    std::string hide_tokens(std::string_view text, const std::vector<SourceSpan>& spans);
    std::size_t hide_tokens_inplace(std::span<char> text, const std::vector<SourceSpan>& spans);
    bool looks_like_name(std::string_view text, const SourceSpan& span);
    bool in_address(std::string_view text, const SourceSpan& span);
    void drop_doubtful(std::string_view text, std::vector<SourceSpan>& spans);

    std::unordered_set<std::string> context_words; // Main words and explicit context clues
    std::unordered_set<std::string> common_words;  // Left visible in phrases
    std::unordered_set<std::string> edge_words;    // Enough on their own at a line boundary
    bool ambiguous = false;
private:
    static constexpr std::size_t short_line = 20;
    enum Doubt : std::uint8_t { certain, unless_name, needs_support };
    Doubt doubt(std::string_view text, std::span<const Token> tokens, std::size_t first, std::size_t last);
    std::string word_at(std::string_view text, const Token& token);
    std::string_view gap(std::string_view text, std::span<const Token> tokens, std::size_t right);
    bool common(const std::string& text, const Token& token);
    bool title_case(std::string_view word);
    static constexpr decoding::Group url_punctuation{"-._~:/?#[]@!$&()*+,;=%"};
    bool alnum(char c) { return decoding::letter(c) || decoding::upper(c) || decoding::digit(c); }
    bool word_char(unsigned char c) { return c >= 128 || alnum(c) || c == '\''; }
};
