#include <algorithm>
#include <cerrno>
#include <format>
#include <string>
#include <system_error>
#include <utility>
#include <vector>

#include "censor_words_loader/censor_words_loader.hpp"

void CensorWordsLoader::load_censor_words(
    const std::string& lang, 
    const std::string& custom_dicstionary
) {
    std::string path;
    if (custom_dicstionary.empty()) {
        path = std::format("data/{}/profanity_words/profanity_wordslist.txt", lang);
    } else {
        path = custom_dicstionary;
    }
    load_file(path);
}

void CensorWordsLoader::load_file(const std::string& path) {
    std::ifstream file(path);
    if (!file.is_open()) {
        throw std::system_error(errno, std::generic_category(), "cannot open the dictionary " + path);
    }
    std::string line;
    while (std::getline(file, line)) {
        // {a|b} spells every alternative: {i will|i'll} kill {you|u} is four phrases
        std::vector<std::string> spellings = {""};
        for (std::size_t pos = 0; pos < line.size();) {
            std::size_t open = line.find('{', pos);
            std::size_t close = open == std::string::npos ? open : line.find('}', open);
            if (close == std::string::npos) {
                for (std::string& spelling : spellings) {
                    spelling += line.substr(pos);
                }
                break;
            }
            std::vector<std::string> next;
            for (const std::string& spelling : spellings) {
                for (std::size_t from = open + 1;;) {
                    std::size_t bar = std::min(line.find('|', from), close);
                    next.push_back(spelling + line.substr(pos, open - pos) + line.substr(from, bar - from));
                    if (bar == close) {
                        break;
                    }
                    from = bar + 1;
                }
            }
            spellings = std::move(next);
            pos = close + 1;
        }
        for (std::string& spelling : spellings) {
            spelling = unicode_normalizer.normalize(spelling);
            censor_words.insert(tokenizer.join(spelling, tokenizer.tokenize(spelling)));
        }
    }
}

// Line number of every word: the list goes from the most frequent
std::unordered_map<std::string, std::size_t> CensorWordsLoader::load_ranks(const std::string& path) {
    std::ifstream file(path);
    if (!file.is_open()) {
        throw std::system_error(errno, std::generic_category(), "cannot open the word list " + path);
    }
    std::unordered_map<std::string, std::size_t> ranks;
    std::string line;
    while (std::getline(file, line)) {
        ranks.emplace(line, ranks.size());
    }
    return ranks;
}

const std::unordered_set<std::string>& CensorWordsLoader::get_censor_words() {
    return censor_words;
}