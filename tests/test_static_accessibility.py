from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_static_shell_has_bounded_no_script_fallback() -> None:
    html = (ROOT / "apps" / "web" / "index.html").read_text()

    assert "<noscript>" in html
    assert "JavaScript is required for the payment workbench" in html
    assert 'href="/api/health"' in html


def test_motion_and_coarse_pointer_overrides_are_effective() -> None:
    css = (ROOT / "apps" / "web" / "src" / "styles.css").read_text()
    reduced_motion = css.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    coarse_pointer = css.split("@media (pointer: coarse)", 1)[1].split(
        "@media (prefers-reduced-motion: reduce)", 1
    )[0]

    assert "transition-duration: 0.01ms !important" in reduced_motion
    assert "animation-duration: 0.01ms !important" in reduced_motion
    for selector in (".role-control select", "input", "select", "textarea"):
        assert selector in coarse_pointer
