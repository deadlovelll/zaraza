#pragma once

#include <cstddef>
#include <string>
#include <unordered_map>
#include <unordered_set>

#include "tokenizer/tokenizer.hpp"
#include "unicode_normalizer/unicode_normalizer.hpp"

class CensorWordsLoader {
    UnicodeNormalizer unicode_normalizer;
    Tokenizer tokenizer;
public:
    std::unordered_set<std::string> load_file(const std::string& path);
    std::unordered_map<std::string, std::size_t> load_ranks(const std::string& path, std::size_t limit);
};
