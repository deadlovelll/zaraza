#pragma once

#include <array>
#include <cstdint>
#include <optional>
#include <span>
#include <string_view>

#include "deobfuscator/rules.hpp"
#include "node/node.hpp"

namespace spelling {

constexpr unsigned max_units = 32, max_steps = 4096;
using Spelling = std::array<std::string_view, max_units>;

struct Choices {
    std::string_view letters;
    char32_t code = 0;
    std::string_view literal{};
    bool skippable = false;
};

// Each edge consumes one input position. Only literal edges can occupy multiple bytes.
struct Search {
    const Trie& trie;
    std::span<const Choices> pattern;
    Spelling& path;
    decoding::Words policy;
    std::optional<Spelling> backup{};
    unsigned steps = 0;

    bool take(unsigned i, std::uint32_t node, char32_t code, std::string_view bytes) {
        const std::uint32_t next = bytes.empty() ? node : trie.next(node, code);
        // A transition to a suffix cannot extend this spelling.
        if (trie.at(next).depth != trie.at(node).depth + bytes.size()) return false;
        path[i] = bytes;
        return walk(i + 1, next);
    }

    bool walk(unsigned i, std::uint32_t node) {
        if (i == pattern.size()) {
            const Node& prefix = trie.at(node);
            if (++steps > max_steps || prefix.matches.empty()) return false;
            const Match& match = prefix.matches.front();
            if (match.spaces || match.length != prefix.depth) return false;
            const decoding::Verdict verdict = decoding::rank(policy, match.kind);
            if (verdict == decoding::Verdict::fallback && !backup) backup = path;
            return verdict == decoding::Verdict::accept;
        }

        const Choices& slot = pattern[i];
        for (const char& c : slot.letters) {
            if (++steps > max_steps) return false;
            if (take(i, node, c, {&c, 1})) return true;
        }
        if (!slot.literal.empty() && ++steps <= max_steps && take(i, node, slot.code, slot.literal)) return true;
        if (slot.skippable && ++steps <= max_steps && take(i, node, 0, {})) return true;
        ++steps; // Exhausted prefix
        return false;
    }
};

inline bool find(const Trie& trie, std::span<const Choices> pattern, Spelling& path, decoding::Words policy) {
    if (policy == decoding::Words::reject || trie.nodes.empty() || pattern.empty() || pattern.size() > max_units) return false;
    Search search{trie, pattern, path, trie.has_main ? policy : decoding::Words::any};
    if (search.walk(0, 0)) return true;
    if (search.backup) path = *search.backup;
    return search.backup.has_value();
}

} // namespace spelling
