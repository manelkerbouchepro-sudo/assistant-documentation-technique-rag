"""Génère le corpus FICTIF de démonstration (docs_demo/).

Tous les documents décrivent un bâtiment imaginaire (« site Les Tilleuls »).
Les numéros de téléphone, sociétés et valeurs sont inventés : aucune donnée
réelle, aucune donnée d'un employeur.

Usage : python scripts/generate_corpus.py
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "docs_demo"
BANNER = "DOCUMENT FICTIF - généré pour une démonstration, aucune donnée réelle."

# --------------------------------------------------------------------------
# Outils Word
# --------------------------------------------------------------------------


def new_docx(title: str) -> Document:
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading(title, level=0)  # style « Title »
    p = doc.add_paragraph(BANNER)
    p.runs[0].italic = True
    return doc


def h(doc: Document, text: str) -> None:
    doc.add_heading(text, level=1)


def para(doc: Document, text: str) -> None:
    doc.add_paragraph(text)


def bullets(doc: Document, items: list[str]) -> None:
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def steps(doc: Document, items: list[str]) -> None:
    # Numérotation écrite à la main : elle reste présente quand on extrait le texte.
    for i, it in enumerate(items, 1):
        doc.add_paragraph(f"{i}. {it}")


def table(doc: Document, header: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    for i, c in enumerate(header):
        t.rows[0].cells[i].text = c
    for r in rows:
        cells = t.add_row().cells
        for i, c in enumerate(r):
            cells[i].text = c


def build_docx_files() -> None:
    # 01 -- redémarrage chaudière
    d = new_docx("Procédure : redémarrage d'une chaudière gaz après arrêt sur défaut")
    h(d, "1. Objet et périmètre")
    para(d, "Cette procédure décrit le redémarrage des chaudières gaz C1 et C2 de la chaufferie "
            "(niveau -1) après un arrêt sur défaut. Elle s'adresse aux techniciens de maintenance "
            "du site. Elle ne remplace pas l'intervention du mainteneur en cas de défaut de "
            "combustion ou d'odeur de gaz.")
    h(d, "2. Avant de redémarrer")
    bullets(d, [
        "Vérifier sur le manomètre que la pression du circuit de chauffage est comprise entre "
        "1,5 et 2,0 bar (mesure à froid).",
        "Si la pression est inférieure à 1,0 bar, ne pas redémarrer : appeler l'astreinte "
        "technique (poste 4012).",
        "Contrôler l'absence d'odeur de gaz. En cas d'odeur de gaz, appuyer sur le bouton rouge "
        "de coupure d'urgence situé à l'entrée de la chaufferie, évacuer la zone et appeler le 18 "
        "ou le 112.",
        "Relever le code défaut affiché sur le coffret de la chaudière et le noter dans la GMAO.",
    ])
    h(d, "3. Redémarrage")
    steps(d, [
        "Appuyer sur le bouton RESET du coffret de la chaudière concernée.",
        "Attendre la fin du cycle de préventilation, environ 2 minutes.",
        "Vérifier l'allumage du brûleur et la montée en température du circuit.",
        "En cas d'échec, attendre 5 minutes puis recommencer une seule fois. Il y a au maximum "
        "2 tentatives de réarmement au total.",
        "Après 2 échecs, ne plus insister et appeler l'astreinte technique.",
    ])
    h(d, "4. Après le redémarrage")
    para(d, "Surveiller la température de départ pendant 30 minutes. La consigne de départ du "
            "chauffage est de 70 °C en hiver. Consigner l'incident dans la GMAO sous 24 heures.")
    d.save(OUT / "01_CVC_redemarrage_chaudiere.docx")

    # 02 -- maintenance CTA
    d = new_docx("Maintenance préventive des centrales de traitement d'air (CTA)")
    h(d, "1. Équipements concernés")
    para(d, "La CTA-1 dessert les bureaux des étages 1 et 2. La CTA-2 dessert les étages 3 et 4. "
            "La CTA-3 dessert l'accueil et les salles de réunion du rez-de-chaussée.")
    h(d, "2. Filtres")
    para(d, "Chaque CTA est équipée de deux étages de filtration : un pré-filtre de classe G4 et "
            "un filtre fin de classe F7. Les pré-filtres G4 sont remplacés tous les 3 mois. Les "
            "filtres F7 sont remplacés tous les 6 mois, en avril et en octobre. Un filtre F7 doit "
            "aussi être remplacé dès que la perte de charge mesurée dépasse 250 Pa, même avant "
            "l'échéance.")
    h(d, "3. Calendrier de maintenance")
    table(d, ["Équipement", "Opération", "Fréquence", "Responsable"], [
        ["CTA-1, CTA-2, CTA-3", "Remplacement des pré-filtres G4", "Trimestrielle", "Technicien"],
        ["CTA-1, CTA-2, CTA-3", "Remplacement des filtres F7", "Semestrielle (avril, octobre)", "Technicien"],
        ["CTA-1, CTA-2, CTA-3", "Contrôle des courroies et des roulements", "Annuelle", "Mainteneur"],
        ["CTA-1, CTA-2, CTA-3", "Nettoyage du bac à condensats", "Annuelle (mai)", "Technicien"],
    ])
    h(d, "4. Après l'intervention")
    para(d, "Remettre à zéro le compteur d'encrassement dans la GTB et noter la référence des "
            "filtres posés dans la GMAO. La référence des filtres F7 en stock est F7-592-292.")
    d.save(OUT / "02_CVC_maintenance_CTA.docx")

    # 05 -- ascenseurs
    d = new_docx("Procédure : personne bloquée dans un ascenseur")
    h(d, "1. Principe")
    para(d, "Ne jamais forcer les portes palières ni les portes de la cabine. Le site compte deux "
            "ascenseurs, A1 et A2.")
    h(d, "2. Conduite à tenir")
    steps(d, [
        "Répondre à l'appel via l'interphone de la cabine et rassurer la personne.",
        "Noter l'heure de l'appel et le numéro de l'ascenseur (A1 ou A2).",
        "Appeler le mainteneur Ascenseurs Delta (société fictive), ligne 24 h sur 24 : "
        "09 00 00 00 21.",
        "En cas de malaise ou de personne vulnérable, appeler le 15 ou le 112 sans attendre.",
        "Rester en contact avec la personne jusqu'à l'arrivée du mainteneur.",
    ])
    h(d, "3. Délais d'intervention")
    para(d, "Le contrat prévoit une intervention sous 60 minutes en heures ouvrées (8 h à 18 h) "
            "et sous 90 minutes en dehors des heures ouvrées.")
    h(d, "4. Après l'incident")
    para(d, "Déclarer l'incident dans la GMAO et informer le responsable technique.")
    d.save(OUT / "05_ASCENSEURS_personne_bloquee.docx")

    # 06 -- consignation électrique
    d = new_docx("Consignation électrique du tableau général basse tension (TGBT)")
    h(d, "Avertissement")
    para(d, "Extrait pédagogique fictif : ne pas l'utiliser pour une intervention réelle. Seul le "
            "personnel disposant d'une habilitation électrique en cours de validité peut consigner "
            "une installation.")
    h(d, "1. Les étapes de la consignation")
    para(d, "La consignation se fait en 5 étapes :")
    steps(d, [
        "Séparer l'installation de toute source de tension.",
        "Condamner les organes de séparation (cadenas et étiquette).",
        "Identifier l'ouvrage sur lequel le travail va être réalisé.",
        "Vérifier l'absence de tension (VAT) avec un détecteur adapté.",
        "Mettre à la terre et en court-circuit si nécessaire.",
    ])
    h(d, "2. Accès au local")
    para(d, "Le local TGBT est situé au niveau -1. La clé est disponible à l'accueil sécurité. "
            "Signer le registre d'accès avant d'entrer.")
    h(d, "3. Remise sous tension")
    para(d, "La remise sous tension est faite uniquement par le chargé de consignation, après "
            "retrait des cadenas et vérification que tout le personnel a quitté la zone.")
    d.save(OUT / "06_ELEC_consignation_TGBT.docx")

    # 07 -- fuite d'eau
    d = new_docx("Procédure : fuite d'eau et dégât des eaux")
    h(d, "1. Couper l'eau")
    para(d, "En cas de fuite d'eau importante, couper l'arrivée d'eau générale avec la vanne V1. "
            "Elle se trouve dans le local technique du niveau -1, à gauche de la porte d'accès.")
    h(d, "2. Risque électrique")
    para(d, "Si l'eau atteint des prises ou des coffrets électriques, ne pas y toucher : faire "
            "couper l'alimentation de la zone par une personne habilitée.")
    h(d, "3. Actions suivantes")
    para(d, "Prévenir l'accueil, éponger et photographier les dégâts avant le nettoyage. Le "
            "plombier de garde est la société Hydro Plus (société fictive) : 09 00 00 00 33.")
    h(d, "4. Déclaration")
    para(d, "Saisir un dégât des eaux dans la GMAO avec les photos.")
    d.save(OUT / "07_PLOMBERIE_fuite_eau.docx")

    # 08 -- GMAO
    d = new_docx("Saisir une intervention dans la GMAO")
    h(d, "1. Délai de saisie")
    para(d, "Chaque intervention doit être saisie dans la GMAO (gestion de maintenance assistée "
            "par ordinateur) au plus tard 24 heures après sa réalisation.")
    h(d, "2. Champs obligatoires")
    table(d, ["Champ", "Contenu attendu"], [
        ["Équipement", "Code de l'équipement, par exemple C1, CTA-2 ou P3"],
        ["Type", "Curatif ou préventif"],
        ["Urgence", "1 = critique, 2 = importante, 3 = normale"],
        ["Description", "Ce qui a été constaté et ce qui a été fait"],
        ["Temps passé", "En minutes"],
        ["Pièces utilisées", "Référence et quantité"],
    ])
    h(d, "3. Bonnes pratiques")
    para(d, "Ajouter des photos quand c'est possible. Clôturer l'intervention seulement quand "
            "l'équipement est remis en service.")
    d.save(OUT / "08_GMAO_saisie_intervention.docx")


# --------------------------------------------------------------------------
# PDF (reportlab)
# --------------------------------------------------------------------------

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def pdf_styles():
    pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=ss["Title"], fontName="DejaVu-Bold", fontSize=16, leading=20),
        "h": ParagraphStyle("h", parent=ss["Heading2"], fontName="DejaVu-Bold", fontSize=11.5, leading=15,
                            spaceBefore=10, spaceAfter=4),
        "p": ParagraphStyle("p", parent=ss["BodyText"], fontName="DejaVu", fontSize=10, leading=14),
        "small": ParagraphStyle("s", parent=ss["BodyText"], fontName="DejaVu", fontSize=8, leading=10,
                                textColor=colors.grey),
    }


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DejaVu", 7.5)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, BANNER)
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def make_pdf(path: Path, title: str, blocks: list) -> None:
    st = pdf_styles()
    story = [Paragraph(title, st["title"]), Paragraph(BANNER, st["small"]), Spacer(1, 6)]
    for kind, *payload in blocks:
        if kind == "h":
            story.append(Paragraph(payload[0], st["h"]))  # titres en MAJUSCULES : repérés au chargement
        elif kind == "p":
            story.append(Paragraph(payload[0], st["p"]))
            story.append(Spacer(1, 4))
        elif kind == "b":
            for item in payload[0]:
                story.append(Paragraph(f"- {item}", st["p"]))
            story.append(Spacer(1, 4))
        elif kind == "table":
            header, rows = payload
            t = Table([header] + rows, hAlign="LEFT", repeatRows=1)
            t.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "DejaVu"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]))
            story.append(t)
            story.append(Spacer(1, 6))
        elif kind == "pagebreak":
            story.append(PageBreak())
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=2 * cm, bottomMargin=2 * cm).build(story, onFirstPage=_footer, onLaterPages=_footer)


def build_pdf_files() -> None:
    make_pdf(OUT / "03_GTB_guide_alarmes.pdf", "Guide d'exploitation de la supervision GTB", [
        ("h", "1. OBJET"),
        ("p", "La GTB (gestion technique du bâtiment) centralise les alarmes des équipements : "
              "chaudières, CTA, groupe froid et salle serveur."),
        ("h", "2. NIVEAUX D'ALARME"),
        ("p", "Critique (rouge) : défaut chaudière, température de la salle serveur supérieure à "
              "30 °C, déclenchement du système de sécurité incendie. Délai de prise en compte : "
              "15 minutes, 24 h sur 24."),
        ("p", "Majeure (orange) : arrêt d'une CTA, pression du circuit de chauffage hors plage, "
              "température de la salle serveur supérieure à 27 °C. Délai de prise en compte : "
              "2 heures."),
        ("p", "Mineure (jaune) : filtre encrassé, défaut d'un capteur. Délai de prise en compte : "
              "2 jours ouvrés."),
        ("h", "3. ACQUITTEMENT D'UNE ALARME"),
        ("p", "Cliquer sur le bouton ACK dans la supervision, puis saisir un commentaire "
              "obligatoire. Une alarme acquittée n'est pas résolue : elle doit être tracée dans "
              "la GMAO."),
        ("pagebreak",),
        ("h", "4. SALLE SERVEUR"),
        ("p", "La consigne de température de la salle serveur est de 23 °C. L'alarme majeure se "
              "déclenche au-dessus de 27 °C et l'alarme critique au-dessus de 30 °C. En cas "
              "d'alarme, vérifier d'abord que la climatisation de précision est en marche, puis "
              "prévenir le responsable informatique."),
        ("h", "5. TABLEAU DES SEUILS"),
        ("table", ["Grandeur", "Consigne", "Seuil majeur", "Seuil critique"], [
            ["Température salle serveur", "23 °C", "supérieure à 27 °C", "supérieure à 30 °C"],
            ["Pression circuit chauffage", "1,5 à 2,0 bar", "inférieure à 1,2 bar", "inférieure à 1,0 bar"],
            ["Température départ chauffage", "70 °C", "inférieure à 60 °C", "inférieure à 50 °C"],
        ]),
        ("h", "6. CONTACTS"),
        ("p", "Responsable GTB : poste 4020."),
    ])

    make_pdf(OUT / "04_SECURITE_consignes_incendie.pdf", "Consignes de sécurité incendie", [
        ("h", "1. DONNER L'ALERTE"),
        ("p", "En cas de début d'incendie, déclencher l'alarme en brisant la vitre d'un déclencheur "
              "manuel, puis appeler le 18 ou le 112. Ne pas utiliser les ascenseurs."),
        ("h", "2. ÉVACUATION"),
        ("p", "Suivre les consignes des guides-files et des serre-files. Se rendre au point de "
              "rassemblement : le point A (parking visiteurs, côté rue) pour le rez-de-chaussée et "
              "les étages 1 et 2 ; le point B (cour arrière) pour les étages 3 et 4 et le "
              "sous-sol. Ne pas retourner dans le bâtiment avant l'autorisation des pompiers."),
        ("pagebreak",),
        ("h", "3. EXTINCTEURS"),
        ("p", "Utiliser un extincteur à eau pulvérisée pour les bureaux et les papiers. Utiliser un "
              "extincteur à CO2 pour les coffrets et armoires électriques et pour la salle "
              "serveur. Ne jamais utiliser d'eau sur un équipement sous tension."),
        ("h", "4. TESTS ET EXERCICES"),
        ("p", "Le test de l'alarme a lieu chaque mardi à 10 h. La centrale du système de sécurité "
              "incendie (SSI) se trouve dans le local sécurité du rez-de-chaussée. Un exercice "
              "d'évacuation est organisé une fois par an, en septembre."),
    ])

    make_pdf(OUT / "09_CHAUFFERIE_fiche_equipements.pdf", "Fiche des équipements de la chaufferie", [
        ("h", "1. LISTE DES ÉQUIPEMENTS"),
        ("table", ["Code", "Équipement", "Caractéristique", "Année"], [
            ["C1", "Chaudière gaz", "Puissance 400 kW", "2018"],
            ["C2", "Chaudière gaz", "Puissance 400 kW", "2018"],
            ["P1", "Pompe de circulation chauffage", "Débit 18 m3/h", "2018"],
            ["P2", "Pompe de circulation chauffage (secours)", "Débit 18 m3/h", "2018"],
            ["P4", "Pompe de charge du ballon", "Débit 6 m3/h", "2020"],
            ["V1", "Vanne générale d'eau", "Diamètre DN50", "2018"],
        ]),
        ("h", "2. REMARQUES"),
        ("p", "La pompe P3 est décrite par la photo de sa plaque signalétique. Les deux chaudières "
              "fonctionnent en cascade : C1 démarre en premier, C2 prend le relais en cas de forte "
              "demande."),
    ])


# --------------------------------------------------------------------------
# Wiki (Markdown) et image
# --------------------------------------------------------------------------


def build_wiki() -> None:
    (OUT / "wiki_astreinte.md").write_text(
        "# Organisation de l'astreinte technique\n\n"
        f"_{BANNER}_\n\n"
        "## Principe\n"
        "L'astreinte court du lundi 8 h au lundi suivant 8 h. Le niveau 1 est le technicien de "
        "maintenance d'astreinte (poste 4012, numéro d'astreinte 06 00 12 34 56, fictif). Le niveau 2 "
        "est le responsable technique (poste 4001).\n\n"
        "## Escalade\n"
        "Si le niveau 1 n'a pas répondu après 10 minutes, appeler le niveau 2. En cas de danger "
        "pour les personnes, appeler d'abord le 18 ou le 112.\n\n"
        "## Après une intervention d'astreinte\n"
        "Saisir l'intervention dans la GMAO sous 24 heures et prévenir le responsable technique le "
        "lendemain matin.\n",
        encoding="utf-8",
    )
    (OUT / "wiki_glossaire.md").write_text(
        "# Glossaire technique du site\n\n"
        f"_{BANNER}_\n\n"
        "## Sigles courants\n"
        "- CVC : chauffage, ventilation et climatisation.\n"
        "- CTA : centrale de traitement d'air.\n"
        "- GTB : gestion technique du bâtiment, le logiciel de supervision des équipements.\n"
        "- GMAO : gestion de maintenance assistée par ordinateur, l'outil où l'on saisit les interventions.\n"
        "- SSI : système de sécurité incendie.\n"
        "- TGBT : tableau général basse tension.\n"
        "- VAT : vérification d'absence de tension.\n"
        "- HMT : hauteur manométrique totale d'une pompe.\n\n"
        "## Notions\n"
        "- Perte de charge : la baisse de pression de l'air qui traverse un filtre. Plus le filtre "
        "est encrassé, plus la perte de charge est élevée.\n"
        "- Consigne : la valeur cible qu'une régulation cherche à atteindre.\n",
        encoding="utf-8",
    )


def build_image() -> None:
    """Fausse « photo » de plaque signalétique (pour tester la lecture par OCR)."""
    w, h_ = 1000, 640
    img = Image.new("RGB", (w, h_), (92, 96, 100))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 40, w - 40, h_ - 40), radius=28, fill=(196, 200, 204), outline=(60, 62, 64), width=6)
    for cx, cy in [(70, 70), (w - 70, 70), (70, h_ - 70), (w - 70, h_ - 70)]:
        d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(120, 124, 128), outline=(50, 50, 50), width=2)
    bold = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 44)
    reg = ImageFont.truetype(str(FONT_DIR / "DejaVuSans.ttf"), 36)
    lines = [
        ("POMPE DE CIRCULATION P3", bold),
        ("Réf. interne : P3-CH2", reg),
        ("Débit nominal : 12 m3/h", reg),
        ("HMT : 8 m", reg),
        ("Puissance : 0,75 kW", reg),
        ("Tension : 400 V - 50 Hz", reg),
        ("Vitesse : 1450 tr/min", reg),
        ("Année : 2019   Protection : IP55", reg),
        ("Local technique niveau -1", reg),
    ]
    y = 72
    for text, font in lines:
        d.text((95, y), text, fill=(25, 25, 28), font=font)
        y += 54 if font is reg else 68
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(OUT / "10_photo_plaque_pompe_P3.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    build_docx_files()
    build_pdf_files()
    build_wiki()
    build_image()
    print("Corpus généré dans", OUT)
    for p in sorted(OUT.iterdir()):
        print(" -", p.name)


if __name__ == "__main__":
    main()
