#include "unicode_normalizer/unicode_normalizer.hpp"
#include "unicode_normalizer/actions.hpp"
#include "normalization_table.hpp"
#include "output_buffer/output_buffer.hpp"
#include "utf8/utf8.hpp"

#include <algorithm>
#include <cstring>
#include <type_traits>
#include <utf8proc.h>

std::string UnicodeNormalizer::normalize(std::string_view text) {
    std::string result;
    Cursor cursor;
    OutputBuffer out(result, text.size());
    advance(out, text, cursor, std::string_view::npos).finish();
    return result;
}

std::size_t UnicodeNormalizer::normalize_batch(
    std::string_view text,
    std::size_t from,
    std::string& normalized
) {
    const std::size_t batch_size = 65536;
    const std::size_t block_size = 64;
    const std::size_t max_stride = 4096;
    std::size_t to = std::min(text.size(), from + batch_size);
    while (to < text.size() && !is_batch_start(text, to)) {
        ++to;
    }
    // Pad short messages so the same ASCII block operation can handle them safely.
    if (from < to && to - from < block_size) {
        char tail[block_size]{};
        std::memcpy(tail, text.data() + from, to - from);
        if (lower_ascii_block(tail, tail)) {
            normalized.append(tail, to - from);
            return to;
        }
    }
    std::size_t done = from;
    std::size_t stride = block_size;
    for (std::size_t pos = from; done < to;) {
        char lowered[block_size];
        bool clean = pos + block_size <= to && lower_ascii_block(text.data() + pos, lowered);
        if (!clean && pos + block_size <= to) {
            // Back off on non-ASCII text
            pos += stride;
            stride = std::min(2 * stride, max_stride);
            continue;
        }
        std::size_t end = clean ? pos : to;
        if (done < end) {
            // A mark after a lowered block needs the letter before it
            if (done > from && !is_batch_start(text, done)) {
                normalized.pop_back();
                --done;
            }
            std::string batch = normalize(text.substr(done, end - done));
            if (normalized.empty()) {
                normalized.swap(batch);
            } else {
                normalized += batch;
            }
            done = end;
        }
        if (clean) {
            stride = block_size;
            normalized.append(lowered, block_size);
            pos += block_size;
            done = pos;
        }
    }
    return to;
}

std::vector<SourceSpan> UnicodeNormalizer::map_to_source(
    std::string_view text,
    const std::vector<Token>& tokens,
    const std::vector<BatchStart>& batch_starts
) {
    std::vector<SourceSpan> spans;
    spans.reserve(tokens.size());
    std::span<const Token> pending(tokens);
    BatchStart batch{};
    std::size_t next = 0;
    while (!pending.empty()) {
        while (next < batch_starts.size() && batch_starts[next].normalized <= pending.front().start) {
            batch = batch_starts[next++];
        }
        std::size_t end = next < batch_starts.size() ? batch_starts[next].normalized : SIZE_MAX;
        std::span<const Token>::iterator last = std::ranges::lower_bound(pending, end, {}, &Token::start);
        std::span<const Token> current(pending.begin(), last);
        std::string_view source = text.substr(batch.source);
        std::string_view prefix = source.substr(0, current.back().end - batch.normalized + 1);
        bool overlap = std::ranges::adjacent_find(current, [](const Token& left, const Token& right) {
            return left.end > right.start;
        }) != current.end();
        if (!overlap && utf8::is_ascii(prefix)) {
            for (const Token& token : current) {
                std::size_t offset = batch.source + token.start - batch.normalized;
                std::size_t length = token.end - token.start;
                spans.push_back({offset, offset + length, length, token.doubt});
            }
        } else {
            map_batch(source, current, spans, batch);
        }
        pending = {last, pending.end()};
    }
    return spans;
}

void UnicodeNormalizer::map_batch(
    std::string_view source, std::span<const Token> tokens, std::vector<SourceSpan>& spans, BatchStart batch
) {
    OutputMeasure out{batch.normalized};
    Cursor cursor;
    std::size_t chars_before = 0;
    std::size_t split_char = std::string_view::npos;
    for (const Token& token : tokens) {
        out = advance(out, source, cursor, token.start);
        if (out.count <= token.start) break;
        if (cursor.start != split_char) {
            spans.push_back({batch.source + cursor.start, 0, 0, token.doubt});
            chars_before = cursor.produced - 1;
        }
        out = advance(out, source, cursor, token.end);
        bool include_current = out.count <= token.end || cursor.before < token.end;
        if (include_current) split_char = cursor.start;
        spans.back().end = batch.source + (include_current ? cursor.pos : cursor.start);
        spans.back().stars = (include_current ? cursor.produced : cursor.produced - 1) - chars_before;
        if (out.count <= token.end) break;
    }
}

// Stop on the first visible character beyond the requested offset, including any intervening marks.
template <class Output>
Output UnicodeNormalizer::advance(Output out, std::string_view source, Cursor& cursor, std::size_t target) {
    const std::uint8_t* index = normalization::index[deobfuscate];
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(source.data());
    constexpr bool measure = std::is_same_v<Output, OutputMeasure>;
    std::size_t pos = cursor.pos;
    while (pos < source.size()) {
        if constexpr (measure) {
            if (out.count > target) break;
            cursor.start = pos;
            cursor.before = out.count;
        }
        if (bytes[pos] < 128) {
            char c = source[pos++];
            out.push_back(c >= 'A' && c <= 'Z' ? c + ('a' - 'A') : c);
        } else {
            std::int32_t cp;
            int len = utf8::read_bmp(bytes, pos, source.size(), cp);
            std::uint16_t action = normalization::Invalid;
            if (len) action = normalization::pages[index[cp / normalization::page_size]][cp % normalization::page_size];
            if (action == normalization::Copy) {
                // Constant lengths let the compiler inline both copies.
                if (len == 2) out.append(source.data() + pos, 2);
                else out.append(source.data() + pos, 3);
                pos += len;
            } else if (action < normalization::Literal) {
                out.push_back(static_cast<char>(action));
                pos += len;
            } else {
                out = append_slow(out, source, pos);
            }
        }
        if constexpr (measure) cursor.produced += out.count > cursor.before;
    }
    cursor.pos = pos;
    return out;
}

template <class Output>
Output UnicodeNormalizer::append_slow(Output out, std::string_view source, std::size_t& pos) {
    const std::uint8_t* index = normalization::index[deobfuscate];
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(source.data());
    const std::size_t start = pos;
    std::int32_t cp;
    int len = utf8proc_iterate(bytes + pos, source.size() - pos, &cp);
    if (len <= 0) {
        out.push_back(source[pos++]);
        return out;
    }
    pos += len;
    std::uint16_t action = normalization::pages[index[cp / normalization::page_size]][cp % normalization::page_size];
    if (action >= normalization::Base) {
        action -= normalization::Base;
        if (pos < source.size() && (bytes[pos] & 0xFE) == 0xCC) {
            char32_t letter = composed(source, cp, pos);
            if (letter) {
                std::uint8_t encoded[4];
                int count = utf8proc_encode_char(utf8proc_tolower(letter), encoded);
                out.append(reinterpret_cast<const char*>(encoded), count);
                return out;
            }
        }
    }
    if (action == normalization::Copy) {
        out.append(source.data() + start, len);
    } else if (action < normalization::Literal) {
        out.push_back(static_cast<char>(action));
    } else if (action < normalization::Drop) {
        const std::uint8_t* literal = normalization::bytes + (action - normalization::Literal);
        out.append(reinterpret_cast<const char*>(literal + 1), *literal);
    } else if (action == normalization::Mark) {
        if (diacritics_stripper.is_same_script(last_code_point(out.view()), cp)) out.append(source.data() + start, len);
    } else if (action == normalization::Flag) {
        if ((start >= 4 && regional_at(source, start - 4)) || regional_at(source, pos)) out.append(source.data() + start, len);
        else out.push_back('a' + cp - 0x1F1E6);
    }
    return out;
}

bool UnicodeNormalizer::is_batch_start(std::string_view text, std::size_t pos) {
    if (static_cast<unsigned char>(text[pos]) < 0x80) return true;
    std::int32_t cp;
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(text.data());
    return utf8proc_iterate(bytes + pos, text.size() - pos, &cp) > 0
        && char_classifier.classify(cp) == CharKind::Regular && (cp < 0x1F1E6 || cp > 0x1F1FF);
}

bool UnicodeNormalizer::regional_at(std::string_view text, std::size_t pos) {
    if (pos >= text.size() || text.size() - pos < 4) return false;
    std::int32_t cp;
    return utf8proc_iterate(reinterpret_cast<const std::uint8_t*>(text.data()) + pos, 4, &cp) == 4
        && cp >= 0x1F1E6 && cp <= 0x1F1FF;
}

char32_t UnicodeNormalizer::composed(std::string_view text, char32_t cp, std::size_t& end) {
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(text.data());
    for (std::size_t pos = end; pos < text.size();) {
        std::int32_t mark;
        int len = utf8proc_iterate(bytes + pos, text.size() - pos, &mark);
        if (len <= 0 || !diacritics_stripper.is_diacritic_mark(mark)) break;
        pos += len;
        if (char32_t letter = diacritics_stripper.compose_separate_letter(cp, mark)) {
            end = pos;
            return letter;
        }
        int order = utf8proc_get_property(mark)->combining_class;
        if (order == 0 || order == 230) break;
    }
    return 0;
}

char32_t UnicodeNormalizer::last_code_point(std::string_view text) {
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(text.data());
    for (std::size_t len = 1; len <= 4 && len <= text.size(); ++len) {
        const std::uint8_t* first = bytes + text.size() - len;
        if ((*first & 0xC0) == 0x80) continue;
        std::int32_t cp;
        return utf8proc_iterate(first, len, &cp) == static_cast<std::ptrdiff_t>(len) ? cp : 0;
    }
    return 0;
}

bool UnicodeNormalizer::lower_ascii_block(const char* bytes, char* lowered) {
    std::uint64_t chunks[8];
    if (!utf8::load_ascii_block(bytes, chunks)) return false;
    for (std::uint64_t& chunk : chunks) {
        std::uint64_t upper = utf8::ascii_range(chunk, 'A', 'Z');
        chunk |= upper >> 2;
    }
    std::memcpy(lowered, chunks, sizeof(chunks));
    return true;
}
