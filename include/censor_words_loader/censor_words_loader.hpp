#pragma once

#include <string>
#include <unordered_set>

#include "tokenizer/tokenizer.hpp"
#include "unicode_normalizer/unicode_normalizer.hpp"

class CensorWordsLoader {
    UnicodeNormalizer unicode_normalizer;
    Tokenizer tokenizer;
public:
    std::unordered_set<std::string> load_file(const std::string& path);
};
