import pytest

from scripts import build_figures_gallery


def _write_gallery_inputs(root):
    """Create placeholder bytes only inside the isolated gallery test folder."""
    # WHY: use simple test bytes to verify embedding without requiring real datasets.
    figures = root / "reports" / "figures"
    figures.mkdir(parents=True)
    for _, filename in build_figures_gallery.FIGURES:
        (figures / filename).write_bytes(b"png")
    notes = "\n".join(
        f"## {title}: Finding\n\nData-derived note."
        for title, _ in build_figures_gallery.FIGURES
    )
    (root / "reports" / "visualization_notes.md").write_text(notes, encoding="utf-8")


def test_gallery_embeds_six_images_and_notes(tmp_path, monkeypatch):
    """Check that the offline gallery includes every image and its finding."""
    # WHY: missing or mismatched cards should not pass as a complete gallery.
    _write_gallery_inputs(tmp_path)
    monkeypatch.setattr(build_figures_gallery, "PROJECT_ROOT", tmp_path)

    output = build_figures_gallery.main()
    html = output.read_text(encoding="utf-8")

    assert html.count("<img ") == 6
    assert html.count("data:image/png;base64,cG5n") == 6
    assert html.count("Data-derived note.") == 6


def test_gallery_rejects_missing_figure(tmp_path, monkeypatch):
    """Ensure the gallery does not publish a partial set of figures."""
    # WHY: incomplete output must fail explicitly instead of showing placeholders.
    _write_gallery_inputs(tmp_path)
    monkeypatch.setattr(build_figures_gallery, "PROJECT_ROOT", tmp_path)
    (tmp_path / "reports" / "figures" / build_figures_gallery.FIGURES[-1][1]).unlink()

    with pytest.raises(FileNotFoundError, match="Required figure"):
        build_figures_gallery.main()
