#pragma once

#include <cstddef>
#include <cstdint>
#include <format>
#include <span>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

#include "censor_words_loader/censor_words_loader.hpp"
#include "deobfuscator/deobfuscator.hpp"
#include "profane_search/profane_search.hpp"
#include "source_span/source_span.hpp"
#include "swear_word_hider/swear_word_hider.hpp"
#include "taskflow/taskflow.hpp"
#include "text_chunk/text_chunk.hpp"
#include "tokenizer/tokenizer.hpp"
#include "trie_loader/trie_loader.hpp"
#include "unicode_normalizer/unicode_normalizer.hpp"

class ProfaneFinder {
public:
    ProfaneFinder(
        const std::string& lang,
        const std::string& custom_dictionary,
        const std::string& ambiguous_dictionary,
        bool deobfuscate,
        const std::string& variant_dictionary,
        const std::string& glue_dictionary,
        const std::string& substitutions,
        const std::string& context_dictionary,
        const std::string& edge_dictionary,
        bool ambiguous
    ) : deobfuscate(deobfuscate), unicode_normalizer(deobfuscate) {
        CensorWordsLoader loader;
        WordLists lists;
        lists.main = loader.load_file(custom_dictionary.empty()
            ? std::format("data/{}/profanity_words/profanity_wordslist.txt", lang) : custom_dictionary);
        if (!substitutions.empty()) deobfuscator.load_substitutions(substitutions);

        // Only the most frequent words stay visible inside phrases.
        constexpr std::size_t common = 150;
        std::unordered_map<std::string, std::size_t> ranks =
            loader.load_ranks(glue_dictionary, deobfuscate ? SIZE_MAX : common);
        for (const std::pair<const std::string, std::size_t>& entry : ranks) {
            if (entry.second < common) swear_word_hider.common_words.insert(entry.first);
        }

        lists.ambiguous = loader.load_file(ambiguous_dictionary);
        lists.use_context = ambiguous || !context_dictionary.empty();
        swear_word_hider.ambiguous = ambiguous;
        if (!context_dictionary.empty()) {
            std::unordered_set<std::string>& context = swear_word_hider.context_words;
            context = loader.load_file(context_dictionary);
            // Only explicit clues can be decoded. Main words also count as nearby context.
            if (deobfuscate && !ambiguous) deobfuscator.context_trie = TrieLoader(context, lists).get_trie();
            if (!ambiguous_dictionary.empty()) context.insert(lists.main.begin(), lists.main.end());
        }
        swear_word_hider.edge_words = loader.load_file(edge_dictionary);

        std::unordered_set<std::string> words = loader.load_file(variant_dictionary);
        words.insert(lists.main.begin(), lists.main.end());
        words.insert(lists.ambiguous.begin(), lists.ambiguous.end());
        trie = TrieLoader(words, lists).get_trie();
        if (deobfuscate && !ranks.empty()) deobfuscator.load_glue_words(std::move(lists.main), std::move(ranks));
    }
    std::vector<SourceSpan> find_spans(std::string_view text, tf::Executor* executor);
    bool worth_splitting(std::size_t size);
    bool contains_profanity(std::string_view text);
    std::size_t censor_inplace(std::span<char> text, tf::Executor* executor);
private:
    const std::size_t chunks_per_thread = 8;
    const std::size_t min_chunk_bytes = 256 << 10;
    const std::size_t chunk_overlap_bytes = 8 << 10;

    bool deobfuscate;
    Trie trie;
    SwearWordHider swear_word_hider;
    Deobfuscator deobfuscator;
    UnicodeNormalizer unicode_normalizer;
    Tokenizer tokenizer;

    std::vector<SourceSpan> find_spans_serial(std::string_view text);
    std::vector<SourceSpan> find_spans_parallel(std::string_view text, tf::Executor& executor);
    std::vector<TextChunk> split_chunks(std::string_view text, std::size_t workers);
    void find_chunk_spans(
        std::string_view text,
        const TextChunk& chunk,
        std::vector<SourceSpan>& spans
    );
    void find_profane_tokens(
        std::string_view text,
        ProfaneSearch& search,
        bool first_only
    );
};
