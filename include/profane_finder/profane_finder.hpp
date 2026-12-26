#pragma once

#include <cerrno>
#include <cstddef>
#include <fstream>
#include <span>
#include <string>
#include <string_view>
#include <system_error>
#include <unordered_set>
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

struct DictionaryOptions {
    std::string path;
    std::string ambiguous_dictionary{};
    bool deobfuscate = false;
    std::string variant_dictionary{};
    std::string glue_dictionary{};
    std::string substitutions{};
    std::string context_dictionary{};
    std::string edge_dictionary{};
    bool ambiguous = false;
};

class ProfaneFinder {
public:
    explicit ProfaneFinder(const DictionaryOptions& options)
        : deobfuscate(options.deobfuscate), unicode_normalizer(options.deobfuscate) {
        CensorWordsLoader loader;
        WordLists lists;
        lists.main = loader.load_file(options.path);
        if (!options.substitutions.empty()) deobfuscator.load_substitutions(options.substitutions);

        if (!options.glue_dictionary.empty()) {
            std::ifstream file(options.glue_dictionary);
            if (!file) throw std::system_error(errno, std::generic_category(), "cannot open the word list " + options.glue_dictionary);
            swear_word_hider.common_words = deobfuscator.load_glue_words(file, lists.main, deobfuscate);
        }
        lists.ambiguous = loader.load_file(options.ambiguous_dictionary);
        lists.use_context = options.ambiguous || !options.context_dictionary.empty();
        swear_word_hider.ambiguous = options.ambiguous;
        if (!options.context_dictionary.empty()) {
            std::unordered_set<std::string>& context = swear_word_hider.context_words;
            context = loader.load_file(options.context_dictionary);
            // Only explicit clues can be decoded. Main words also count as nearby context.
            if (deobfuscate && !options.ambiguous) deobfuscator.context_trie = TrieLoader(context, lists).get_trie();
            if (!options.ambiguous_dictionary.empty()) context.insert(lists.main.begin(), lists.main.end());
        }
        swear_word_hider.edge_words = loader.load_file(options.edge_dictionary);

        std::unordered_set<std::string> words = loader.load_file(options.variant_dictionary);
        words.insert(lists.main.begin(), lists.main.end());
        words.insert(lists.ambiguous.begin(), lists.ambiguous.end());
        trie = TrieLoader(words, lists).get_trie();
    }
    std::vector<SourceSpan> find_spans(std::string_view text, tf::Executor* executor);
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
