from app.ingest import chunk_pages


def test_chunks_stay_inside_their_page():
    chunks = chunk_pages(["a" * 2000, "b" * 500])
    for page, text in chunks:
        assert set(text) == ({"a"} if page == 1 else {"b"})


def test_neighbouring_chunks_overlap():
    text = "".join(str(i % 10) for i in range(2000))
    chunks = chunk_pages([text])
    assert chunks[0][1][-150:] == chunks[1][1][:150]


def test_empty_page_keeps_numbering():
    assert chunk_pages(["", "hello"]) == [(2, "hello")]