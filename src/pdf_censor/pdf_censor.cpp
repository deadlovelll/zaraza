#include "pdf_censor/pdf_censor.hpp"
#include "pdf_document/pdf_document.hpp"

std::size_t PdfCensor::censor(ProfaneFinder& finder, const std::filesystem::path& path, tf::Executor* executor) {
    PdfDocument document(path);
    bool changed = false;
    int count = document.page_count();
    for (int i = 0; i < count; ++i) {
        PdfPage page = document.load_page(i);
        std::vector<SourceSpan> spans = finder.find_spans(page.text(), executor);
        if (spans.empty()) continue;
        page.redact(spans);
        changed = true;
    }
    return changed ? document.save(path) : static_cast<std::size_t>(std::filesystem::file_size(path));
}
