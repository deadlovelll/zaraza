#include "swear_word_hider/swear_word_hider.hpp"

#include <algorithm>
#include <bit>
#include <cstring>
#include <utf8proc.h>

void SwearWordHider::find_profane_tokens(
    const std::string& text, std::vector<Token>& tokens, const Trie& trie, ProfaneSearch& search
) {
    const std::uint8_t* bytes = reinterpret_cast<const std::uint8_t*>(text.data());
    std::uint32_t node = search.node;
    std::size_t next = search.carried;
    std::vector<Token>& hits = search.profane_tokens;
    for (std::size_t block = next; block < tokens.size(); block += 64) {
        for (std::uint64_t keep = trie.filter.may_match(text, tokens, block); keep; keep &= keep - 1) {
            std::size_t k = block + std::countr_zero(keep);
            // Skipped tokens break phrases.
            node = trie.next(k == next ? node : 0, U' ');
            next = k + 1;
            const Token& token = tokens[k];
            for (std::size_t i = token.start; i < token.end;) {
                std::int32_t cp = bytes[i];
                std::ptrdiff_t width = cp < 128 ? 1 : utf8proc_iterate(bytes + i, token.end - i, &cp);
                if (width <= 0) { node = 0; break; }
                i += width;
                if (cp != token.separator) node = trie.next(node, cp);
            }
            for (const Match& match : trie.at(node).matches) {
                if (match.spaces > k) continue;
                std::size_t first = k - match.spaces;
                std::size_t length = match.spaces;
                for (const Token& part : std::span(tokens).subspan(first, match.spaces + 1)) {
                    std::string_view word(text.data() + part.start, part.end - part.start);
                    length += word.size();
                    if (part.separator) length -= std::ranges::count(word, part.separator);
                }
                std::size_t skip = 0;
                if (length != match.length) {
                    // In "a f u c k" the tokenizer absorbed the article.
                    if (match.spaces || token.separator != ' ' || length != match.length + 1
                        || (text[token.start] != 'a' && text[token.start] != 'i')) continue;
                    skip = 2;
                }
                Doubt level = match.contextual ? doubt(text, tokens, first, k) : certain;
                std::size_t start = search.dropped + tokens[first].start + skip;
                while (!hits.empty() && hits.back().start >= start && hits.back().doubt >= level) hits.pop_back();

                // Keep common words visible unless that would expose the whole phrase.
                std::size_t first_rare = first;
                while (match.spaces && first_rare <= k && common(text, tokens[first_rare])) ++first_rare;
                for (std::size_t i = first_rare <= k ? first_rare : first; i <= k; ++i) {
                    const Token& part = tokens[i];
                    if (i > first_rare && common(text, part)) continue;
                    start = search.dropped + part.start + skip;
                    if (level && !hits.empty() && hits.back().start >= start) continue;
                    hits.push_back({start, search.dropped + part.end, part.separator, level});
                }
            }
        }
    }
    search.node = next == tokens.size() ? node : 0;
    search.carried = std::min(tokens.size(), trie.max_spaces);
    tokens.erase(tokens.begin(), tokens.end() - static_cast<std::ptrdiff_t>(search.carried));
}

bool SwearWordHider::common(const std::string& text, const Token& token) {
    return token.end - token.start <= 2 || common_words.contains(text.substr(token.start, token.end - token.start));
}

std::string SwearWordHider::word_at(std::string_view text, const Token& token) {
    std::string word(text.substr(token.start, token.end - token.start));
    if (token.separator) std::erase(word, token.separator);
    return word;
}

std::string_view SwearWordHider::gap(std::string_view text, std::span<const Token> tokens, std::size_t right) {
    // At a batch boundary no further context is available.
    if (!right || right == tokens.size()) return "\n";
    return text.substr(tokens[right - 1].end, tokens[right].start - tokens[right - 1].end);
}

SwearWordHider::Doubt SwearWordHider::doubt(
    std::string_view text, std::span<const Token> tokens, std::size_t first, std::size_t last
) {
    bool line_start = gap(text, tokens, first).find('\n') != text.npos;
    bool line_end = gap(text, tokens, last + 1).find('\n') != text.npos;
    if ((line_start || line_end) && first == last && edge_words.contains(word_at(text, tokens[first]))) return certain;
    if (last + 1 < tokens.size() && context_words.contains(word_at(text, tokens[last + 1]))) return certain;

    // Look back two words, ignoring short ones for distance: "you are an idiot".
    for (std::size_t i = first, words = 0; i && words < 2;) {
        std::string word = word_at(text, tokens[--i]);
        if (context_words.contains(word)) return certain;
        words += word.size() > 2;
    }
    // A context pair can end up to seven words back in this clause.
    for (std::size_t i = first; i > 1 && first - i < 7; --i) {
        if (gap(text, tokens, i).find_first_of(".!?;\n") != text.npos) break;
        if (context_words.contains(word_at(text, tokens[i - 2]) + " " + word_at(text, tokens[i - 1]))) return certain;
    }
    std::string_view tail = text.substr(tokens[last].end);
    if (ambiguous || tail.starts_with('!') || tail.starts_with(" !") || tail.starts_with("  !")) return unless_name;
    if ((!line_start && !line_end) || (line_start && tail.starts_with('.'))) return needs_support;

    // At a line boundary only the other side can extend the line.
    while (!line_start && last - first < short_line && gap(text, tokens, first).find('\n') == text.npos) --first;
    while (!line_end && last - first < short_line && gap(text, tokens, last + 1).find('\n') == text.npos) ++last;
    return last - first < short_line ? unless_name : needs_support;
}

bool SwearWordHider::title_case(std::string_view word) {
    return !word.empty() && decoding::upper(word.front()) && std::ranges::none_of(word.substr(1), decoding::upper)
        && std::ranges::any_of(word.substr(1), decoding::letter);
}

bool SwearWordHider::looks_like_name(std::string_view text, const SourceSpan& span) {
    if (!title_case(text.substr(span.start, span.end - span.start))) return false;
    std::string_view before = text.substr(0, span.start), after = text.substr(span.end);
    if (after.starts_with('_')) return false;
    if (!before.empty() && static_cast<unsigned char>(before.back()) < 128
        && std::string_view(" \t\r\n\"'(").find(before.back()) == text.npos) return false;

    // A reply after @user starts a sentence. Inside a sentence, "met Dick" is a name.
    std::size_t end = before.find_last_not_of(" \t\r");
    if (end != text.npos && std::string_view(".!?\n\"'(:").find(before[end]) == text.npos
        && before[before.find_last_of(" \t\r\n", end) + 1] != '@') return true;

    // Check the adjacent words on the same line, or a surname alone in a table cell.
    while (!before.empty() && before.back() != '\n' && !word_char(before.back())) before.remove_suffix(1);
    while (!after.empty() && after.front() != '\n' && !word_char(after.front())) after.remove_prefix(1);
    std::size_t start = before.size(), stop = 0;
    while (start && word_char(before[start - 1])) --start;
    while (stop < after.size() && word_char(after[stop])) ++stop;
    return (start == before.size() && !stop) || title_case(before.substr(start)) || title_case(after.substr(0, stop));
}

bool SwearWordHider::in_address(std::string_view text, const SourceSpan& span) {
    std::size_t start = text.substr(0, span.start).find_last_of(" \t\r\n") + 1;
    std::string_view run = text.substr(start, text.find_first_of(" \t\r\n", span.end) - start);
    std::size_t first = span.start - start, last = span.end - start;
    if (run.starts_with("\\\\") || (run.size() >= 3 && alnum(run[0]) && run.substr(1, 2) == ":\\")) return true;
    // Require a directory of at least two characters to avoid treating /r/name as a path.
    std::size_t root = run.starts_with('/') ? 1 : run.starts_with("~/") || run.starts_with("./") ? 2 : 0;
    if (root) {
        std::size_t i = root;
        while (i < run.size() && (alnum(run[i]) || std::string_view("._-").find(run[i]) != text.npos)) ++i;
        if (i - root >= 2 && i < run.size() && run[i] == '/') return true;
    }

    // Only protect the URL itself, excluding text glued to it or following an HTML entity.
    std::size_t url = run.find("://");
    while (url != text.npos && url && alnum(run[url - 1])) --url;
    if (url == text.npos) url = run.find("www.");
    if (url == text.npos) url = run.find("WWW.");
    if (url <= first) {
        while (url < last && (alnum(run[url]) || (url_punctuation(run[url]) && run.substr(url, 2) != "&#"))) ++url;
        if (url == last) return true;
    }

    std::size_t at = run.find('@');
    if (!at || at == text.npos) return false;
    std::size_t local = at, end = at + 1;
    while (local && (alnum(run[local - 1]) || std::string_view("._%+-").find(run[local - 1]) != text.npos)) --local;
    while (end < run.size() && (alnum(run[end]) || run[end] == '.' || run[end] == '-')) ++end;
    return local < at && local <= first && last <= end && run.substr(at, end - at).find('.') != text.npos;
}

// Keep a line's doubtful matches only if at least one match stands on its own.
void SwearWordHider::drop_doubtful(std::string_view text, std::vector<SourceSpan>& spans) {
    if (std::ranges::find(spans, needs_support, &SourceSpan::doubt) == spans.end()) return;
    std::size_t kept = 0;
    for (std::size_t first = 0, end = 0; first < spans.size(); first = end) {
        bool supported = spans[first].doubt < needs_support;
        for (end = first + 1; end < spans.size(); ++end) {
            std::size_t from = spans[end - 1].end;
            if (text.substr(from, spans[end].start - from).find('\n') != text.npos) break;
            supported |= spans[end].doubt < needs_support;
        }
        if (!supported) continue;
        for (std::size_t i = first; i < end; ++i) spans[kept++] = spans[i];
    }
    spans.resize(kept);
}

std::string SwearWordHider::hide_tokens(std::string_view text, const std::vector<SourceSpan>& spans) {
    std::string result;
    result.reserve(text.size());
    std::size_t copied = 0;
    for (const SourceSpan& span : spans) {
        result.append(text, copied, span.start - copied);
        result.append(span.stars, '*');
        copied = span.end;
    }
    result.append(text, copied);
    return result;
}

std::size_t SwearWordHider::hide_tokens_inplace(std::span<char> text, const std::vector<SourceSpan>& spans) {
    std::size_t written = 0, copied = 0;
    for (const SourceSpan& span : spans) {
        if (written != copied) std::memmove(text.data() + written, text.data() + copied, span.start - copied);
        written += span.start - copied;
        // Never overwrite unread input.
        std::size_t stars = std::min(span.stars, span.end - written);
        std::memset(text.data() + written, '*', stars);
        written += stars;
        copied = span.end;
    }
    if (written != copied) std::memmove(text.data() + written, text.data() + copied, text.size() - copied);
    return written + text.size() - copied;
}
