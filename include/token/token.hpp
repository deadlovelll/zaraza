#pragma once

#include <cstddef>
#include <cstdint>

struct Token {
    std::size_t start;
    std::size_t end;
    char separator;
    // An ambiguous word out of context: 1 stays visible when it looks like a name (Moby Dick); 2 also needs other
    // profanity on its line
    std::uint8_t doubt = 0;
};
