#pragma once

#include <cstddef>
#include <cstdint>
#include <queue>
#include <string>
#include <unordered_set>

#include "node/node.hpp"

class TrieLoader {
public:
    TrieLoader(const std::unordered_set<std::string>& words, const std::unordered_set<std::string>& contextual = {});
    Trie get_trie();
private:
    Trie trie;

    std::size_t count_nodes(const std::unordered_set<std::string>& words);
    void insert(const std::string& word, bool contextual);
    void build_links();
    void enqueue(std::queue<std::uint32_t>& pending, std::uint32_t child, std::uint32_t fail);
};
