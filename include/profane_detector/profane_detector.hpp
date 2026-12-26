#pragma once

#include <cstddef>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <vector>

#include "profane_finder/profane_finder.hpp"
#include "swear_word_hider/swear_word_hider.hpp"
#include "taskflow/taskflow.hpp"

#ifdef ZARAZA_FILES
#include <exception>
#include <filesystem>
#include "file_censor/file_censor.hpp"
#endif

class ProfaneDetector {
public:
    explicit ProfaneDetector(
        const DictionaryOptions& dictionary,
        std::size_t threads = 1,
        std::size_t batch_threads = 1
    );
    std::size_t threads() const { return executor ? executor->num_workers() : 1; }
    std::size_t batch_threads() const { return batch_executor ? batch_executor->num_workers() : 1; }
    std::string censor(std::string_view text);
    bool censor(std::string_view text, std::string& censored);
    std::size_t censor_inplace(std::span<char> text);
    std::vector<std::optional<std::string>> censor_batch(const std::vector<std::string_view>& texts);
    bool contains_profanity(std::string_view text);
#ifdef ZARAZA_FILES
    std::size_t censor_file(const std::filesystem::path& path);
    std::vector<std::exception_ptr> censor_files(const std::vector<std::filesystem::path>& paths);
#endif
private:
    ProfaneFinder profane_finder;
    SwearWordHider swear_word_hider;
    std::unique_ptr<tf::Executor> executor;
    std::unique_ptr<tf::Executor> batch_executor;
#ifdef ZARAZA_FILES
    FileCensor file_censor;
    std::vector<std::size_t> first_occurrences(const std::vector<std::filesystem::path>& paths);
#endif
};
