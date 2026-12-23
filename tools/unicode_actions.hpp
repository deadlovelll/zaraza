#pragma once

#include <string>
#include <utf8proc.h>
#include "char_classifier/char_classifier.hpp"
#include "confusables_mapper/confusables_mapper.hpp"
#include "diacritics_stripper/diacritics_stripper.hpp"

class UnicodeActions {
public:
    // Override the plain result directly. Uppercase symbols remain optional for the decoder.
    struct Override { char32_t input, output; };
    static constexpr Override overrides[] = {
        {U'⠁','a'}, {U'⠃','b'}, {U'⠉','c'}, {U'⠙','d'}, {U'⠑','e'}, {U'⠋','f'}, {U'⠛','g'},
        {U'⠓','h'}, {U'⠊','i'}, {U'⠚','j'}, {U'⠅','k'}, {U'⠇','l'}, {U'⠍','m'}, {U'⠝','n'},
        {U'⠕','o'}, {U'⠏','p'}, {U'⠟','q'}, {U'⠗','r'}, {U'⠎','s'}, {U'⠞','t'}, {U'⠥','u'},
        {U'⠧','v'}, {U'⠺','w'}, {U'⠭','x'}, {U'⠽','y'}, {U'⠵','z'},
        {U'©','C'}, {U'®','R'}, {U'€','E'}, {U'∑','E'}, {U'£','L'}, {U'°','O'}, {U'¤','O'},
        {U'⊙','O'}, {U'☺','O'}, {U'§','S'}, {U'∫','S'}, {U'┴','T'}, {U'¡','I'},
        {U'¦','I'}, {U'∩','N'}, {U'∆','A'}, {U'ß','B'}, {U'µ','U'},
        {0x202E,0x202E}, {0x202D,0x202D}, {0x202C,0x202C}, {0x2069,0x2069}
    };

    std::string replacement(char32_t cp, CharKind kind) {
        if (kind == CharKind::Invisible) return {};
        if (kind == CharKind::Space) return " ";
        if (kind == CharKind::Regular) {
            if (char latin = ConfusablesMapper::to_latin(cp)) return {latin};
            char32_t mapped = lower(cp);
            return mapped == cp ? encode(cp) : emit(mapped);
        }
        if (kind == CharKind::Diacritic) return strip(cp);
        return decompose(cp, kind);
    }

    CharClassifier classifier;
    DiacriticsStripper accents;

    char32_t lower(char32_t cp) {
        return static_cast<char32_t>(utf8proc_tolower(static_cast<utf8proc_int32_t>(cp)));
    }

    std::string encode(char32_t cp) {
        utf8proc_uint8_t bytes[4];
        utf8proc_ssize_t n = utf8proc_encode_char(static_cast<utf8proc_int32_t>(cp), bytes);
        return {reinterpret_cast<const char*>(bytes), static_cast<std::size_t>(n)};
    }

private:
    std::string emit(char32_t cp) {
        if (char latin = ConfusablesMapper::to_latin(cp)) return {latin};
        return encode(cp);
    }

    std::string strip(char32_t cp) {
        char32_t letters[4];
        int n = accents.strip(cp, letters);
        std::string result;
        for (int i = 0; i < n; ++i) result += emit(letters[i]);
        return result;
    }

    std::string decompose(char32_t cp, CharKind kind) {
        const bool fold = kind == CharKind::CaseFolding;
        const unsigned flags = fold ? UTF8PROC_CASEFOLD : UTF8PROC_DECOMPOSE | UTF8PROC_COMPAT;
        utf8proc_int32_t parts[32]; // Longest compatibility decomposition is 18 code points.
        utf8proc_int32_t input = static_cast<utf8proc_int32_t>(fold ? lower(cp) : cp);
        utf8proc_ssize_t n = utf8proc_decompose_char(input, parts, 32, flags, nullptr);
        if (n <= 0 || n > 32) return emit(lower(cp));
        if (!fold) {
            for (int i = 0; i < n; ++i) {
                if (accents.is_diacritic_mark(static_cast<char32_t>(parts[i]))) return strip(cp);
            }
        }
        n = utf8proc_normalize_utf32(parts, n, UTF8PROC_STABLE | UTF8PROC_COMPOSE);
        if (n <= 0) return emit(lower(cp));
        if (!fold && n == 3 && parts[0] == '(' && parts[2] == ')') {
            parts[0] = parts[1];
            n = 1;
        }
        std::string result;
        for (int i = 0; i < n; ++i) {
            char32_t part = static_cast<char32_t>(parts[i]);
            if (!fold && classifier.classify(part) == CharKind::CaseFolding) {
                result += decompose(part, CharKind::CaseFolding);
            } else {
                result += emit(fold ? part : lower(part));
            }
        }
        return result;
    }
};
