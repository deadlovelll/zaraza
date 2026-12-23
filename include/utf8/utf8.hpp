#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string_view>

namespace utf8 {

constexpr std::uint64_t ones = 0x0101010101010101;
constexpr std::uint64_t high_bits = 0x80 * ones;

// Set the high bit for every ASCII byte in the inclusive range.
constexpr std::uint64_t ascii_range(std::uint64_t bytes, char first, char last) {
    return (bytes + (0x80 - first) * ones) & ~(bytes + (0x7F - last) * ones) & high_bits;
}

inline bool load_ascii_block(const void* bytes, std::uint64_t (&chunks)[8]) {
    std::memcpy(chunks, bytes, sizeof(chunks));
    std::uint64_t seen = 0;
    for (std::uint64_t chunk : chunks) seen |= chunk;
    return (seen & high_bits) == 0;
}

inline bool is_ascii(std::string_view text) {
    std::uint64_t chunks[8];
    while (text.size() >= sizeof(chunks)) {
        if (!load_ascii_block(text.data(), chunks)) return false;
        text.remove_prefix(sizeof(chunks));
    }
    return std::ranges::all_of(text, [](unsigned char c) { return c < 0x80; });
}

inline bool read_pair(const std::uint8_t* bytes, std::size_t pos, std::size_t size, std::int32_t& code_point) {
    std::uint8_t lead = bytes[pos];
    if (lead < 0xC2 || lead >= 0xE0 || pos + 1 >= size || (bytes[pos + 1] & 0xC0) != 0x80) return false;
    code_point = ((lead & 0x1F) << 6) | (bytes[pos + 1] & 0x3F);
    return true;
}

// Decode a two- or three-byte table index. Both callers reject surrogates before use.
inline int read_bmp(const std::uint8_t* bytes, std::size_t pos, std::size_t size, std::int32_t& code_point) {
    if (read_pair(bytes, pos, size, code_point)) return 2;
    std::uint8_t lead = bytes[pos];
    if (lead >= 0xE0 && lead < 0xF0 && pos + 2 < size
        && (bytes[pos + 1] & 0xC0) == 0x80 && (bytes[pos + 2] & 0xC0) == 0x80) {
        code_point = ((lead & 0x0F) << 12) | ((bytes[pos + 1] & 0x3F) << 6) | (bytes[pos + 2] & 0x3F);
        if (code_point >= 0x800) return 3;
    }
    return 0;
}

} // namespace utf8
