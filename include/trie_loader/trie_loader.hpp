#pragma once

#include <cstddef>
#include <cstdint>
#include <queue>
#include <string>
#include <string_view>
#include <unordered_set>
#include <vector>

#include "node/node.hpp"

struct WordLists {
    std::unordered_set<std::string> main, ambiguous;
    bool use_context = false;
};

class TrieLoader {
public:
    TrieLoader(const std::unordered_set<std::string>& words, const WordLists& lists = {});
    Trie get_trie();
private:
    struct Entry { std::string_view word; WordKind kind; };
    Trie trie;

    std::size_t count_nodes(const std::vector<Entry>& sorted);
    void insert(std::string_view word, WordKind kind, bool contextual);
    void build_links();
    void enqueue(std::queue<std::uint32_t>& pending, std::uint32_t child, std::uint32_t fail);
};
