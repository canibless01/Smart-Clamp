# SmartClamp pitch screenshots - 5 December 2026

- **SmartClamp-Pitch-Screenshots.pdf**: landscape 16:9 pages, ready to import into a presentation.
- **SmartClamp-Presentation-Slides.zip**: the same pages as 1920x1080 PNGs for PowerPoint, Keynote or Canva.
- **screenshots/** and **captures.json**: original actual browser captures and source metadata.

These screenshots come from the functioning isolated `/demo` walkthrough. The sample-data and no-real-hardware/payment disclosure remains on every slide. Cropped regions preserve the actual rendered UI; no generated UI or fabricated production account is used. The power feedback shown is explicitly injected QA feedback, not a signed hardware receipt. Tariffs and balances in this walkthrough are illustrative, not approved launch prices or actual customer transactions.

This is a screenshot pack, not a completed investment deck or evidence of physical production qualification. Production hardware adapters, commissioning and external provider acceptance remain separate work.

Rebuild: run `tools/capture_pitch_screenshots.mjs` against the current local frontend, then `python3 tools/build_pitch_pdf.py`. The document build uses ReportLab, Pillow and PyMuPDF installed in the tooling environment; they are not application dependencies.
