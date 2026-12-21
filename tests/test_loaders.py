import pytest

from ragdoc.loaders import load_docx, load_image, load_markdown, load_pdf, ocr_available


def test_docx_sections_and_table_rows(docs_dir):
    sections = load_docx(docs_dir / "02_CVC_maintenance_CTA.docx")
    titles = [s.title for s in sections]
    assert "2. Filtres" in titles
    table = next(s for s in sections if s.title == "3. Calendrier de maintenance")
    # chaque ligne de tableau garde le nom de ses colonnes
    assert "Fréquence : Semestrielle (avril, octobre)" in table.text
    assert all(s.doc_title.startswith("Maintenance préventive") for s in sections)


def test_docx_bullets_and_numbered_steps(docs_dir):
    sections = load_docx(docs_dir / "01_CVC_redemarrage_chaudiere.docx")
    before = next(s for s in sections if s.title == "2. Avant de redémarrer")
    assert before.text.startswith("- Vérifier sur le manomètre")
    steps = next(s for s in sections if s.title == "3. Redémarrage")
    assert "1. Appuyer sur le bouton RESET" in steps.text


def test_pdf_paragraphs_pages_and_tables(docs_dir):
    sections = load_pdf(docs_dir / "03_GTB_guide_alarmes.pdf")
    by_title = {s.title: s for s in sections}
    assert by_title["4. Salle serveur"].page == 2
    # les lignes retournées à la ligne par le PDF sont recollées en phrases complètes
    assert "supérieure à 30 °C, déclenchement du système" in by_title["2. Niveaux d'alarme"].text
    # une ligne de tableau est reconstruite avec ses colonnes
    assert "Seuil critique : inférieure à 1,0 bar" in by_title["5. Tableau des seuils"].text
    # le pied de page n'est pas indexé
    assert not any("DOCUMENT FICTIF" in s.text for s in sections)


def test_markdown_sections(docs_dir):
    sections = load_markdown(docs_dir / "wiki_astreinte.md")
    assert {s.title for s in sections} == {"Principe", "Escalade", "Après une intervention d'astreinte"}
    assert sections[0].doc_title == "Organisation de l'astreinte technique"


@pytest.mark.skipif(not ocr_available(), reason="Tesseract (avec les données françaises) non installé")
def test_image_ocr_reads_the_plate(docs_dir):
    (section,) = load_image(docs_dir / "10_photo_plaque_pompe_P3.png")
    assert section.kind == "image"
    assert "12 m3/h" in section.text and "400 V" in section.text
