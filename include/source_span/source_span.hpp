#pragma once

#include <cstddef>
#include <cstdint>

struct SourceSpan {
    std::size_t start;
    std::size_t end;
    std::size_t stars;
    std::uint8_t doubt = 0;

    bool operator==(const SourceSpan&) const = default;
};
