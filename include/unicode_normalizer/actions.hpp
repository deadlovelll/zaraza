#pragma once

#include <cstdint>

namespace normalization {

inline constexpr unsigned page_size = 128;
inline constexpr unsigned page_count = 0x110000 / page_size;

// Small nonzero values emit one ASCII byte. Literal offsets refer to length-prefixed UTF-8.
// The high bit marks a letter that may combine with a following accent (й, ў, ї).
enum Action : std::uint16_t {
    Copy = 0, Literal = 128, Base = 0x8000,
    Drop = Base - 4, Flag, Mark, Invalid
};

} // namespace normalization
