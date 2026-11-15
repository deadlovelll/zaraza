#pragma once

#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <string_view>
#include <unordered_set>
#include <vector>

#include "node/node.hpp"
#include "profane_search/profane_search.hpp"
#include "source_span/source_span.hpp"
#include "tokenizer/tokenizer.hpp"

class SwearWordHider {
public:
    void find_profane_tokens(
        const std::string& text,
        std::vector<Token>& tokens,
        const Trie& trie,
        ProfaneSearch& search
    );
    std::string hide_tokens(
        std::string_view text,
        const std::vector<SourceSpan>& spans
    );
    std::size_t hide_tokens_inplace(
        std::span<char> text,
        const std::vector<SourceSpan>& spans
    );
    bool looks_like_name(std::string_view text, const SourceSpan& span);
    bool in_address(std::string_view text, const SourceSpan& span);
    // Words that make an ambiguous word count next to them: the context list and the main list
    std::unordered_set<std::string> context_words;
    // Words a hidden phrase leaves visible: i will **** you
    std::unordered_set<std::string> common_words;
    // Ambiguous words that need no context at the start or end of a line: moron, stay out of it
    std::unordered_set<std::string> edge_words;
    // Ambiguous words out of context count too, unless they look like a name
    bool ambiguous = false;
    void drop_doubtful(std::string_view text, std::vector<SourceSpan>& spans);
private:
    enum class Context { no, unless_name, yes };
    Context in_context(
        const std::string& text,
        const std::vector<Token>& tokens,
        std::size_t first,
        std::size_t last
    );
    std::uint32_t next_node(const Trie& trie, std::uint32_t node, char32_t ch);
    std::size_t matched_tokens(
        const std::string& text,
        const std::vector<Token>& tokens,
        std::size_t last,
        const Match& match
    );
    std::size_t leading_article(
        const std::string& text,
        const Token& token,
        const Match& match
    );
};