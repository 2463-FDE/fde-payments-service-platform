from payments_platform.shared.text import escape_display_text, normalize_untrusted_text


def test_untrusted_text_removes_controls_and_escapes_markup() -> None:
    raw = "<img src=x onerror=alert(1)>\x00"
    assert normalize_untrusted_text(raw) == "<img src=x onerror=alert(1)>"
    assert escape_display_text(raw) == "&lt;img src=x onerror=alert(1)&gt;"
