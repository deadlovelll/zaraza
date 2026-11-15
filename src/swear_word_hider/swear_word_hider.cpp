#include <algorithm>
#include <bit>
#include <cstring>
#include <span>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

#include "swear_word_hider/swear_word_hider.hpp"

#include <utf8proc.h>

void SwearWordHider::find_profane_tokens(
    const std::string& text,
    std::vector<Token>& tokens,
    const Trie& trie,
    ProfaneSearch& search
) {
    const utf8proc_uint8_t* bytes = reinterpret_cast<const utf8proc_uint8_t*>(text.data());
    std::uint32_t node = search.node;
    std::size_t next = search.carried;
    for (std::size_t block = search.carried; block < tokens.size(); block += 64) {
        std::uint64_t keep = trie.filter.may_match(text, tokens, block);
        while (keep != 0) {
            std::size_t k = block + static_cast<std::size_t>(std::countr_zero(keep));
            keep &= keep - 1;
            // A skipped token can't be inside a match
            if (k != next) {
                node = 0;
            }
            next = k + 1;
            node = next_node(trie, node, U' ');
            const Token token = tokens[k];
            for (std::size_t i = token.start; i < token.end;) {
                if (bytes[i] == static_cast<utf8proc_uint8_t>(token.separator)) {
                    ++i;
                    continue;
                }
                if (bytes[i] < 0x80) {
                    node = next_node(trie, node, bytes[i]);
                    ++i;
                    continue;
                }
                // Inline UTF-8 decode, tokenizer already validated it
                std::size_t len = bytes[i] >= 0xF0 ? 4 : bytes[i] >= 0xE0 ? 3 : 2;
                // Lead byte bits, then 6 bits per continuation byte
                char32_t code_point = bytes[i] & (0x7Fu >> len);
                for (std::size_t j = 1; j < len; ++j) {
                    code_point = (code_point << 6) | (bytes[i + j] & 0x3Fu);
                }
                node = next_node(trie, node, code_point);
                i += len;
            }
            for (
                const Match& match : 
                reinterpret_cast<const Node*>(reinterpret_cast<const char*>(trie.nodes.data()) + node)->matches
            ) {
                std::size_t matched = matched_tokens(text, tokens, k, match);
                std::size_t skipped = matched == 0 ? leading_article(text, token, match) : 0;
                if (matched == 0 && skipped == 0) {
                    continue;
                }
                matched = std::max<std::size_t>(matched, 1);
                std::uint8_t doubt = 0;
                if (match.contextual) {
                    Context context = in_context(text, tokens, k + 1 - matched, k);
                    doubt = context == Context::yes ? 0 : context == Context::unless_name || ambiguous ? 1 : 2;
                }
                // A word a surer match already hides stays hidden: Fuck it
                while (
                    !search.profane_tokens.empty()
                    && search.profane_tokens.back().start >=
                    search.dropped + tokens[k + 1 - matched].start + skipped
                    && search.profane_tokens.back().doubt >= doubt
                ) {
                    search.profane_tokens.pop_back();
                }
                // A phrase hides all but its one- and two-letter and common words, if anything is left: i will **** you
                auto common = [&](std::size_t m) {
                    return tokens[m].end - tokens[m].start <= 2
                        || common_words.contains(text.substr(tokens[m].start, tokens[m].end - tokens[m].start));
                };
                std::size_t rare = 0;
                for (std::size_t m = k + 1 - matched; matched > 1 && m <= k; ++m) {
                    rare += common(m) ? 0 : 1;
                }
                for (std::size_t m = k + 1 - matched; m <= k; ++m) {
                    if (rare > 0 && common(m)) {
                        continue;
                    }
                    std::size_t start = tokens[m].start + (m == k ? skipped : 0);
                    if (
                        doubt > 0 && !search.profane_tokens.empty()
                        && search.profane_tokens.back().start >= search.dropped + start
                    ) {
                        continue;
                    }
                    search.profane_tokens.push_back(
                        {search.dropped + start, search.dropped + tokens[m].end, tokens[m].separator, doubt}
                    );
                }
            }
        }
    }
    if (next != tokens.size()) {
        node = 0;
    }
    search.node = node;
    search.carried = std::min(tokens.size(), trie.max_spaces);
    tokens.erase(tokens.begin(), tokens.end() - static_cast<std::ptrdiff_t>(search.carried));
}

std::string SwearWordHider::hide_tokens(
    std::string_view text,
    const std::vector<SourceSpan>& spans
) {
    std::string censored_text;
    censored_text.reserve(text.size());
    std::size_t copied = 0;
    for (const SourceSpan& span : spans) {
        censored_text.append(text, copied, span.start - copied);
        censored_text.append(span.stars, '*');
        copied = span.end;
    }
    censored_text.append(text, copied);
    return censored_text;
}

std::size_t SwearWordHider::hide_tokens_inplace(
    std::span<char> text,
    const std::vector<SourceSpan>& spans
) {
    std::size_t written = 0;
    std::size_t copied = 0;
    for (const SourceSpan& span : spans) {
        if (written != copied) {
            std::memmove(text.data() + written, text.data() + copied, span.start - copied);
        }
        written += span.start - copied;
        // Never write over input that is not copied yet
        std::size_t stars = std::min(span.stars, span.end - written);
        std::memset(text.data() + written, '*', stars);
        written += stars;
        copied = span.end;
    }
    if (written != copied) {
        std::memmove(text.data() + written, text.data() + copied, text.size() - copied);
    }
    return written + text.size() - copied;
}

// Moby Dick, Dick Cheney, met Dick: Title-case inside a sentence, or next to another Title-case word on its line
bool SwearWordHider::looks_like_name(std::string_view text, const SourceSpan& span) {
    auto upper = [](char c) { return c >= 'A' && c <= 'Z'; };
    auto lower = [](char c) { return c >= 'a' && c <= 'z'; };
    auto title_case = [&](std::string_view word) {
        return word.size() > 1 && upper(word[0]) && std::ranges::none_of(word.substr(1), upper)
            && std::ranges::any_of(word.substr(1), lower);
    };
    if (!title_case(text.substr(span.start, span.end - span.start))) {
        return false;
    }
    auto space = [](char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; };
    // Glued into a username, hashtag or compound, it is no name: @Chink_19, #Anal, Save-A-Thot
    if (
        (span.start > 0 && !space(text[span.start - 1]) && static_cast<unsigned char>(text[span.start - 1]) < 0x80
            && std::string_view("\"'(").find(text[span.start - 1]) == std::string_view::npos)
        || (span.end < text.size() && text[span.end] == '_')
    ) {
        return false;
    }
    auto word_char = [&](char c) {
        return static_cast<unsigned char>(c) >= 0x80 || upper(c) || lower(c) || (c >= '0' && c <= '9') || c == '\'';
    };
    std::size_t at = span.start;
    while (at > 0 && space(text[at - 1]) && text[at - 1] != '\n') {
        --at;
    }
    // A message opens after the @names it answers: @user Cockroach
    std::size_t mention = at;
    while (mention > 0 && !space(text[mention - 1])) {
        --mention;
    }
    if (
        at > 0 && text[mention] != '@'
        && std::string_view(".!?\n\"'(:").find(text[at - 1]) == std::string_view::npos
    ) {
        return true;
    }
    std::size_t prev_end = span.start;
    while (prev_end > 0 && !word_char(text[prev_end - 1]) && text[prev_end - 1] != '\n') {
        --prev_end;
    }
    std::size_t prev_start = prev_end;
    while (prev_start > 0 && word_char(text[prev_start - 1])) {
        --prev_start;
    }
    std::size_t next_start = span.end;
    while (next_start < text.size() && !word_char(text[next_start]) && text[next_start] != '\n') {
        ++next_start;
    }
    std::size_t next_end = next_start;
    while (next_end < text.size() && word_char(text[next_end])) {
        ++next_end;
    }
    // Alone on its line, a Title-case word is a name too: a surname in a table cell, Cumming
    return title_case(text.substr(prev_start, prev_end - prev_start))
        || title_case(text.substr(next_start, next_end - next_start)) || (prev_start == prev_end && next_start == next_end);
}

// Inside a URL, an e-mail address or a file path nothing is hidden: https://x.com/fuck, dick@company.com,
// C:\Users\fuck; a mention stays hidden: @cocksucker
bool SwearWordHider::in_address(std::string_view text, const SourceSpan& span) {
    auto space = [](char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; };
    std::size_t start = span.start;
    while (start > 0 && !space(text[start - 1])) {
        --start;
    }
    std::size_t end = span.end;
    while (end < text.size() && !space(text[end])) {
        ++end;
    }
    std::string_view run = text.substr(start, end - start);
    auto alnum = [](char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'); };
    // A path has a real shape (C:\x, \\server, /home/x, ~/x): leet such as f\_/ck or /\/igger, and /r/name, are no paths
    std::size_t root = run.starts_with("/") ? 1 : run.starts_with("~/") || run.starts_with("./") ? 2 : 0;
    std::size_t segment = root;
    while (root > 0 && segment < run.size() && (alnum(run[segment]) || run[segment] == '.' || run[segment] == '_' || run[segment] == '-')) {
        ++segment;
    }
    if (
        (run.size() > 2 && alnum(run[0]) && run[1] == ':' && run[2] == '\\') || run.starts_with("\\\\")
        || (root > 0 && segment - root >= 2 && segment < run.size() && run[segment] == '/')
    ) {
        return true;
    }
    // Only the address itself: a word glued to it stays hidden, shit...http://x.com, http://t.co/x&#8221;bitch
    auto covers = [&](std::size_t from, std::size_t to) {
        return start + from <= span.start && span.end <= start + to;
    };
    std::size_t scheme = run.find("://");
    std::size_t url = scheme != std::string_view::npos ? scheme : run.find("www.") != std::string_view::npos ? run.find("www.") : run.find("WWW.");
    if (url != std::string_view::npos) {
        while (scheme != std::string_view::npos && url > 0 && alnum(run[url - 1])) {
            --url;
        }
        std::size_t url_end = url;
        while (url_end < run.size() && run.substr(url_end, 2) != "&#"
               && (alnum(run[url_end]) || std::string_view("-._~:/?#[]@!$&()*+,;=%").find(run[url_end]) != std::string_view::npos)) {
            ++url_end;
        }
        if (covers(url, url_end)) {
            return true;
        }
    }
    std::size_t at = run.find('@');
    if (at == std::string_view::npos || at == 0) {
        return false;
    }
    std::size_t local = at;
    while (local > 0 && (alnum(run[local - 1]) || std::string_view("._%+-").find(run[local - 1]) != std::string_view::npos)) {
        --local;
    }
    std::size_t domain_end = at + 1;
    while (domain_end < run.size() && (alnum(run[domain_end]) || run[domain_end] == '.' || run[domain_end] == '-')) {
        ++domain_end;
    }
    return local < at && run.substr(at, domain_end - at).find('.') != std::string_view::npos && covers(local, domain_end);
}

std::uint32_t SwearWordHider::next_node(const Trie& trie, std::uint32_t node, char32_t ch) {
    const char* base = reinterpret_cast<const char*>(trie.nodes.data());
    if (ch < trie.columns.size()) {
        return *reinterpret_cast<const std::uint32_t*>(base + sizeof(std::uint32_t) * trie.columns[ch] + node);
    }
    for (;;) {
        const Node& current = *reinterpret_cast<const Node*>(base + node);
        std::unordered_map<char32_t, std::uint32_t>::const_iterator child = current.others.find(ch);
        if (child != current.others.end()) {
            return child->second;
        }
        if (node == 0) {
            return 0;
        }
        node = current.fail;
    }
}

std::size_t SwearWordHider::matched_tokens(
    const std::string& text,
    const std::vector<Token>& tokens,
    std::size_t last,
    const Match& match
) {
    std::size_t spaces = match.spaces;
    if (spaces > last) {
        return 0;
    }
    std::size_t length = spaces;
    for (std::size_t k = last - spaces; k <= last; ++k) {
        length += tokens[k].end - tokens[k].start;
        if (tokens[k].separator != '\0') {
            length -= static_cast<std::size_t>(std::count(
                text.begin() + static_cast<std::ptrdiff_t>(tokens[k].start),
                text.begin() + static_cast<std::ptrdiff_t>(tokens[k].end),
                tokens[k].separator
            ));
        }
    }
    return length == match.length ? spaces + 1 : 0;
}

// A context word among the two words before or the one after: you dick, suck my dick, not Moby Dick.
// Words of one or two letters before don't count toward the two: you're a dick, you are an idiot.
// shortcut: words outside the current batch (128 KiB) are not seen; a word on a batch edge loses its context
SwearWordHider::Context SwearWordHider::in_context(
    const std::string& text,
    const std::vector<Token>& tokens,
    std::size_t first,
    std::size_t last
) {
    // A decoded or spaced word counts too: y*ou, y o u
    auto word_at = [&](std::size_t k) {
        std::string word = text.substr(tokens[k].start, tokens[k].end - tokens[k].start);
        if (tokens[k].separator != '\0') {
            std::erase(word, tokens[k].separator);
        }
        return word;
    };
    auto gap_has = [&](std::size_t from, std::size_t to, std::string_view marks) {
        return std::string_view(text).substr(from, to - from).find_first_of(marks) != std::string_view::npos;
    };
    // shortcut: a batch edge (128 KiB) counts as a line edge
    bool line_start = first == 0 || gap_has(tokens[first - 1].end, tokens[first].start, "\n");
    bool line_end = last + 1 == tokens.size() || gap_has(tokens[last].end, tokens[last + 1].start, "\n");
    std::size_t after = tokens[last].end;
    while (after < text.size() && after < tokens[last].end + 2 && text[after] == ' ') {
        ++after;
    }
    // A strong insult opening or closing a line, gg idiots
    if (first == last && edge_words.contains(word_at(first)) && (line_start || line_end)) {
        return Context::yes;
    }
    for (std::size_t k = first, words = 0; k > 0 && words < 2;) {
        std::string word = word_at(--k);
        if (context_words.contains(word)) {
            return Context::yes;
        }
        words += word.size() > 2;
    }
    if (last + 1 < tokens.size() && context_words.contains(word_at(last + 1))) {
        return Context::yes;
    }
    // A two-word context phrase reaches seven words back within the clause: you are such a pathetic little dick
    for (std::size_t k = first; k-- > 1 && first - k <= 7 && !gap_has(tokens[k].end, tokens[k + 1].start, ".!?;\n");) {
        if (context_words.contains(word_at(k - 1) + " " + word_at(k))) {
            return Context::yes;
        }
    }
    // Any other ambiguous word shouted (dick!) or at an edge of a short line (a message, a post: in a book's
    // paragraph an edge says little), unless a name (Moby Dick!) or a play's speaker label: BASTARD. Hast thou...
    const std::size_t short_line = 20;
    std::size_t words = last + 1 - first;
    for (std::size_t k = first; k > 0 && words <= short_line && !gap_has(tokens[k - 1].end, tokens[k].start, "\n"); --k) {
        ++words;
    }
    for (std::size_t k = last; k + 1 < tokens.size() && words <= short_line && !gap_has(tokens[k].end, tokens[k + 1].start, "\n"); ++k) {
        ++words;
    }
    bool shouted = after < text.size() && text[after] == '!';
    bool speaker = line_start && tokens[last].end < text.size() && text[tokens[last].end] == '.';
    return shouted || ((line_start || line_end) && words <= short_line && !speaker) ? Context::unless_name : Context::no;
}

// A doubtful word stays hidden next to other profanity on its line: fuck this, what a dick
void SwearWordHider::drop_doubtful(std::string_view text, std::vector<SourceSpan>& spans) {
    if (std::ranges::none_of(spans, [](const SourceSpan& span) { return span.doubt == 2; })) {
        return;
    }
    std::vector<std::size_t> line(spans.size());
    for (std::size_t i = 0, lines = 0, from = 0; i < spans.size(); from = spans[i++].end) {
        lines += static_cast<std::size_t>(std::ranges::count(text.substr(from, spans[i].start - from), '\n'));
        line[i] = lines;
    }
    std::vector<bool> keep(spans.size(), true);
    for (std::size_t a = 0, b = 0; a < spans.size(); a = b) {
        bool other = false;
        for (b = a; b < spans.size() && line[b] == line[a]; ++b) {
            other = other || spans[b].doubt < 2;
        }
        for (std::size_t e = a; e < b; ++e) {
            keep[e] = spans[e].doubt < 2 || other;
        }
    }
    std::size_t kept = 0;
    for (std::size_t i = 0; i < spans.size(); ++i) {
        if (keep[i]) {
            spans[kept++] = spans[i];
        }
    }
    spans.resize(kept);
}

// a f u c k: spaced letters took the article in, so the word starts after it
std::size_t SwearWordHider::leading_article(
    const std::string& text,
    const Token& token,
    const Match& match
) {
    if (match.spaces != 0 || token.separator != ' ' || (text[token.start] != 'a' && text[token.start] != 'i')) {
        return 0;
    }
    std::size_t letters = token.end - token.start - static_cast<std::size_t>(std::count(
        text.begin() + static_cast<std::ptrdiff_t>(token.start),
        text.begin() + static_cast<std::ptrdiff_t>(token.end),
        ' '
    ));
    return letters == match.length + 1 ? 2 : 0;
}
