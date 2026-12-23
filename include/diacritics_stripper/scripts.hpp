#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <initializer_list>

enum class Script : std::uint8_t {
    None, Adlam, Ahom, Arabic, Balinese, Bamum, BassaVah, Batak, Bengali, Bhaiksuki, Brahmi, Buginese,
    Buhid, Chakma, Cham, Coptic, Devanagari, DivesAkuru, Dogra, Duployan, EgyptianHieroglyphs, Ethiopic,
    Garay, Glagolitic, Grantha, Gujarati, GunjalaGondi, Gurmukhi, GurungKhema, Han, Hangul,
    HanifiRohingya, Hanunoo, Hebrew, Javanese, Kaithi, Kannada, KatakanaOrHiragana, Kawi, KayahLi,
    Kharoshthi, KhitanSmallScript, Khmer, Khojki, Khudawadi, Lao, Lepcha, Limbu, Mahajani, Makasar,
    Malayalam, Mandaic, Manichaean, Marchen, MasaramGondi, MeeteiMayek, MendeKikakui, Miao, Modi,
    Mongolian, Myanmar, NagMundari, Nandinagari, Newa, Nko, NyiakengPuachueHmong, OlOnal, OldPermic,
    OldUyghur, Oriya, PahawhHmong, Rejang, Samaritan, Saurashtra, Sharada, Siddham, SignWriting, Sinhala,
    Sogdian, Soyombo, Sundanese, SylotiNagri, Syriac, Tagalog, Tagbanwa, TaiTham, TaiViet, TaiYo, Takri,
    Tamil, Telugu, Thaana, Thai, Tibetan, Tifinagh, Tirhuta, Toto, TuluTigalari, Wancho, Yezidi,
    ZanabazarSquare,
};

struct ScriptRange {
    char32_t first;
    Script script;
};

inline constexpr std::size_t script_range_count = 268;

consteval std::array<ScriptRange, script_range_count> build_script_ranges() {
    struct Interval { char32_t first, end; };
    struct ScriptGroup {
        Script script;
        std::initializer_list<Interval> intervals;
    };

    // Generated from https://www.unicode.org/Public/18.0.0/ucd/Scripts.txt and ScriptExtensions.txt
    // Each interval includes its first code point and excludes its end.
    const ScriptGroup groups[] = {
        {Script::Adlam, {{0x1E900, 0x1EC71}}},
        {Script::Ahom, {{0x11700, 0x11800}}},
        {Script::Arabic, {
            {0x0600, 0x0605}, {0x0606, 0x060C}, {0x060D, 0x061B}, {0x061C, 0x061F},
            {0x0620, 0x0640}, {0x0641, 0x06DD}, {0x06DE, 0x0700}, {0x0750, 0x0780},
            {0x0870, 0x08E2}, {0x08E3, 0x0900}, {0xFB50, 0xFD3E}, {0xFD40, 0xFE10},
            {0xFE70, 0xFEFF}, {0x102E0, 0x102E1}, {0x10E60, 0x10E80}, {0x10EC2, 0x10F00},
            {0x1EE00, 0x1F000},
        }},
        {Script::Balinese, {{0x1B00, 0x1B80}}},
        {Script::Bamum, {{0xA6A0, 0xA700}, {0x16800, 0x16A40}}},
        {Script::BassaVah, {{0x16AD0, 0x16B00}}},
        {Script::Batak, {{0x1BC0, 0x1C00}}},
        {Script::Bengali, {{0x0980, 0x0A01}, {0x11DF0, 0x11EE0}}},
        {Script::Bhaiksuki, {{0x11C00, 0x11C70}}},
        {Script::Brahmi, {{0x11000, 0x11080}}},
        {Script::Buginese, {{0x1A00, 0x1A20}}},
        {Script::Buhid, {{0x1740, 0x1760}}},
        {Script::Chakma, {{0x11100, 0x11150}}},
        {Script::Cham, {{0xAA00, 0xAA60}}},
        {Script::Coptic, {{0x03E2, 0x03F0}, {0x2C80, 0x2D00}}},
        {Script::Devanagari, {
            {0x0900, 0x0953}, {0x0955, 0x0964}, {0x0966, 0x0980}, {0x1CD0, 0x1CD3},
            {0x1CD4, 0x1CE1}, {0x1CE2, 0x1CE9}, {0x1CED, 0x1CEE}, {0x1CF4, 0x1CF5},
            {0x1CF8, 0x1CFA}, {0xA8E0, 0xA900}, {0x11B00, 0x11B60},
        }},
        {Script::DivesAkuru, {{0x11900, 0x119A0}}},
        {Script::Dogra, {{0x11800, 0x118A0}}},
        {Script::Duployan, {{0x1BC00, 0x1BCA0}}},
        {Script::EgyptianHieroglyphs, {{0x13000, 0x14400}}},
        {Script::Ethiopic, {{0x1200, 0x13A0}, {0x2D80, 0x2E00}, {0xAB01, 0xAB30}, {0x1E7E0, 0x1E800}}},
        {Script::Garay, {{0x10D40, 0x10E60}}},
        {Script::Glagolitic, {{0x2C00, 0x2C60}, {0x1E000, 0x1E030}}},
        {Script::Grantha, {{0x11300, 0x1133B}, {0x1133C, 0x11380}}},
        {Script::Gujarati, {{0x0A81, 0x0B01}}},
        {Script::GunjalaGondi, {{0x11D60, 0x11DB0}}},
        {Script::Gurmukhi, {{0x0A01, 0x0A81}}},
        {Script::GurungKhema, {{0x16100, 0x16800}}},
        {Script::Han, {
            {0x2E80, 0x2FF0}, {0x3005, 0x3006}, {0x3007, 0x3008}, {0x3021, 0x302E},
            {0x3038, 0x303C}, {0x3400, 0x4DC0}, {0x4E00, 0xA000}, {0xF900, 0xFB00},
            {0x16FE2, 0x16FE4}, {0x16FF0, 0x17000}, {0x20000, 0x3D000},
        }},
        {Script::Hangul, {
            {0x1100, 0x1200}, {0x302E, 0x3030}, {0x3131, 0x3190}, {0x3200, 0x3220},
            {0x3260, 0x327F}, {0xA960, 0xA980}, {0xAC00, 0xD800}, {0xFFA0, 0xFFE0},
        }},
        {Script::HanifiRohingya, {{0x10D00, 0x10D40}}},
        {Script::Hanunoo, {{0x1720, 0x1735}}},
        {Script::Hebrew, {{0x0591, 0x0600}, {0xFB1D, 0xFB50}}},
        {Script::Javanese, {{0xA980, 0xA9CF}, {0xA9D0, 0xA9E0}}},
        {Script::Kaithi, {{0x11080, 0x110D0}}},
        {Script::Kannada, {{0x0C80, 0x0D00}}},
        {Script::KatakanaOrHiragana, {
            {0x3041, 0x309B}, {0x309D, 0x30A0}, {0x30A1, 0x30FB}, {0x30FD, 0x3105},
            {0x31F0, 0x3200}, {0x32D0, 0x32FF}, {0x3300, 0x3358}, {0xFF66, 0xFF70},
            {0xFF71, 0xFF9E}, {0x1AFF0, 0x1B170}, {0x1F200, 0x1F201},
        }},
        {Script::Kawi, {{0x11F00, 0x11FB0}}},
        {Script::KayahLi, {{0xA900, 0xA92E}, {0xA92F, 0xA930}}},
        {Script::Kharoshthi, {{0x10A00, 0x10A60}}},
        {Script::KhitanSmallScript, {{0x16FE4, 0x16FF0}, {0x18B00, 0x18D00}}},
        {Script::Khmer, {{0x1780, 0x1800}, {0x19E0, 0x1A00}}},
        {Script::Khojki, {{0x11200, 0x11280}}},
        {Script::Khudawadi, {{0x112B0, 0x11300}}},
        {Script::Lao, {{0x0E81, 0x0F00}}},
        {Script::Lepcha, {{0x1C00, 0x1C50}}},
        {Script::Limbu, {{0x1900, 0x1950}}},
        {Script::Mahajani, {{0x11150, 0x11180}}},
        {Script::Makasar, {{0x11EE0, 0x11F00}}},
        {Script::Malayalam, {{0x0D00, 0x0D81}}},
        {Script::Mandaic, {{0x0840, 0x0860}}},
        {Script::Manichaean, {{0x10AC0, 0x10B00}}},
        {Script::Marchen, {{0x11C70, 0x11D00}}},
        {Script::MasaramGondi, {{0x11D00, 0x11D60}}},
        {Script::MeeteiMayek, {{0xAAE0, 0xAB01}, {0xABC0, 0xAC00}}},
        {Script::MendeKikakui, {{0x1E800, 0x1E900}}},
        {Script::Miao, {{0x16F00, 0x16FE0}}},
        {Script::Modi, {{0x11600, 0x11660}}},
        {Script::Mongolian, {{0x1800, 0x1802}, {0x1804, 0x1805}, {0x1806, 0x18B0}, {0x11660, 0x11680}}},
        {Script::Myanmar, {{0x1000, 0x10A0}, {0xA9E0, 0xAA00}, {0xAA60, 0xAA80}, {0x116D0, 0x11700}}},
        {Script::NagMundari, {{0x1E4D0, 0x1E5D0}}},
        {Script::Nandinagari, {{0x119A0, 0x11A00}}},
        {Script::Newa, {{0x11400, 0x11480}}},
        {Script::Nko, {{0x07C0, 0x0800}}},
        {Script::NyiakengPuachueHmong, {{0x1E100, 0x1E290}}},
        {Script::OlOnal, {{0x1E5D0, 0x1E6C0}}},
        {Script::OldPermic, {{0x10350, 0x10380}}},
        {Script::OldUyghur, {{0x10F70, 0x10FB0}}},
        {Script::Oriya, {{0x0B01, 0x0B82}}},
        {Script::PahawhHmong, {{0x16B00, 0x16D40}}},
        {Script::Rejang, {{0xA930, 0xA960}}},
        {Script::Samaritan, {{0x0800, 0x0840}}},
        {Script::Saurashtra, {{0xA880, 0xA8E0}}},
        {Script::Sharada, {{0x11180, 0x111E1}, {0x11B60, 0x11BC0}}},
        {Script::Siddham, {{0x11580, 0x11600}}},
        {Script::SignWriting, {{0x1D800, 0x1DB00}}},
        {Script::Sinhala, {{0x0D81, 0x0E01}, {0x111E1, 0x11200}}},
        {Script::Sogdian, {{0x10F30, 0x10F70}}},
        {Script::Soyombo, {{0x11A50, 0x11AB0}}},
        {Script::Sundanese, {{0x1B80, 0x1BC0}, {0x1CC0, 0x1CD0}}},
        {Script::SylotiNagri, {{0xA800, 0xA830}}},
        {Script::Syriac, {{0x0700, 0x0750}, {0x0860, 0x0870}}},
        {Script::Tagalog, {{0x1700, 0x1720}}},
        {Script::Tagbanwa, {{0x1760, 0x1780}}},
        {Script::TaiTham, {{0x1A20, 0x1B00}}},
        {Script::TaiViet, {{0xAA80, 0xAAE0}}},
        {Script::TaiYo, {{0x1E6C0, 0x1E7E0}}},
        {Script::Takri, {{0x11680, 0x116D0}}},
        {Script::Tamil, {{0x0B82, 0x0C00}, {0x1133B, 0x1133C}, {0x11FC0, 0x12000}}},
        {Script::Telugu, {{0x0C00, 0x0C80}}},
        {Script::Thaana, {{0x0780, 0x07C0}}},
        {Script::Thai, {{0x0E01, 0x0E3F}, {0x0E40, 0x0E81}}},
        {Script::Tibetan, {{0x0F00, 0x0FD5}, {0x0FD9, 0x1000}}},
        {Script::Tifinagh, {{0x2D30, 0x2D80}}},
        {Script::Tirhuta, {{0x11480, 0x11580}}},
        {Script::Toto, {{0x1E290, 0x1E2C0}}},
        {Script::TuluTigalari, {{0x11380, 0x11400}}},
        {Script::Wancho, {{0x1E2C0, 0x1E4D0}}},
        {Script::Yezidi, {{0x10E80, 0x10EC2}}},
        {Script::ZanabazarSquare, {{0x11A00, 0x11A50}}},
    };

    struct Run { char32_t first, end; Script script; };
    std::array<Run, 181> runs{};
    std::size_t count = 0;
    for (const ScriptGroup& group : groups) {
        for (Interval interval : group.intervals) {
            runs[count++] = {interval.first, interval.end, group.script};
        }
    }
    std::ranges::sort(runs, {}, &Run::first);

    // Gaps between runs belong to Script::None.
    std::array<ScriptRange, script_range_count> ranges{};
    std::size_t written = 0;
    char32_t end = 0;
    for (const Run& run : runs) {
        if (run.first < end || run.first >= run.end) throw "Invalid script range";
        if (end < run.first) ranges[written++] = {end, Script::None};
        ranges[written++] = {run.first, run.script};
        end = run.end;
    }
    ranges[written++] = {end, Script::None};
    if (written != ranges.size()) throw "Unexpected number of script boundaries";
    return ranges;
}

inline constexpr std::array<ScriptRange, script_range_count> script_ranges = build_script_ranges();
