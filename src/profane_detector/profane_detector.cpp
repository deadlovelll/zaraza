#include "profane_detector/profane_detector.hpp"
#include <map>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "taskflow/algorithm/for_each.hpp"

ProfaneDetector::ProfaneDetector(const DictionaryOptions& dictionary, std::size_t threads, std::size_t batch_threads)
    : profane_finder(dictionary) {
    if (threads == 0 || batch_threads == 0) {
        throw std::invalid_argument("threads and batch_threads must be at least 1");
    }
    if (threads > 1) executor = std::make_unique<tf::Executor>(threads);
    if (batch_threads > 1) batch_executor = std::make_unique<tf::Executor>(batch_threads);
}

std::string ProfaneDetector::censor(std::string_view text) {
    std::string censored;
    if (!censor(text, censored)) {
        return std::string(text);
    }
    return censored;
}

bool ProfaneDetector::censor(std::string_view text, std::string& censored) {
    std::vector<SourceSpan> spans = profane_finder.find_spans(text, executor.get());
    if (spans.empty()) {
        return false;
    }
    censored = swear_word_hider.hide_tokens(text, spans);
    return true;
}

std::size_t ProfaneDetector::censor_inplace(std::span<char> text) {
    return profane_finder.censor_inplace(text, executor.get());
}

template<class F>
static void for_each_item(tf::Executor* pool, std::size_t count, F process) {
    if (!pool) {
        for (std::size_t i = 0; i < count; ++i) {
            process(i);
        }
        return;
    }
    tf::Taskflow tasks;
    tasks.for_each_index(std::size_t{0}, count, std::size_t{1}, process);
    pool->run(tasks).get();
}

std::vector<std::optional<std::string>> ProfaneDetector::censor_batch(const std::vector<std::string_view>& texts) {
    std::vector<std::optional<std::string>> censored(texts.size());
    for_each_item(batch_executor.get(), texts.size(), [&](std::size_t i) {
        std::string result;
        if (censor(texts[i], result)) {
            censored[i] = std::move(result);
        }
    });
    return censored;
}

#ifdef ZARAZA_FILES
std::size_t ProfaneDetector::censor_file(const std::filesystem::path& path) {
    return file_censor.censor_file(profane_finder, path, executor.get());
}

std::vector<std::exception_ptr> ProfaneDetector::censor_files(const std::vector<std::filesystem::path>& paths) {
    std::vector<std::size_t> first = first_occurrences(paths);
    std::vector<std::exception_ptr> errors(paths.size());
    for_each_item(batch_executor.get(), paths.size(), [&](std::size_t i) {
        if (first[i] != i) {
            return;
        }
        try {
            censor_file(paths[i]);
        } catch (...) {
            errors[i] = std::current_exception();
        }
    });
    // a file listed twice is censored once and shares the result
    for (std::size_t index = 0; index < paths.size(); ++index) {
        errors[index] = errors[first[index]];
    }
    return errors;
}

std::vector<std::size_t> ProfaneDetector::first_occurrences(const std::vector<std::filesystem::path>& paths) {
    std::map<std::filesystem::path, std::size_t> seen;
    std::vector<std::size_t> first(paths.size());
    for (std::size_t index = 0; index < paths.size(); ++index) {
        std::error_code error;
        std::filesystem::path absolute = std::filesystem::absolute(paths[index], error);
        std::filesystem::path key = error ? paths[index] : absolute.lexically_normal();
        first[index] = seen.emplace(key, index).first->second;
    }
    return first;
}
#endif

bool ProfaneDetector::contains_profanity(std::string_view text) {
    return profane_finder.contains_profanity(text);
}
