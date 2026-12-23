#include <algorithm>
#include <cerrno>
#include <fstream>
#include <string>
#include <system_error>
#include <utility>
#include <vector>

#include "censor_words_loader/censor_words_loader.hpp"

std::unordered_set<std::string> CensorWordsLoader::load_file(const std::string& path) {
    if (path.empty()) return {};
    std::unordered_set<std::string> words;
    std::ifstream file(path);
    if (!file) throw std::system_error(errno, std::generic_category(), "cannot open the dictionary " + path);
    std::vector<std::string> spellings;
    for (std::string line; std::getline(file, line);) {
        // {a|b} spells every alternative: {i will|i'll} kill {you|u} is four phrases
        spellings.assign(1, {});
        for (std::size_t pos = 0; pos < line.size();) {
            std::size_t open = line.find('{', pos);
            std::size_t close = line.find('}', open);
            if (close == std::string::npos) {
                for (std::string& spelling : spellings) spelling.append(line, pos);
                break;
            }
            std::vector<std::string> next;
            for (const std::string& spelling : spellings) {
                for (std::size_t from = open + 1;;) {
                    std::size_t bar = std::min(line.find('|', from), close);
                    next.push_back(spelling + line.substr(pos, open - pos) + line.substr(from, bar - from));
                    if (bar == close) break;
                    from = bar + 1;
                }
            }
            spellings = std::move(next);
            pos = close + 1;
        }
        for (const std::string& spelling : spellings) {
            const std::string word = unicode_normalizer.normalize(spelling);
            words.insert(tokenizer.join(word, tokenizer.tokenize(word)));
        }
    }
    return words;
}

std::unordered_map<std::string, std::size_t> CensorWordsLoader::load_ranks(const std::string& path, std::size_t limit) {
    if (path.empty()) return {};
    std::ifstream file(path);
    if (!file) throw std::system_error(errno, std::generic_category(), "cannot open the word list " + path);
    std::unordered_map<std::string, std::size_t> ranks;
    for (std::string line; ranks.size() < limit && std::getline(file, line);) ranks.emplace(line, ranks.size());
    return ranks;
}
