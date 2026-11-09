#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string_view>
#include <unordered_map>
#include <vector>

#include "word_filter/word_filter.hpp"

struct Match {
    std::size_t length;
    std::size_t spaces;
    // An ambiguous word: counts only next to a context word (you dick, not Moby Dick)
    bool contextual = false;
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
};
