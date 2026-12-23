#include "pdf_page/pdf_page.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

#include <utf8proc.h>

#include "epdf_edit.h"
#include "fpdf_edit.h"

PdfPage::PdfPage(FPDF_DOCUMENT document, int index) : document(document), page(FPDF_LoadPage(document, index)) {
    if (!page) throw std::invalid_argument("censor_file: a PDF page could not be loaded");
    text_page.reset(FPDFText_LoadPage(page.get()));
    int count = FPDFText_CountChars(text_page.get());
    for (int i = 0; i < count; ++i) {
        utf8proc_uint8_t bytes[4];
        std::size_t length = utf8proc_encode_char(FPDFText_GetUnicode(text_page.get(), i), bytes);
        utf8_text.append(reinterpret_cast<const char*>(bytes), length);
        char_of_byte.insert(char_of_byte.end(), length, i);
    }
}

PdfWord PdfPage::make_word(const SourceSpan& span) {
    PdfWord word{};
    word.stars = span.stars;
    const int first = char_of_byte[span.start], last = char_of_byte[span.end - 1];
    FPDF_TEXTPAGE text = text_page.get();
    bool positioned = false;
    for (int i = first; i <= last; ++i) {
        // Generated characters and missing boxes must not extend the word to the page origin.
        double left, right, bottom, top;
        if (FPDFText_IsGenerated(text, i) == 1 || !FPDFText_GetCharBox(text, i, &left, &right, &bottom, &top)) continue;
        word.box.left = positioned ? std::min(word.box.left, float(left)) : float(left);
        word.box.right = positioned ? std::max(word.box.right, float(right)) : float(right);
        word.box.bottom = positioned ? std::min(word.box.bottom, float(bottom)) : float(bottom);
        word.box.top = positioned ? std::max(word.box.top, float(top)) : float(top);
        positioned = true;
    }
    if (!positioned) throw std::runtime_error("censor_file: a matched word has no position on the PDF page");
    FPDFText_GetCharOrigin(text, first, &word.x, &word.y);
    FPDFText_GetMatrix(text, first, &word.matrix);
    word.font_size = static_cast<float>(FPDFText_GetFontSize(text, first));
    if (!FPDFText_GetFillColor(text, first, &word.red, &word.green, &word.blue, &word.alpha)) {
        word.red = word.green = word.blue = 0;
        word.alpha = 255;
    }
    return word;
}

bool PdfPage::overlaps_words(FPDF_PAGEOBJECT object, const std::vector<PdfWord>& words) {
    int type = FPDFPageObj_GetType(object);
    if (type != FPDF_PAGEOBJ_PATH && type != FPDF_PAGEOBJ_IMAGE && type != FPDF_PAGEOBJ_SHADING) return false;
    float left, bottom, right, top;
    if (!FPDFPageObj_GetBounds(object, &left, &bottom, &right, &top)) return false;
    for (const PdfWord& word : words) {
        if (left < word.box.right && right > word.box.left && bottom < word.box.top && top > word.box.bottom) return true;
    }
    return false;
}

void PdfPage::redact(const std::vector<SourceSpan>& spans) {
    std::vector<PdfWord> words;
    words.reserve(spans.size());
    for (const SourceSpan& span : spans) words.push_back(make_word(span));

    // EmbedPDF can erase the background under a word. Restore those objects at their original indices.
    struct Background { FPDF_PAGEOBJECT object; std::size_t index; };
    std::vector<Background> detached;
    FPDF_PAGE target = page.get();
    int count = FPDFPage_CountObjects(target);
    for (int i = 0; i < count; ++i) {
        FPDF_PAGEOBJECT object = FPDFPage_GetObject(target, i);
        if (overlaps_words(object, words)) detached.push_back({object, static_cast<std::size_t>(i)});
    }
    for (const Background& entry : detached) FPDFPage_RemoveObject(target, entry.object);
    bool redacted = false;
    for (const PdfWord& word : words) {
        if (EPDFText_RedactInRect(target, &word.box, true, false)) redacted = true;
    }
    for (const Background& entry : detached) FPDFPage_InsertObjectAtIndex(target, entry.object, entry.index);
    if (!redacted) throw std::runtime_error("censor_file: the text could not be removed from a PDF page");

    for (const PdfWord& word : words) draw_text(word);
    if (!FPDFPage_GenerateContent(target)) throw std::runtime_error("censor_file: a censored PDF page could not be written");
}

void PdfPage::draw_text(const PdfWord& word) {
    const FS_MATRIX& matrix = word.matrix;
    double unit_squared = matrix.a * matrix.a + matrix.b * matrix.b;
    if (unit_squared == 0) return;

    // The source font may have no star glyph.
    std::vector<FPDF_WCHAR> stars(word.stars, '*');
    stars.push_back(0);
    FPDF_PAGEOBJECT object = FPDFPageObj_NewTextObj(document, "Helvetica", word.font_size);
    FPDFText_SetText(object, stars.data());
    FPDFPageObj_SetFillColor(object, word.red, word.green, word.blue, word.alpha);

    // Project the word box onto the text baseline before fitting proportional glyphs.
    float left = 0, bottom = 0, right = 0, top = 0;
    FPDFPageObj_GetBounds(object, &left, &bottom, &right, &top);
    double width = word.box.right - word.box.left, height = word.box.top - word.box.bottom;
    double length = (std::abs(matrix.a) * width + std::abs(matrix.b) * height) / unit_squared;
    double scale = right > left ? length / (right - left) : 1.0;
    FPDFPageObj_Transform(object, scale * matrix.a, scale * matrix.b, matrix.c, matrix.d, word.x, word.y);
    FPDFPage_InsertObject(page.get(), object);
}
