#include "tokenizer/tokenizer.hpp"
#include "utf8/utf8.hpp"

#include <algorithm>
#include <bit>
#include <string_view>

#include <utf8proc.h>

bool Tokenizer::is_word(std::int32_t code_point) {
    utf8proc_category_t category = utf8proc_category(code_point);
    return category >= UTF8PROC_CATEGORY_LU && category <= UTF8PROC_CATEGORY_NO;
}

const std::bitset<65536> Tokenizer::word_chars = [] {
    std::bitset<65536> chars{};
    for (int c = 0; c < 65536; ++c) chars[c] = is_word(c);
    return chars;
}();

std::vector<Token> Tokenizer::tokenize(const std::string& text) {
    std::vector<Token> tokens;
    std::size_t pos = 0;
    while (pos < text.size()) pos = tokenize_batch(text, pos, tokens);
    return tokens;
}

std::size_t Tokenizer::tokenize_batch(
    const std::string& text,
    std::size_t from,
    std::vector<Token>& tokens
) {
    const std::size_t batch_size = 65536;
    const std::size_t bytes_per_token_estimate = 5;
    std::size_t first = tokens.size();
    tokens.reserve(std::min(text.size() - from, batch_size) / bytes_per_token_estimate);
    const std::size_t target = from + batch_size;
    const std::size_t block_size = 64;
    const std::size_t max_scalar_span = 512;
    const std::size_t max_cut_search = 256;
    const utf8proc_uint8_t* bytes = reinterpret_cast<const utf8proc_uint8_t*>(text.data());
    const std::size_t limit = text.size();
    std::size_t token_start = from;
    bool in_token = false;
    std::size_t pos = from;
    std::size_t scalar_span = block_size;
    while (pos < limit) {
        std::size_t scalar_end = limit;
        if (pos + block_size <= std::min(target, limit)) {
            std::uint64_t word = 0;
            if (ascii_word_mask(bytes + pos, word)) {
                scalar_span = block_size;
                for (std::uint64_t edges = word ^ ((word << 1) | in_token); edges != 0; edges &= edges - 1) {
                    std::size_t edge = pos + static_cast<std::size_t>(std::countr_zero(edges));
                    if (in_token) tokens.push_back({token_start, edge});
                    else token_start = edge;
                    in_token = !in_token;
                }
                pos += block_size;
                continue;
            }
            scalar_end = std::min(pos + scalar_span, limit);
            // Back off on non-ASCII text
            scalar_span = std::min(2 * scalar_span, max_scalar_span);
        }
        while (pos < scalar_end) {
            utf8proc_int32_t code_point = bytes[pos];
            utf8proc_ssize_t len = 1;
            bool word;
            if (code_point < 128) [[likely]] {
                word = word_chars[code_point];
            } else if ((len = utf8::read_bmp(bytes, pos, limit, code_point)) > 0
                       && (code_point < 0xD800 || code_point >= 0xE000)) {
                word = word_chars[code_point];
            } else {
                len = utf8proc_iterate(bytes + pos, limit - pos, &code_point);
                word = len > 0 && is_word(code_point);
                if (len <= 0) len = 1;
            }
            if (word && !in_token) token_start = pos;
            if (!word && in_token) {
                tokens.push_back({token_start, pos});
                // A cut at a space keeps sh!t in one batch.
                if (pos >= target && (bytes[pos] == ' ' || pos >= target + max_cut_search)
                    && !is_single_letter(text, tokens.back())) {
                    join_spaced_letters(text, tokens, first);
                    return pos;
                }
            }
            in_token = word;
            pos += len;
        }
    }
    if (in_token) tokens.push_back({token_start, limit});
    join_spaced_letters(text, tokens, first);
    return limit;
}

std::string Tokenizer::join(const std::string& text, const std::vector<Token>& tokens) {
    std::string words;
    for (const Token& token : tokens) {
        if (!words.empty()) words += ' ';
        for (std::size_t i = token.start; i < token.end; ++i) {
            if (text[i] != token.separator) words += text[i];
        }
    }
    return words;
}

void Tokenizer::join_spaced_letters(
    const std::string& text,
    std::vector<Token>& tokens,
    std::size_t first
) {
    std::size_t kept = first;
    for (std::size_t i = first; i < tokens.size();) {
        std::size_t end = i + 1;
        if (is_single_letter(text, tokens[i])) {
            char separator = text[tokens[i].end];
            if (std::string_view(" .-_/|,*").find(separator) != std::string_view::npos) {
                while (end < tokens.size() && tokens[end].start == tokens[end - 1].end + 1
                       && text[tokens[end - 1].end] == separator && is_single_letter(text, tokens[end])
                       // Do not absorb the first letter of a masked word.
                       && (separator == '*' || text[tokens[end].end] != '*')) ++end;
                if (end - i >= 3) {
                    tokens[kept++] = {tokens[i].start, tokens[end - 1].end, separator};
                    i = end;
                    continue;
                }
            }
        }
        if (i != kept) tokens[kept] = tokens[i];
        ++kept;
        ++i;
    }
    tokens.resize(kept);
}

bool Tokenizer::ascii_word_mask(const std::uint8_t* bytes, std::uint64_t& word) {
    static_assert(std::endian::native == std::endian::little);
    std::uint64_t chunks[8];
    if (!utf8::load_ascii_block(bytes, chunks)) return false;
    word = 0;
    for (std::size_t i = 0; i < 8; ++i) {
        std::uint64_t letters = utf8::ascii_range(chunks[i] | 0x20 * utf8::ones, 'a', 'z');
        std::uint64_t digits = utf8::ascii_range(chunks[i], '0', '9');
        std::uint64_t flags = (letters | digits) >> 7;
        // Gathers the low bit of every byte into the top byte
        word |= (flags * 0x0102040810204080 >> 56) << (8 * i);
    }
    return true;
}

bool Tokenizer::is_single_letter(const std::string& text, const Token& token) {
    if (token.end - token.start > 4) return false;
    const utf8proc_uint8_t* bytes = reinterpret_cast<const utf8proc_uint8_t*>(text.data()) + token.start;
    if (token.end - token.start != static_cast<std::size_t>(utf8proc_utf8class[*bytes])) return false;
    if (*bytes < 128) return *bytes >= 'A';
    utf8proc_int32_t code_point;
    utf8proc_iterate(bytes, token.end - token.start, &code_point);
    return utf8proc_category(code_point) <= UTF8PROC_CATEGORY_LO;
}
