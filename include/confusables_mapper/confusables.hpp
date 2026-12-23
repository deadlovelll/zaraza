#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <string_view>

struct Confusable {
    char32_t code_point;
    char latin;
};

inline constexpr std::size_t confusable_count = 484;

consteval std::array<Confusable, confusable_count> build_confusables() {
    struct LetterGroup {
        char latin;
        std::u32string_view lookalikes;
    };

    // Source: https://www.unicode.org/Public/18.0.0/security/confusables.txt
    // We map these lookalikes to 'i' instead of 'l':
    // U+0196, U+0399, U+0406, U+04C0, U+2C92, U+A7AE, U+10CA5, U+16EAA
    constexpr LetterGroup groups[] = {
        {'a', U"ɑΑαАаᎪᗅᴀꓮꭤ𐊠𖽀𝽚𝽪🅐🅰"},
        {'b', U"ƄʙΒВЬߕᏏᏴᑲᖯᗷᴃⲂꓐꕗꞴ𐊂𐊡𐌁𐌜𖺶🅑🅱"},
        {'c', U"СсငၚᏟᴄⲤⲥꓚ𐊢𐌂𐐕𐐽𐔛🅒🅲"},
        {'d', U"ԁᎠᏧᑯᗞᗪᴅꓒꓓ🅓🅳"},
        {'e', U"ΕЕеҽᎬᴇⴹꓰꗋꬲ𐊆𑢦𑢮𝽃𝾁🅔🅴"},
        {'f', U"ƒʄϜքߓᖴẝꓝꜰꞘꞙꬵ𐊇𐊥𐔥𑢢𑣂🅕🅵"},
        {'g', U"ƍɡɢʛԌցᏀᏳᶃꓖ𝼰🅖🅶"},
        {'h', U"ʜΗНҺһհႹᎻᏂᕼⲎꓧ𐋏🅗🅷"},
        {'i', U"ıƖɩɪΙιІіӀւᎥⲒⲓꙇꞮ𐲥𑣃𖺪🅘🅸"},
        {'j', U"ȷͿϳЈјյᎫᒍᴊꓙꞲ🅙🅹"},
        {'k', U"ΚКᏦᛕᴋⲔꓗ𐔘🅚🅺"},
        {'l', U"ǀʟӏוןاߊᏞᒪᛁᛐᴌⳐⵊⵏꓡꓲꕯꞁꟾ𐊊𐌉𐐛𐔎𐔦𐤦𐰾𑢣𑢲𑷚𖵣𖼖𖼨𝼄🅛🅻"},
        {'m', U"ΜϺМᎷᗰᛖᴍⲘꓟ𐊰𐌑𐰡🅜🅼"},
        {'n', U"ɴΝոռⲚꓠ𐔓𑪾🅝🅽"},
        {'o', U"ΟοσϭОоՕօסهھہەߋࡀଠഠဝჿᄋᆼዐᩅᲿᴏᴑⲞⲟⵔꓳꬽ𐊒𐊫𐌏𐐄𐐬𐓂𐓪𐔖𐤬𐰗𐴇𑄤𑢵𑣈𑣗𖫩🅞🅾"},
        {'p', U"þƿΡρϸРрᏢᑭᴘⲢⲣⳎⳏꓑ𐊕🅟🅿"},
        {'q', U"Ԛԛգզⵕꞯ🅠🆀"},
        {'r', U"ƦɌʀгᎡᏒᖇᴦⲅꓣꭆꭇꭈ𐒴𖨙𖼵𝼵🅡🆁"},
        {'s', U"ƽЅѕՏടႽჽᏕᏚᲽꓢꕶꜱ𐊖𐐠𐑈𑣁𖫖𖼺🅢🆂"},
        {'t', U"ΤТߠᎢᴛⲦㄒ丅ꓔꔋ𐊗𐊱𐌕𑢼𖼊🅣🆃"},
        {'u', U"ʋυՍսሀᑌᴜꓴꞟꭎꭒ𐓎𐓶𑢸𑣘𖽂🅤🆄"},
        {'v', U"νѴѵטᏙᐯᴠⴸꓦꛟ𐔝𐰟𑜆𑢠𑣀𖼈🅥🆅"},
        {'w', U"ɯшѡԜԝաᎳᏔᴡⲽꓪꟺ𑜊𑜎𑜏𝽽🅦🆆"},
        {'x', U"ΧХхᕁᕽᚷᝣᳵⲬⵝꓫꞳ𐊐𐊴𐌗𐔧𐰓𐲂𐳂🅧🆇"},
        {'y', U"ɣʏΥγУуҮүߌყᎩᎽᶌỿⲨⲩㄚ丫ꓬꭚ𐊲𐰠𑢤𑣄𑣜𖽃🅨🆈"},
        {'z', U"ΖჍᏃᴢⱫⱬⲌⲍⴭꓜꛉ𐔇𑢩𑪼🅩🆉"},
    };

    std::array<Confusable, confusable_count> result{};
    std::size_t count = 0;
    for (const LetterGroup& group : groups) {
        for (char32_t code_point : group.lookalikes) {
            result[count++] = {code_point, group.latin};
        }
    }
    if (count != result.size()) {
        throw "Unexpected number of confusable characters";
    }

    // Binary search above U+FFFF and lowercase fallbacks both rely on code point order.
    std::ranges::sort(result, {}, &Confusable::code_point);
    return result;
}

inline constexpr std::array<Confusable, confusable_count> confusables = build_confusables();
static_assert(std::ranges::adjacent_find(confusables, {}, &Confusable::code_point) == confusables.end(),
              "Duplicate confusable character");
