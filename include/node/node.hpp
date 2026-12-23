#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string_view>
#include <unordered_map>
#include <vector>

#include "word_filter/word_filter.hpp"

enum class WordKind { main, ambiguous, variant };

struct Match {
    std::size_t length;
    std::size_t spaces;
    WordKind kind;
    bool contextual;
};

inline constexpr std::string_view alphabet = " 0123456789abcdefghijklmnopqrstuvwxyz";

struct Node {
    std::array<std::uint32_t, alphabet.size() + 1> ascii{};
    std::unordered_map<char32_t, std::uint32_t> others;
    std::uint32_t fail = 0;
    // Bytes from the root: tells a real child from a fail transition
    std::uint32_t depth = 0;
    std::vector<Match> matches;
};

struct Trie {
    std::vector<Node> nodes;
    std::array<std::uint8_t, 128> columns{};
    std::size_t max_spaces = 0;
    WordFilter filter;
    bool has_main = false;

    const Node& at(std::uint32_t offset) const {
        return *reinterpret_cast<const Node*>(reinterpret_cast<const char*>(nodes.data()) + offset);
    }
    std::uint32_t next(std::uint32_t offset, char32_t ch) const {
        if (ch < columns.size()) {
            return at(offset).ascii[columns[ch]];
        }
        return other_transition(offset, ch);
    }
    std::uint32_t other_transition(std::uint32_t offset, char32_t ch) const {
        for (;;) {
            const Node& node = at(offset);
            std::unordered_map<char32_t, std::uint32_t>::const_iterator it = node.others.find(ch);
            if (it != node.others.end()) {
                return it->second;
            }
            if (offset == 0) {
                return 0;
            }
            offset = node.fail;
        }
    }
};
