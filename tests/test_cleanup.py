"""Unit tests for the cleanup_temp_files() utility."""

from pathlib import Path


def cleanup_temp_files(directory: Path | None = None):
    """Replicate app.py cleanup_temp_files() but in a given directory."""
    target = directory or Path(".")
    try:
        temp_files = target.glob("temp_*.pdf")
        for file in temp_files:
            if file.exists():
                file.unlink()
    except Exception:
        pass


class TestCleanupTempFiles:
    """Tests for cleanup_temp_files()."""

    def test_removes_temp_pdfs(self, tmp_workdir):
        (tmp_workdir / "temp_abc.pdf").write_text("dummy")
        (tmp_workdir / "temp_xyz.pdf").write_text("dummy")
        cleanup_temp_files(tmp_workdir)
        remaining = list(tmp_workdir.glob("temp_*.pdf"))
        assert remaining == []

    def test_leaves_non_temp_files(self, tmp_workdir):
        (tmp_workdir / "report.pdf").write_text("keep me")
        (tmp_workdir / "temp_old.pdf").write_text("delete me")
        cleanup_temp_files(tmp_workdir)
        assert (tmp_workdir / "report.pdf").exists()
        assert not (tmp_workdir / "temp_old.pdf").exists()

    def test_no_error_when_no_temp_files(self, tmp_workdir):
        cleanup_temp_files(tmp_workdir)  # should not raise

    def test_leaves_non_pdf_temp_files(self, tmp_workdir):
        (tmp_workdir / "temp_data.csv").write_text("keep me")
        cleanup_temp_files(tmp_workdir)
        assert (tmp_workdir / "temp_data.csv").exists()

    def test_handles_nested_temp_files_not_matched(self, tmp_workdir):
        subdir = tmp_workdir / "subdir"
        subdir.mkdir()
        (subdir / "temp_nested.pdf").write_text("nested")
        cleanup_temp_files(tmp_workdir)
        # glob("temp_*.pdf") does NOT recurse
        assert (subdir / "temp_nested.pdf").exists()
