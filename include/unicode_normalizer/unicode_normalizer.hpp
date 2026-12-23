#pragma once

#include <bit>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <string_view>
#include <vector>

#include "batch_start/batch_start.hpp"
#include "char_classifier/char_classifier.hpp"
#include "diacritics_stripper/diacritics_stripper.hpp"
#include "source_span/source_span.hpp"
#include "token/token.hpp"

// Unambiguous per-character canonicalization done in a single pass over UTF-8 text:
// removes invisible characters, replaces compatibility characters (fullwidth, mathematical,
// circled, ligatures...) with ordinary ones, applies full Unicode case folding (ß -> ss),
// strips diacritics (é -> e) and replaces lookalikes of Latin letters with them (Cyrillic с -> c).
class UnicodeNormalizer {
public:
    UnicodeNormalizer() = default;
    // Deobfuscation reads Braille and symbols drawn as letters and keeps the right-to-left override (U+202E)
    explicit UnicodeNormalizer(bool deobfuscate) : deobfuscate(deobfuscate) {}
    [[nodiscard]] std::string normalize(std::string_view text);
    std::size_t normalize_batch(
        std::string_view text,
        std::size_t from,
        std::string& normalized
    );
    std::vector<SourceSpan> map_to_source(
        std::string_view text,
        const std::vector<Token>& tokens,
        const std::vector<BatchStart>& batch_starts
    );
private:
    bool deobfuscate = false;
    CharClassifier char_classifier;
    DiacriticsStripper diacritics_stripper;

    // Source offsets only need the output length and the last UTF-8 character for combining marks.
    struct OutputMeasure {
        std::size_t count = 0;
        std::uint32_t tail = 0;

        // Shift out the oldest byte and put the newest one at the end of view().
        void push_back(unsigned char c) {
            static_assert(std::endian::native == std::endian::little);
            tail = (tail >> 8) | (std::uint32_t(c) << 24);
            ++count;
        }
        void append(const char* bytes, std::size_t length) {
            for (std::size_t i = 0; i < length; ++i) push_back(bytes[i]);
        }
        std::string_view view() const { return {reinterpret_cast<const char*>(&tail), sizeof(tail)}; }
    };

    // pos and start bound the current input character. before is its normalized offset.
    struct Cursor {
        std::size_t pos = 0, start = 0, before = 0, produced = 0;
    };
    void map_batch(std::string_view source, std::span<const Token> tokens,
                   std::vector<SourceSpan>& spans, BatchStart batch);

    template <class Output>
    Output advance(Output out, std::string_view source, Cursor& cursor, std::size_t target);
    template <class Output>
    Output append_slow(Output out, std::string_view text, std::size_t& pos);
    bool is_batch_start(std::string_view text, std::size_t pos);
    char32_t composed(std::string_view text, char32_t cp, std::size_t& end);
    char32_t last_code_point(std::string_view text);
    bool regional_at(std::string_view text, std::size_t pos);
    bool lower_ascii_block(const char* bytes, char* lowered);
};
