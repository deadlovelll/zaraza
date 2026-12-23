#pragma once

#include <cstddef>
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
        CensorWordsLoader censor_words_loader;
        censor_words_loader.load_censor_words(lang, custom_dictionary);
        if (!deobfuscate || glue_dictionary.empty()) {
            deobfuscator.main_swear_words = censor_words_loader.get_censor_words();
        }
        if (!substitutions.empty()) {
            deobfuscator.load_substitutions(substitutions);
        }
        if (!glue_dictionary.empty()) {
            std::unordered_map<std::string, std::size_t> ranks = censor_words_loader.load_ranks(glue_dictionary);
            // The list starts with the most common words: you, will, the
            const std::size_t common_words = 150;
            for (const std::pair<const std::string, std::size_t>& word : ranks) {
                if (word.second < common_words) {
                    swear_word_hider.common_words.insert(word.first);
                }
            }
            if (deobfuscate) {
                deobfuscator.load_glue_words(censor_words_loader.get_censor_words(), std::move(ranks));
            }
        }
        const auto& listed = deobfuscator.main_swear_words;
        if (!ambiguous_dictionary.empty()) {
            censor_words_loader.load_file(ambiguous_dictionary);
        }
        // With a context list the ambiguous words count only next to a context or main-list word; with ambiguous
        // on they count everywhere but in a name (Moby Dick), and the context list still hides them there (you Dick)
        std::unordered_set<std::string> contextual;
        swear_word_hider.ambiguous = ambiguous;
        if (!ambiguous_dictionary.empty() && (!context_dictionary.empty() || ambiguous)) {
            for (const std::string& word : censor_words_loader.get_censor_words()) {
                if (!listed.contains(word)) {
                    contextual.insert(word);
                }
            }
        }
        if (!context_dictionary.empty()) {
            CensorWordsLoader context_loader;
            context_loader.load_file(context_dictionary);
            swear_word_hider.context_words = context_loader.get_censor_words();
            if (deobfuscate && !ambiguous) {
                deobfuscator.context_trie = TrieLoader(context_loader.get_censor_words()).get_trie();
            }
            if (!ambiguous_dictionary.empty()) {
                swear_word_hider.context_words.insert(listed.begin(), listed.end());
            }
        }
        if (!edge_dictionary.empty()) {
            CensorWordsLoader edge_loader;
            edge_loader.load_file(edge_dictionary);
            swear_word_hider.edge_words = edge_loader.get_censor_words();
        }
        deobfuscator.mask_words = censor_words_loader.get_censor_words();
        if (!variant_dictionary.empty()) {
            censor_words_loader.load_file(variant_dictionary);
        }
        const auto& words = censor_words_loader.get_censor_words();
        TrieLoader trie_loader(words, contextual);
        this->trie = trie_loader.get_trie();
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
