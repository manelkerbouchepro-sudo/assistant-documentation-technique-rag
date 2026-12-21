import pytest

from ragdoc import build_index
from ragdoc.index import BM25
from ragdoc.loaders import ocr_available
from ragdoc.textutils import tokens


def test_tokens_ignore_accents_case_stopwords_and_plurals():
    assert tokens("Les Chaudières du site") == ["chaudiere", "site"]


def test_bm25_prefers_the_passage_with_the_rare_word():
    docs = [tokens("pompe pompe pompe circuit"), tokens("filtre F7 circuit"), tokens("circuit chauffage")]
    scores = BM25(docs).scores(tokens("filtre circuit"))
    assert scores.index(max(scores)) == 1


def test_known_question_returns_the_right_section(index):
    top = index.search("Quelle est la pression normale du circuit de chauffage avant de redémarrer la chaudière ?").hits[0]
    assert top.chunk.doc == "01_CVC_redemarrage_chaudiere.docx" and top.chunk.section == "2. Avant de redémarrer"


def test_table_row_is_found_directly(index):
    top = index.search("Quel est le débit de la pompe P4 ?").hits[0]
    assert top.chunk.is_row and "Débit 6 m3/h" in top.chunk.text


@pytest.mark.skipif(not ocr_available(), reason="Tesseract (avec les données françaises) non installé")
def test_photo_is_searchable_through_ocr(index):
    top = index.search("Quelle est la tension de la pompe P3 ?").hits[0]
    assert top.chunk.kind == "image"


def test_business_lexicon_bridges_vocabulary(docs_dir):
    question = "Il fait trop chaud dans le local informatique"
    with_lexicon = build_index(docs_dir, use_synonyms=True).search(question).hits[0].chunk
    assert with_lexicon.doc == "03_GTB_guide_alarmes.pdf" and with_lexicon.section == "4. Salle serveur"


def test_out_of_corpus_question_has_low_confidence(index):
    assert index.search("Quel est le menu de la cantine cette semaine ?").confidence < 0.25
    assert index.search("Quelle est la pression normale du circuit de chauffage ?").confidence > 0.5
