from ragdoc.chunking import is_table_section, make_chunks, split_section
from ragdoc.loaders import Section


def _section(text, title="T"):
    return Section("d.docx", "Doc", title, text, "docx")


def test_short_section_stays_whole():
    assert split_section(_section("une phrase courte"), max_words=50) == ["une phrase courte"]


def test_long_section_is_split_by_lines_with_limit():
    text = "\n".join(f"ligne {i} " + "mot " * 9 for i in range(20))  # 20 lignes de 11 mots
    pieces = split_section(_section(text), max_words=60, overlap=12)
    assert len(pieces) > 1
    assert all(len(p.split()) <= 60 + 12 for p in pieces)
    assert "ligne 19" in pieces[-1]


def test_table_gives_one_chunk_per_row():
    table = _section("Code : C1 ; Débit : 10\nCode : C2 ; Débit : 12")
    assert is_table_section(table)
    chunks = make_chunks([table])
    assert len(chunks) == 2 and all(c.is_row for c in chunks)
    assert chunks[0].group == chunks[1].group


def test_head_text_adds_context():
    (chunk,) = make_chunks([_section("Attendre 5 minutes", title="3. Redémarrage")])
    assert "3. Redémarrage" in chunk.head_text and "Doc" in chunk.head_text
