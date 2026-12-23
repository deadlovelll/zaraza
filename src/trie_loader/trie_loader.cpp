#include "trie_loader/trie_loader.hpp"

#include <algorithm>
#include <stdexcept>
#include <string_view>
#include <utility>

#include <utf8proc.h>

TrieLoader::TrieLoader(const std::unordered_set<std::string>& words, const std::unordered_set<std::string>& contextual) {
    trie.filter = WordFilter(words);
    const std::size_t count = count_nodes(words);
    if (count - 1 > UINT32_MAX / sizeof(Node)) throw std::length_error("Dictionary too large");
    trie.nodes.reserve(count);
    trie.nodes.emplace_back();
    for (std::size_t i = 0; i < alphabet.size(); ++i) {
        trie.columns[static_cast<unsigned char>(alphabet[i])] = static_cast<std::uint8_t>(i + 1);
    }
    for (const std::string& word : words) {
        if (word.size() > 1) insert(word, contextual.contains(word));
    }
    build_links();
}

Trie TrieLoader::get_trie() {
    return std::move(trie);
}

std::size_t TrieLoader::count_nodes(const std::unordered_set<std::string>& words) {
    std::vector<std::string_view> sorted(words.begin(), words.end());
    std::ranges::sort(sorted);
    std::size_t count = 1;
    std::string_view previous;
    for (std::string_view word : sorted) {
        if (word.size() <= 1) continue;
        std::string_view::const_iterator first = std::ranges::mismatch(word, previous).in1;
        // A shared prefix may stop in the middle of a UTF-8 character.
        while (first != word.begin() && first != word.end() && (*first & 0xC0) == 0x80) {
            --first;
        }
        count += std::count_if(first, word.end(), [](unsigned char c) { return (c & 0xC0) != 0x80; });
        previous = word;
    }
    return count;
}

void TrieLoader::insert(const std::string& word, bool contextual) {
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(word.data());
    // Transitions store byte offsets so the matcher can use them directly.
    std::uint32_t offset = 0;
    for (std::size_t i = 0; i < word.size();) {
        std::int32_t cp;
        std::ptrdiff_t len = utf8proc_iterate(bytes + i, word.size() - i, &cp);
        if (len <= 0) throw std::invalid_argument("Invalid UTF-8 in dictionary");
        Node& node = trie.nodes[offset / sizeof(Node)];
        unsigned column = cp < 128 ? trie.columns[cp] : 0;
        std::uint32_t& next = column ? node.ascii[column] : node.others[cp];
        i += len;
        if (next) {
            offset = next;
            continue;
        }
        offset = static_cast<std::uint32_t>(trie.nodes.size() * sizeof(Node));
        next = offset;
        trie.nodes.emplace_back().depth = static_cast<std::uint32_t>(i);
    }
    std::size_t spaces = std::count(word.begin(), word.end(), ' ');
    trie.nodes[offset / sizeof(Node)].matches.push_back({word.size(), spaces, contextual});
    trie.max_spaces = std::max(trie.max_spaces, spaces);
}

void TrieLoader::build_links() {
    std::queue<std::uint32_t> pending;
    pending.push(0);
    while (!pending.empty()) {
        std::uint32_t offset = pending.front();
        pending.pop();
        Node& node = trie.nodes[offset / sizeof(Node)];
        // Children of the root always fall back to the root.
        const Node& fallback = trie.at(node.fail);
        for (std::size_t i = 0; i < node.ascii.size(); ++i) {
            std::uint32_t fail = offset ? fallback.ascii[i] : 0;
            if (node.ascii[i]) enqueue(pending, node.ascii[i], fail);
            else node.ascii[i] = fail;
        }
        for (const std::pair<const char32_t, std::uint32_t>& edge : node.others) {
            enqueue(pending, edge.second, offset ? trie.other_transition(node.fail, edge.first) : 0);
        }
    }
}

void TrieLoader::enqueue(std::queue<std::uint32_t>& pending, std::uint32_t child, std::uint32_t fail) {
    Node& target = trie.nodes[child / sizeof(Node)];
    target.fail = fail;
    const std::vector<Match>& inherited = trie.at(fail).matches;
    target.matches.insert(target.matches.end(), inherited.begin(), inherited.end());
    pending.push(child);
}
