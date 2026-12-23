#include "deobfuscator/deobfuscator.hpp"

#include <algorithm>
#include <bit>
#include <bitset>
#include <cerrno>
#include <cstring>
#include <fstream>
#include <sstream>
#include <system_error>
#include <utility>
#include <utf8proc.h>

Deobfuscator::CodePoint Deobfuscator::read_utf8(std::string_view text) const {
    const utf8proc_uint8_t* bytes = reinterpret_cast<const utf8proc_uint8_t*>(text.data());
    int code = bytes[0];
    const utf8proc_ssize_t width = code < 128 ? 1 : utf8proc_iterate(bytes, text.size(), &code);
    return {code, static_cast<std::size_t>(width > 0 ? width : 1)};
}

bool Deobfuscator::single_letter(std::string_view text, Token token) const {
    const unsigned char first = text[token.start];
    return static_cast<std::size_t>(utf8proc_utf8class[first]) == token.end - token.start;
}

void Deobfuscator::merge(std::string& text, Token& left, Token right) const {
    std::fill(text.begin() + left.end, text.begin() + right.start, '*');
    left = {left.start, right.end, '*'};
}

void Deobfuscator::reverse_utf8(std::string& text, Token token) const {
    // Reverse each code point first so reversing the range restores its byte order.
    for (std::size_t pos = token.start; pos < token.end;) {
        const std::size_t width = read_utf8({text.data() + pos, token.end - pos}).width;
        std::reverse(text.begin() + pos, text.begin() + pos + width);
        pos += width;
    }
    std::reverse(text.begin() + token.start, text.begin() + token.end);
}

std::size_t Deobfuscator::reverse_overridden(std::string& text, std::vector<Token>& tokens, std::size_t first) const {
    std::size_t kept = first, from = first ? tokens[first - 1].end : 0;
    bool reversed = false;
    for (Token t : std::span<Token>(tokens).subspan(first)) {
        bool join = t.start > from && kept > first && tokens[kept - 1].separator != ' ' && !t.separator;
        while (from < t.start) {
            const CodePoint point = read_utf8({text.data() + from, t.start - from});
            from += point.width;
            const int c = point.value;
            const bool mark = (c >= 0x202c && c <= 0x202e) || c == 0x2069;
            if (mark || c == '\n') reversed = c == 0x202e;
            join &= mark;
        }
        if (reversed) reverse_utf8(text, t);
        if (join) merge(text, tokens[kept - 1], t);
        else tokens[kept++] = t;
        from = t.end;
    }
    return kept;
}

bool Deobfuscator::joinable(std::string_view text, Token a, Token b) const {
    const std::string_view g = gap(text, a, b);
    if (a.separator == ' ' || b.separator == ' ') return false;
    if (g.empty() || g.size() > decoding::max_inner || g.starts_with("??")) return false;
    if (g.size() > decoding::max_gap && g.find_first_not_of("*#") != g.npos) return false;
    return std::ranges::all_of(g, decoding::symbol)
        && (g.find_first_not_of("._~-") != g.npos || single_letter(text, a) || single_letter(text, b));
}

bool Deobfuscator::is_color(std::string_view text, Token t) const {
    const std::string_view s = part(text, t);
    return t.start && text[t.start - 1] == '#' && (s.size() == 3 || s.size() == 6 || s.size() == 8)
        && s.find_first_not_of("abcdef0123456789") == s.npos;
}

bool Deobfuscator::has_marks(std::string_view word) const {
    unsigned seen = 0;
    for (std::size_t i = 0; i < word.size(); ++i) {
        const unsigned char c = word[i];
        if (i && word[i - 1] == word[i] && (decoding::rare(c) || (i >= 2 && word[i - 2] == word[i]))) return true;
        seen |= decoding::marks[c];
    }
    return decoding::mixed_marks(seen);
}

bool Deobfuscator::needs_decoding(const std::string& text, Token token) const {
    const char after = text[token.end];
    const char beyond = token.end + 1 < text.size() ? text[token.end + 1] : ' ';
    const bool space = beyond == ' ' || (beyond >= '\t' && beyond <= '\r');
    if (decoding::symbol(after) && (decoding::trailing(after) || !space)) return true;
    if (token.separator == '*' || (token.start && decoding::leading(text[token.start - 1]))) return true;
    return token.end - token.start >= 3 && has_marks(part(text, token)) && !is_color(text, token);
}

Token Deobfuscator::extend_window(std::string_view text, Token first, Token last, std::size_t floor) const {
    std::size_t start = first.start, end = last.end;
    while (start > floor && first.start - start < decoding::max_edge && decoding::leading(text[start - 1])) --start;

    const bool single = first.start == last.start && first.end - first.start == 1;
    const unsigned limit = single ? decoding::max_inner : decoding::max_edge;
    unsigned masks = 0;
    while (end < text.size() && end - last.end < limit && decoding::trailing(text[end])) {
        masks += decoding::mask(text[end++]);
    }
    const bool wrapped = first.start && decoding::mask(text[first.start - 1]);
    if (masks && (masks == 1 || wrapped || last.end - last.start > decoding::max_stem)) end = last.end;
    return {start, end, '*'};
}

// Check eight bytes at once. The two-byte overlap catches triples across windows.
// Subtraction can borrow across bytes, which affects which tokens lite mode checks.
std::size_t Deobfuscator::next_marker(std::string_view s, std::size_t pos) const {
    for (; pos < s.size(); pos += 6) {
        std::uint64_t word = 0;
        std::memcpy(&word, s.data() + pos, std::min(sizeof(word), s.size() - pos));
        const std::uint64_t letters = decoding::byte_range(word, 'a', 'z');
        const std::uint64_t after = letters >> 8;
        const std::uint64_t before = (letters << 8) | (pos && decoding::letter(s[pos - 1]) ? 128 : 0);
        const std::uint64_t same = decoding::zero_bytes(word ^ (word >> 8)) & letters;
        const std::uint64_t repeated = same & ((same >> 8) | decoding::byte_range(word, 'h', 'j')
            | decoding::any_byte(word, "q") | decoding::byte_range(word, 'u', 'y'));
        const std::uint64_t hits = decoding::any_byte(word, "*") | (decoding::byte_range(word, '0', '9') & before)
            | (decoding::any_byte(word, decoding::beside) & (before | after))
            | (decoding::any_byte(word, decoding::between) & before & after) | repeated;
        if (hits) return pos + std::countr_zero(hits) / 8;
    }
    return s.size();
}

void Deobfuscator::load_substitutions(const std::string& path) {
    std::ifstream file(path);
    if (!file) throw std::system_error(errno, std::generic_category(), path);
    for (std::string line; std::getline(file, line);) {
        std::istringstream row(line);
        std::string key, letters, tag;
        if (!std::getline(row, key, '\t') || key.empty() || !std::getline(row, letters, '\t')) continue;
        std::getline(row, tag);
        const int code = read_utf8(key).value;
        if (code < 0) continue;
        if (code < 128 && key.size() > 1) {
            sequences[code].push_back({key, letters});
        } else {
            Glyph& glyph = code < 128 ? ascii[code] : other[code];
            (tag == "when_turned" ? glyph.flipped : glyph.letters) = letters;
            glyph.turns |= tag == "turned";
        }
    }
}

const Deobfuscator::Glyph* Deobfuscator::lookup_glyph(char32_t code) const {
    if (code < ascii.size()) return &ascii[code];
    const std::unordered_map<char32_t, Glyph>::const_iterator it = other.find(code);
    return it == other.end() ? nullptr : &it->second;
}

bool Deobfuscator::find_spelling(const Trie& trie, std::span<const spelling::Choices> pattern,
                                 decoding::Words policy, spelling::Spelling& path) const {
    if (policy == decoding::Words::reject) return false;
    return spelling::find(trie, pattern, path, [this, policy](std::span<const std::string_view> parts) -> spelling::Verdict {
        if (policy == decoding::Words::any || main_swear_words.empty()) return spelling::Verdict::accept;
        std::string candidate;
        for (std::string_view piece : parts) candidate += piece;
        if (main_swear_words.contains(candidate)) return spelling::Verdict::accept;
        if (policy == decoding::Words::prefer_main && mask_words.contains(candidate)) return spelling::Verdict::fallback;
        return spelling::Verdict::reject;
    });
}

bool Deobfuscator::decode_chunk(std::string& text, Token chunk, const Trie& trie, bool whole) const {
    std::array<spelling::Choices, spelling::max_units> slots;
    std::array<std::size_t, spelling::max_units + 1> offsets;
    unsigned count = 0, digit_run = 0, repeats = 0;
    bool turned = false, foreign = false, overflow = false;
    decoding::Evidence evidence;

    for (std::size_t pos = chunk.start; pos < chunk.end;) {
        const std::string_view rest(text.data() + pos, chunk.end - pos);
        const CodePoint point = read_utf8(rest);
        if (point.value < 0) return false;
        const char32_t c = static_cast<char32_t>(point.value);
        const Glyph* glyph = lookup_glyph(c);
        foreign |= c >= 128;
        turned |= glyph && glyph->turns;
        const std::size_t begin = pos;
        pos += point.width;
        // Reversal can turn several bytes into one choice even after the forward limit.
        if (count == slots.size()) {
            overflow = true;
            continue;
        }
        if (c < 128) {
            for (const Substitution& entry : sequences[c]) {
                if (!rest.starts_with(entry.key)) continue;
                slots[count].letters = entry.letters;
                pos = begin + entry.key.size();
                break;
            }
        }
        const bool sequence = pos > begin + point.width;
        const char ch = rest.front();
        const bool hidden = decoding::mask(ch) || decoding::weak(ch);
        const bool same = count && slots[count - 1].code == c;
        repeats = same && !sequence && !hidden ? repeats + 1 : 0;
        if (sequence) ++evidence.substitutes;
        else if (decoding::letter(ch) || (c >= 128 && (!glyph || glyph->letters.empty()))) ++evidence.letters;
        else if (hidden) { ++evidence.masks; evidence.weak += decoding::weak(ch); }
        else if (decoding::filler(ch) || decoding::control(ch)) ++evidence.fillers;
        else if (!repeats) { ++evidence.substitutes; evidence.digits += decoding::digit(ch); }
        if (!sequence) digit_run = decoding::digit(ch) ? digit_run + 1 : 0;
        evidence.long_number |= digit_run >= 3;
        // A third occurrence makes the second optional. Skip the rest of the run.
        if (repeats > 2) continue;
        spelling::Choices& slot = slots[count];
        slot.code = sequence ? decoding::sequence_code : c;
        if (repeats < 2 && glyph && !sequence) slot.letters = glyph->letters;
        if (repeats < 2 && c >= 128) slot.literal = rest.substr(0, point.width);
        if (repeats == 2) slots[count - 1].skippable = true;
        slot.skippable = repeats == 2 || (repeats && decoding::rare(ch));
        evidence.stretch |= slot.skippable;
        offsets[count++] = begin;
    }
    if (!count) return false;
    const std::string_view word = part(text, chunk);
    offsets[count] = chunk.end;
    evidence.inner_masks = !decoding::mask(word.front()) && !decoding::mask(text[offsets[count - 1]]);
    evidence.initial = count >= 3 && evidence.letters == 1 && evidence.masks + 1 == count
        && decoding::initials(word.front()) && word.find_first_not_of('*', 1) == word.npos;
    const decoding::Words policy = overflow ? decoding::Words::reject : decoding::select_words(evidence);

    const std::span<spelling::Choices> pattern(slots.data(), count);
    for (spelling::Choices& slot : pattern) {
        if (slot.code >= 128) continue;
        const char c = static_cast<char>(slot.code);
        if (turned && !slot.letters.empty() && !ascii[c].flipped.empty()) slot.letters = ascii[c].flipped;
        slot.skippable |= decoding::control(c) || decoding::upper(c) || decoding::filler(c)
            || (decoding::mask(c) && evidence.masks <= 3 && !evidence.initial);
    }

    spelling::Spelling path;
    if (!find_spelling(trie, pattern, policy, path)) {
        if (!whole || !foreign) return false;
        if (turned) {
            reverse_utf8(text, chunk);
            if (decode_chunk(text, chunk, trie, false)) return true;
            reverse_utf8(text, chunk);
        }
        if (!find_spelling(context_trie, pattern, policy, path)) return false;
    }

    // Keep byte offsets stable for the mapping back to the original text.
    for (unsigned i = 0; i < count; ++i) {
        if (path[i].size() == 1) text[offsets[i]] = path[i].front();
        std::fill(text.data() + offsets[i] + path[i].size(), text.data() + offsets[i + 1], '*');
    }
    return true;
}

// Three ASCII bytes are indexed exactly. Longer edges share a 16-bit filter.
std::uint32_t Deobfuscator::edge(std::string_view word, std::size_t length, bool suffix) const {
    const std::string_view key = word_edge(word, length, suffix);
    if (length == 3) return decoding::edge_slots + (key[0] * 128 + key[1]) * 128 + key[2];
    std::uint64_t bytes = 0;
    std::memcpy(&bytes, key.data(), length);
    const std::uint64_t multiplier = suffix ? decoding::suffix_multiplier : decoding::prefix_multiplier;
    return (bytes * multiplier) >> 48;
}

void Deobfuscator::load_glue_words(const WordSet& words, Ranks ranks) {
    main_swear_words = words;
    glue_ranks = std::move(ranks);
    glue_edges.assign(decoding::edge_slots + decoding::ascii_triples, false);
    for (bool suffix : {false, true}) {
        std::unordered_map<std::string_view, int> counts;
        for (const Ranks::value_type& entry : glue_ranks) {
            if (entry.first.size() >= 4) ++counts[word_edge(entry.first, 4, suffix)];
        }
        for (std::string_view w : words) {
            if (w.size() < 3 || w.find(' ') != w.npos) continue;
            if (w.size() == 3 && ((w[0] | w[1] | w[2]) & 128)) continue;
            const bool common = w.size() >= 6 && counts[word_edge(w, 4, suffix)] > decoding::max_shared_edges;
            const std::size_t n = common ? 6 : std::min<std::size_t>(4, w.size());
            glue_edges[edge(w, n, suffix)] = true;
        }
    }
}

bool Deobfuscator::is_split_word(std::string_view text, Token left, Token right) const {
    if (left.separator || right.separator || right.start != left.end + 1 || !decoding::split(text[left.end])) return false;
    if (right.end - left.start < 5 || right.end - left.start > 33) return false;

    char prefix[4];
    for (std::size_t i = 0; i < 4; ++i) prefix[i] = text[left.start + i + (left.start + i >= left.end)];
    if (!glue_edges[edge({prefix, 4}, 4)]) return false;

    std::string a(part(text, left)), b(part(text, right));
    if (!main_swear_words.contains(a + b)) return false;
    for (std::size_t i = left.start; i < right.end; ++i) if (static_cast<unsigned char>(text[i]) >= 128) return false;
    const std::string_view before = text.substr(0, left.start);
    if (a.size() == 1 && (before.ends_with("'") || before.ends_with("\u2019"))) return false;
    if (decoding::protect_known_pairs && (a.size() == 1 || glue_ranks.contains(a))
        && (b.size() == 1 || glue_ranks.contains(b))) return false;
    return !main_swear_words.contains(a) && !main_swear_words.contains(b);
}

// Mark boundaries reachable via whole words or digit runs.
bool Deobfuscator::can_segment(std::string_view text, std::size_t limit, bool allow_swear) const {
    std::bitset<256> reached(1);
    for (std::size_t i = 0; i < text.size(); ++i) {
        if (!reached[i]) continue;
        const std::size_t after_digits = text.find_first_not_of("0123456789", i);
        if (after_digits == text.npos) return true;
        reached.set(after_digits);
        for (std::size_t end = i + 1; end <= text.size() && end <= i + 32; ++end) {
            const std::string piece(text.substr(i, end - i));
            const Ranks::const_iterator rank = glue_ranks.find(piece);
            const bool common = rank != glue_ranks.end() && rank->second < limit;
            if (common || (allow_swear && main_swear_words.contains(piece))) reached.set(end);
        }
    }
    return reached.test(text.size());
}

void Deobfuscator::decode_glued(std::string& text, Token& token, const Trie& trie) const {
    if (glue_ranks.empty() || token.separator) return;
    const std::string_view word = part(text, token);
    if (word.size() < 5 || word.size() > 255) return;
    std::string_view core = word;
    while (core.size() > 5 && core.front() == 'x') core.remove_prefix(1);
    while (core.size() > 5 && core.back() == 'x') core.remove_suffix(1);
    for (std::size_t i = 0; i < 4; ++i) {
        if ((core[i] | core[core.size() - 4 + i]) & 128) return;
    }
    if (!has_edge(core, 4) && !(core.size() >= 6 && has_edge(core, 6)) && !has_edge(core, 3)) return;

    std::uint32_t node = 0;
    for (std::size_t end = 1; end <= word.size(); ++end) {
        node = trie.next(node, static_cast<char32_t>(word[end - 1]));
        for (const Match& m : trie.at(node).matches) {
            if (m.spaces || m.length > end || m.length < decoding::min_glued_word || m.length == word.size()) continue;
            const std::size_t start = end - m.length;
            // The common trie also contains variants and contextual words.
            if (!main_swear_words.contains(std::string(word.substr(start, m.length)))) continue;
            if (decoding::protect_known_words && glue_ranks.contains(std::string(word))) return;
            const unsigned limit = m.length >= decoding::min_long_word ? decoding::glue_joiners : decoding::short_joiners;
            if (!can_segment(word.substr(0, start), limit, true)) continue;
            if (!can_segment(word.substr(end), limit, true)) continue;
            if (decoding::protect_common_phrases && can_segment(word, decoding::glue_joiners, false)) return;

            std::fill_n(text.data() + token.start, start, '*');
            std::fill_n(text.data() + token.start + end, word.size() - end, '*');
            token.separator = '*';
            return;
        }
    }
}

std::size_t Deobfuscator::join_across_gaps(std::string& text, std::span<Token> tokens) const {
    std::size_t kept = 0;
    for (std::size_t i = 0; i < tokens.size(); ++i) {
        Token token = tokens[i];
        std::size_t last = i;
        if (i + 1 < tokens.size() && !token.separator && single_letter(text, token)) {
            const std::string_view spacing = gap(text, token, tokens[i + 1]);
            if (!spacing.empty() && spacing.size() <= decoding::max_gap && spacing != ". " && spacing != ", "
                && std::ranges::all_of(spacing, decoding::separator)) {
                while (last + 1 < tokens.size() && !tokens[last + 1].separator
                       && single_letter(text, tokens[last + 1]) && gap(text, tokens[last], tokens[last + 1]) == spacing) {
                    ++last;
                }
            }
        }
        if (last < i + 2) {
            const bool pair = i + 1 < tokens.size() && !glue_ranks.empty() && is_split_word(text, token, tokens[i + 1]);
            last = pair ? i + 1 : i;
        }
        while (i < last) merge(text, token, tokens[++i]);
        tokens[kept++] = token;
    }
    return kept;
}

void Deobfuscator::decode(std::string& text, std::vector<Token>& tokens, std::size_t first,
                          const Trie& trie, bool lite) const {
    if (!lite && text.find('\xe2') != text.npos) tokens.resize(reverse_overridden(text, tokens, first));
    std::size_t kept = first, i = first, marker = 0;
    while (i < tokens.size()) {
        const Token token = tokens[i];
        if (lite && (!marker || marker + 1 < token.start)) marker = next_marker(text, token.start ? token.start - 1 : 0);
        if (marker > token.end) {
            while (i < tokens.size() && tokens[i].end < marker) tokens[kept++] = tokens[i++];
            continue;
        }
        if (!lite && !needs_decoding(text, token)) {
            decode_glued(text, tokens[i], trie);
            tokens[kept++] = tokens[i++];
            continue;
        }

        std::size_t last = i;
        while (last + 1 < tokens.size() && joinable(text, tokens[last], tokens[last + 1])) ++last;
        const std::size_t floor = kept ? tokens[kept - 1].end : 0;
        const Token window = extend_window(text, token, tokens[last], floor);

        // Only the whole window gets a reverse or context lookup and a retry without markup.
        std::size_t from = i, to = last;
        Token match = window;
        bool found = token.separator != ' ' && decode_chunk(text, match, trie, true);
        if (!found && token.separator != ' ' && (window.start != token.start || window.end != tokens[last].end)) {
            match = {token.start, tokens[last].end, '*'};
            found = decode_chunk(text, match, trie, false);
        }

        // Try shorter windows, longest first and left to right.
        const std::size_t retries = last - i <= decoding::max_retry_tokens ? last - i : 0;
        for (std::size_t width = retries; !found && width; --width) {
            for (std::size_t right = i + width - 1; !found && right <= last; ++right) {
                from = right + 1 - width;
                to = right;
                match = {from == i ? window.start : tokens[from].start, to == last ? window.end : tokens[to].end, '*'};
                const bool extended = match.start != tokens[from].start || match.end != tokens[to].end;
                if (width == 1 && !extended && !has_marks(part(text, tokens[from]))) continue;
                found = decode_chunk(text, match, trie, false);
            }
        }

        const std::size_t unchanged_end = found ? from : last + 1;
        while (i < unchanged_end) {
            decode_glued(text, tokens[i], trie);
            tokens[kept++] = tokens[i++];
        }
        if (found) {
            tokens[kept++] = match;
            i = to + 1;
        }
    }
    if (!lite) kept = first + join_across_gaps(text, std::span<Token>(tokens).subspan(first, kept - first));
    tokens.resize(kept);
}
