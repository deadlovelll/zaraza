#pragma once

#include <cstddef>
#include <filesystem>

#include "profane_finder/profane_finder.hpp"
#include "taskflow/taskflow.hpp"

class PdfCensor {
public:
    std::size_t censor(ProfaneFinder& finder, const std::filesystem::path& path, tf::Executor* executor);
};
