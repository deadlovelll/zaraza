#pragma once

#include <string>
#include <string_view>
#include <vector>

#include "source_span/source_span.hpp"

class OfficeArchive;
struct OfficeText;

class OfficeCensor {
public:
    std::vector<std::string> text_parts(OfficeArchive& archive);
    bool load(OfficeArchive& archive, const std::string& name, OfficeText& part);
    std::string hide(OfficeText& part, const std::vector<SourceSpan>& spans);
private:
    static constexpr std::string_view text_types[] = {
        ".main+xml", ".header+xml", ".footer+xml", ".footnotes+xml", ".endnotes+xml",
        ".comments+xml", ".sharedStrings+xml", ".worksheet+xml", ".slide+xml", ".notesSlide+xml"
    };
    std::string_view local_name(std::string_view name) {
        return name.substr(name.find(':') + 1);
    }
    void collect(OfficeText& part);
};
