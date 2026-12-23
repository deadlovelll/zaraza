#pragma once

#include <array>
#include <cstdint>

enum class Script : std::uint8_t;

// é -> e, ё -> е, f + U+0336 -> nothing. Keeps й, ў, ї: there the mark makes a separate letter
class DiacriticsStripper {
public:
    // Writes up to 4 code points into `stripped`, returns how many
    int strip(char32_t code_point, char32_t* stripped);
    bool is_diacritic_mark(char32_t code_point);
    bool is_same_script(char32_t letter, char32_t mark);
    char32_t compose_separate_letter(char32_t letter, char32_t mark);
    bool is_separate_letter_base(char32_t code_point);
private:
    using ScriptTable = std::array<Script, 0x10000>;

    static const ScriptTable script_table;

    ScriptTable build_script_table();
    bool is_separate_letter(char32_t code_point);
    Script script_of(char32_t code_point);
};
