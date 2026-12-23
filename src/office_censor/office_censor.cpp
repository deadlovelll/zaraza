#include "office_censor/office_censor.hpp"

#include <algorithm>
#include <sstream>
#include <stdexcept>
#include <utility>

#include "office_archive/office_archive.hpp"
#include "office_text/office_text.hpp"
#include "simdutf.h"

std::vector<std::string> OfficeCensor::text_parts(OfficeArchive& archive) {
    std::string xml;
    if (!archive.read("[Content_Types].xml", xml)) {
        throw std::invalid_argument("censor_file: only DOCX, XLSX and PPTX archives are supported");
    }
    pugi::xml_document manifest;
    if (!manifest.load_buffer_inplace(xml.data(), xml.size())) {
        throw std::invalid_argument("censor_file: broken or unsupported ZIP archive");
    }
    std::vector<std::string> parts;
    for (pugi::xml_node part : manifest.document_element().children("Override")) {
        std::string_view type = part.attribute("ContentType").value();
        std::string_view name = part.attribute("PartName").value();
        if (!name.starts_with('/')) continue;
        for (std::string_view suffix : text_types) {
            if (type.ends_with(suffix)) {
                parts.emplace_back(name.substr(1));
                break;
            }
        }
    }
    return parts;
}

bool OfficeCensor::load(OfficeArchive& archive, const std::string& name, OfficeText& part) {
    if (!archive.read(name, part.xml)) return false;
    if (part.xml.find(":t>") == part.xml.npos && part.xml.find(":t ") == part.xml.npos
        && part.xml.find("<t>") == part.xml.npos && part.xml.find("<t ") == part.xml.npos) return false;

    // Preserve whitespace-only runs, attributes, comments and original line endings.
    constexpr unsigned flags = (pugi::parse_full | pugi::parse_ws_pcdata) & ~pugi::parse_eol & ~pugi::parse_wconv_attribute;
    if (!part.document.load_buffer_inplace(part.xml.data(), part.xml.size(), flags, pugi::encoding_utf8)) {
        throw std::invalid_argument("censor_file: broken XML in the archive");
    }
    collect(part);
    return true;
}

void OfficeCensor::collect(OfficeText& part) {
    // Visit each element on entry and close paragraphs and spreadsheet cells on exit.
    pugi::xml_node node = part.document.first_child();
    while (node) {
        if (node.type() == pugi::node_element) {
            std::string_view name = local_name(node.name());
            if (name == "t") {
                std::size_t start = part.text.size();
                part.text += node.text().get();
                part.segments.push_back({node, start, part.text.size()});
            } else if (name == "tab" || name == "br" || name == "cr") {
                part.text += ' ';
            } else if (node.first_child()) {
                node = node.first_child();
                continue;
            }
        }
        for (;;) {
            if (node.type() == pugi::node_element) {
                std::string_view name = local_name(node.name());
                if (name == "p" || name == "si" || name == "is") part.text += '\n';
            }
            if (node.next_sibling() || node.parent() == part.document) break;
            node = node.parent();
        }
        node = node.next_sibling();
    }
}

std::string OfficeCensor::hide(OfficeText& part, const std::vector<SourceSpan>& spans) {
    std::size_t next = 0, remaining = spans.empty() ? 0 : spans.front().stars;
    for (const TextSegment& segment : part.segments) {
        if (next == spans.size()) break;
        if (spans[next].start >= segment.end) continue;
        std::size_t copied = segment.start;
        std::string result;
        while (next < spans.size() && spans[next].start < segment.end) {
            const SourceSpan& span = spans[next];
            std::size_t from = std::max(span.start, segment.start);
            std::size_t to = std::min(span.end, segment.end);
            if (from < to) {
                // A match can cross several formatting runs. The last run gets all remaining stars.
                std::size_t stars = to == span.end ? remaining
                    : std::min(remaining, simdutf::count_utf8(part.text.data() + from, to - from));
                result.append(part.text, copied, from - copied);
                result.append(stars, '*');
                remaining -= stars;
                copied = to;
            }
            if (span.end > segment.end) break;
            if (++next < spans.size()) remaining = spans[next].stars;
        }
        if (copied == segment.start) continue;
        result.append(part.text, copied, segment.end - copied);
        segment.node.text().set(result.c_str());
    }
    std::ostringstream saved;
    part.document.save(saved, "", pugi::format_raw | pugi::format_no_declaration, pugi::encoding_utf8);
    return std::move(saved).str();
}
