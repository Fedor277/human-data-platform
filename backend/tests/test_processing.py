from app.services.processing import extract_content


def test_extract_plain_text():
    result = extract_content(b"hello human data", "text/plain")
    assert result.text == "hello human data"
    assert result.method == "text"
    assert result.confidence == 1.0
