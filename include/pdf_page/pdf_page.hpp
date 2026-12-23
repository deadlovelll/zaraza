#pragma once

#include <memory>
#include <string>
#include <vector>

#include "fpdf_text.h"
#include "fpdfview.h"
#include "pdf_closer/pdf_closer.hpp"
#include "pdf_word/pdf_word.hpp"
#include "source_span/source_span.hpp"

class PdfPage {
public:
    PdfPage(FPDF_DOCUMENT document, int index);
    const std::string& text() const { return utf8_text; }
    void redact(const std::vector<SourceSpan>& spans);
private:
    FPDF_DOCUMENT document;
    std::unique_ptr<fpdf_page_t__, PdfCloser> page;
    std::unique_ptr<fpdf_textpage_t__, PdfCloser> text_page;
    std::string utf8_text;
    std::vector<int> char_of_byte;

    PdfWord make_word(const SourceSpan& span);
    bool overlaps_words(FPDF_PAGEOBJECT object, const std::vector<PdfWord>& words);
    void draw_text(const PdfWord& word);
};
