#include "unicode_actions.hpp"
#include "unicode_normalizer/actions.hpp"

#include <array>
#include <fstream>
#include <map>
#include <stdexcept>
#include <vector>

namespace normalization {

class TableBuilder {
    using Page = std::array<std::uint16_t, page_size>;
    UnicodeActions rules;
    std::map<std::string, std::uint16_t> literals;
    std::vector<std::uint8_t> bytes;
    std::map<Page, unsigned> ids;
    std::vector<Page> pages;

    std::uint16_t action(char32_t cp) {
        if (cp < 128) return Copy; // ASCII is handled in blocks.
        if (cp >= 0xD800 && cp <= 0xDFFF) return Invalid;
        if (cp >= 0x1F1E6 && cp <= 0x1F1FF) return Flag;
        CharKind kind = rules.classifier.classify(cp);
        if (kind == CharKind::Mark) return Mark;
        std::string output = rules.replacement(cp, kind);
        if (output.empty()) return Drop;
        if (output == rules.encode(cp)) return Copy;
        if (output.size() == 1 && output.front() > 0) return output.front();
        if (!literals.contains(output)) {
            if (bytes.size() + Literal >= Drop || output.size() > UINT8_MAX)
                throw std::length_error("Unicode literal exceeds action range");
            literals[output] = bytes.size() + Literal;
            bytes.push_back(output.size());
            bytes.insert(bytes.end(), output.begin(), output.end());
        }
        return literals[output];
    }

    unsigned add(const Page& page) {
        if (!ids.contains(page)) {
            if (pages.size() > UINT8_MAX) throw std::length_error("Too many Unicode pages");
            ids[page] = pages.size();
            pages.push_back(page);
        }
        return ids[page];
    }

    template<class Row>
    void write(std::ostream& out, const Row& row) {
        out << "{\n";
        std::size_t column = 0;
        for (unsigned value : row) {
            out << value << ',';
            if (++column % 64 == 0) out << '\n';
        }
        out << "}";
    }

public:
    void generate(std::ostream& out) {
        std::array<unsigned, page_count> index[2]{};
        for (char32_t start = 0; start < 0x110000; start += page_size) {
            Page page{};
            for (char32_t cp = start; cp < start + page_size; ++cp) {
                page[cp - start] = action(cp);
                if (rules.accents.is_separate_letter_base(cp)) page[cp - start] |= Base;
            }
            index[0][start / page_size] = add(page);
            for (const UnicodeActions::Override& rule : UnicodeActions::overrides) {
                if (rule.input / page_size == start / page_size)
                    page[rule.input - start] = rule.input == rule.output ? Copy : rule.output;
            }
            index[1][start / page_size] = add(page);
        }
        out << "#pragma once\n#include \"unicode_normalizer/actions.hpp\"\nnamespace normalization {\n"
            << "inline constexpr std::uint8_t index[2][page_count] = {\n";
        write(out, index[0]);
        out << ",\n";
        write(out, index[1]);
        out << "};\ninline constexpr std::uint16_t pages[][page_size] = {\n";
        for (const Page& page : pages) { write(out, page); out << ",\n"; }
        out << "};\ninline constexpr std::uint8_t bytes[] = ";
        write(out, bytes);
        out << ";\n}\n";
    }
};

} // namespace normalization

int main(int argc, char** argv) {
    if (argc != 2) return 1;
    std::ofstream out(argv[1]);
    out.exceptions(std::ios::badbit | std::ios::failbit);
    normalization::TableBuilder().generate(out);
    out.close();
}
