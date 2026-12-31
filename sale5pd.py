import streamlit as st
import requests
import tempfile
from pathlib import Path
from io import BytesIO
from datetime import date
from fpdf import FPDF
from fpdf.enums import XPos, YPos

try:
    import fitz  # PyMuPDF: PDF-Formularfelder für die Arbeitnehmer-Unterschrift
except ImportError:
    fitz = None


# ============================================================
# SAMS URKUNDEN-GENERATOR
# ============================================================
# Hier später die öffentliche URL des SAMS-Logos eintragen.
SAMS_LOGO_URL = "https://r2.fivemanage.com/duNnRRRqkxrMPfikEWhQR/Bild_2026-12-13_162925354.png"

# Optional: URL einer eingescannten Unterschrift eintragen.
# Leer lassen, wenn keine Bildunterschrift verwendet werden soll.
SIGNATURE_URL = ""
MR_DE_HAVILAND_URL = (
    "https://raw.githubusercontent.com/google/fonts/main/"
    "ofl/mrdehaviland/MrDeHaviland-Regular.ttf"
)

SAMS_NAME = "SAN ANDREAS STATE MEDICAL SERVICES"
NAVY = (0, 14, 43)
GOLD = (218, 180, 75)
DARK = (35, 38, 45)
LIGHT_GREY = (125, 130, 138)


RANK_GROUPS = {
    "Command & Executive Level": [
        "Chief of Medical Service",
        "Deputy Chief",
        "Chief of Staff",
    ],
    "Hospital Medical Staff": [
        "Chief Doctor",
        "Senior Doctor",
        "Attending Doctor",
        "Resident Doctor",
        "Registered Nurse (RN)",
    ],
    "EMS & Field Operations": [
        "EMS Captain",
        "EMS Lieutenant",
        "MICU Paramedic",
        "Paramedic",
        "EMT Defibrillation (EMT-D)",
        "EMT",
    ],
}

DOCTOR_RANKS = {
    "Chief Doctor",
    "Senior Doctor",
    "Attending Doctor",
    "Resident Doctor",
}


def get_legal_basis(group: str, rank: str, command_basis: str) -> str:
    """Ermittelt die im Urkundentext genannte Grundlage."""
    if group == "Hospital Medical Staff" and rank in DOCTOR_RANKS:
        return "Medical Act, Part 1, Title 3, Abs. 2"
    if group == "Hospital Medical Staff" or group == "EMS & Field Operations":
        return "Medical Act, Part 1, Title 3, Abs. 1"
    return command_basis


def download_image(url: str):
    """Lädt ein Bild nur bei erreichbarer, gültiger URL."""
    if not url or url.startswith("HIER_"):
        return None
    try:
        response = requests.get(url, timeout=8)
        response.raise_for_status()
        return BytesIO(response.content)
    except requests.RequestException:
        return None


def load_signature_font():
    """Lädt Mr De Haviland und legt die TTF lokal im Temp-Verzeichnis ab."""
    font_path = Path(tempfile.gettempdir()) / "MrDeHaviland-Regular.ttf"
    if font_path.exists() and font_path.stat().st_size > 1000:
        return str(font_path)
    try:
        response = requests.get(MR_DE_HAVILAND_URL, timeout=12)
        response.raise_for_status()
        if len(response.content) < 1000:
            return None
        font_path.write_bytes(response.content)
        return str(font_path)
    except requests.RequestException:
        return None


class SAMSCertificate(FPDF):
    def __init__(self):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.set_auto_page_break(auto=False)

    def draw_frame(self):
        # Doppelrahmen im bisherigen Urkundenstil
        self.set_line_width(1.4)
        self.set_draw_color(*NAVY)
        self.rect(8, 8, 281, 194)
        self.set_line_width(0.55)
        self.set_draw_color(*GOLD)
        self.rect(11, 11, 275, 188)

    def add_logo(self):
        logo = download_image(SAMS_LOGO_URL)
        if logo:
            try:
                self.image(logo, x=132, y=16, w=33)
                return
            except Exception:
                pass

        # Schlichter Text-Fallback, falls noch keine Logo-URL gesetzt wurde.
        self.set_xy(65, 20)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(*NAVY)
        self.cell(170, 8, "S A M S", align="C")

    def add_signature(self, x: float, y: float):
        signature = download_image(SIGNATURE_URL)
        if signature:
            try:
                self.image(signature, x=x + 12, y=y - 24, w=56)
            except Exception:
                pass

    def generate(
        self,
        recipient: str,
        birth_date: date,
        promotion_date: date,
        rank: str,
        group: str,
        legal_basis: str,
        issuer_prefix: str,
        issuer_name: str,
        issuer_title: str,
        reason: str,
    ) -> bytes:
        self.add_page()
        self.draw_frame()
        self.add_logo()

        # Titel und Person
        self.set_y(54)
        self.set_text_color(*NAVY)
        self.set_font("Helvetica", "B", 31)
        self.cell(0, 13, "URKUNDE", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_font("Helvetica", "B", 23)
        self.cell(0, 12, recipient.upper(), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_text_color(*DARK)
        self.set_font("Helvetica", "I", 11)
        self.cell(
            0, 7, f"geboren am {birth_date.strftime('%d.%m.%Y')}",
            align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT
        )

        # Schmalerer Satzspiegel für den Urkundentext.
        # Titel und Name bleiben über die volle Breite zentriert.
        self.set_left_margin(42)
        self.set_right_margin(42)

        self.ln(7)
        self.set_font("Helvetica", "", 11)
        self.set_text_color(*DARK)
        self.multi_cell(
            0, 6,
            (
                f"{recipient}, geboren am {birth_date.strftime('%d.%m.%Y')}, "
                "wird gemäß der Befugnis des Chief of Medical Service und "
                "aufgrund der fachlichen Eignung für die Tätigkeit im "
                "San Andreas State Medical Services zum folgenden Rang befördert:"
            ),
            align="C",
        )

        self.ln(4)
        self.set_font("Helvetica", "B", 21)
        self.set_text_color(*NAVY)
        self.cell(0, 12, rank.upper(), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.ln(3)
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*DARK)
        self.multi_cell(
            0, 5,
            (
                f"Die Beförderung erfolgt gemäß {legal_basis} und berechtigt "
                "zur Wahrnehmung der mit diesem Rang verbundenen Aufgaben "
                "im San Andreas State Medical Services."
            ),
            align="C",
        )

        if reason.strip():
            self.ln(2)
            self.set_font("Helvetica", "I", 9)
            self.set_text_color(*LIGHT_GREY)
            self.multi_cell(0, 4.5, reason.strip(), align="C")

        # Standardränder für Datum und Unterschriftenbereich wiederherstellen.
        self.set_left_margin(10)
        self.set_right_margin(10)

        # Unterschrift und Ausstellerangaben
        sig_x, sig_y = 198, 164
        signature_font = load_signature_font()

        # Die handschriftliche Signatur entspricht exakt dem Namensfeld.
        if signature_font:
            try:
                self.add_font("MrDeHaviland", "", signature_font)
                self.set_xy(sig_x, sig_y - 19)
                self.set_font("MrDeHaviland", "", 27)
                self.set_text_color(*NAVY)
                self.cell(82, 17, issuer_name, align="C")
            except Exception:
                signature_font = None

        self.set_draw_color(*NAVY)
        self.set_line_width(0.35)
        self.line(sig_x, sig_y, sig_x + 82, sig_y)

        self.set_xy(sig_x, sig_y + 2)
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*NAVY)
        printed_name = f"{issuer_prefix} {issuer_name}".strip()
        self.cell(82, 5, printed_name, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_x(sig_x)
        self.set_font("Helvetica", "", 8)
        self.cell(82, 4, issuer_title, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_x(sig_x)
        self.set_font("Helvetica", "", 8)
        self.cell(
            82, 4,
            f"Los Santos, den {promotion_date.strftime('%d.%m.%Y')}",
            align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT
        )

        # Bereichsangabe als dezente Fußzeile
        self.set_xy(18, 185)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(*LIGHT_GREY)
        self.cell(150, 5, f"SAN ANDREAS STATE MEDICAL SERVICES  |  {group.upper()}")

        return bytes(self.output())


class SAMSDocument(FPDF):
    """Standardlayout für Personal- und Organisationsdokumente des SAMS."""

    def __init__(self, issuing_department="Human Resources"):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=25)
        self.document_title = ""
        self.issuing_department = issuing_department

    def header(self):
        # Briefkopf nach dem bereitgestellten SAMS-Beispiel:
        # weißer Hintergrund, Logo links, Organisationsangaben mittig
        # und Kontaktdaten rechts; darunter eine doppelte Trennlinie.
        self.set_fill_color(255, 255, 255)
        self.rect(0, 0, 210, 34, "F")

        logo = download_image(SAMS_LOGO_URL)
        if logo:
            try:
                self.image(logo, x=15, y=6, h=21)
            except Exception:
                pass

        self.set_xy(34, 6)
        self.set_text_color(*DARK)
        self.set_font("Helvetica", "B", 7.5)
        self.cell(112, 4, "SAN ANDREAS STATE MEDICAL SERVICES  -  EST. 2005")

        self.set_xy(34, 11)
        self.set_text_color(*NAVY)
        self.set_font("Helvetica", "B", 13)
        self.cell(112, 7, self.issuing_department)

        self.set_xy(34, 20)
        self.set_text_color(*DARK)
        self.set_font("Helvetica", "", 8)
        self.cell(112, 4, "PERSONALANGELEGENHEIT")

        # Kontaktdaten unverändert nach dem Referenzbriefkopf.
        self.set_xy(145, 3.5)
        self.set_text_color(*DARK)
        self.set_font("Helvetica", "B", 7)
        self.cell(50, 3.5, "Elgin Avenue · Pillbox Hill", align="R")
        self.set_xy(145, 7)
        self.set_font("Helvetica", "", 7)
        self.cell(50, 3.5, "Los Santos, SA 90014", align="R")
        self.set_xy(145, 10.5)
        self.cell(50, 3.5, "Tel: (555) 010-9110 · Fax: (555) 010-9119", align="R")
        self.set_xy(145, 14)
        self.cell(50, 3.5, "E-Mail: records@sams.gov · Fax: 2689000142", align="R")
        self.set_xy(145, 17.5)
        self.cell(50, 3.5, "www.sams.gov", align="R")

        self.set_draw_color(*NAVY)
        self.set_line_width(0.65)
        self.line(15, 29, 195, 29)
        self.set_draw_color(*GOLD)
        self.set_line_width(0.35)
        self.line(15, 30.5, 195, 30.5)
        self.set_y(39)

    def footer(self):
        self.set_y(-17)
        self.set_draw_color(*GOLD)
        self.set_line_width(0.4)
        self.line(15, self.get_y(), 195, self.get_y())
        self.set_y(-14)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(*LIGHT_GREY)
        self.cell(0, 5, "SAN ANDREAS STATE MEDICAL SERVICES  |  PERSONALWESEN", align="C")

    def heading(self, title):
        self.set_text_color(*NAVY)
        self.set_font("Helvetica", "B", 16)
        self.set_x(self.l_margin)
        self.multi_cell(self.w - self.l_margin - self.r_margin, 9, self._core_font_safe_text(title.upper()))
        self.ln(3)

    def metadata(self, label, value):
        """Gibt Metadaten in einer stabilen Label/Wert-Zeile aus."""
        label_width = 38
        usable_width = self.w - self.l_margin - self.r_margin
        value_width = usable_width - label_width
        start_x = self.l_margin
        start_y = self.get_y()

        self.set_xy(start_x, start_y)
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*NAVY)
        self.cell(label_width, 5, self._core_font_safe_text(f"{label}:"))

        self.set_xy(start_x + label_width, start_y)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*DARK)
        self.multi_cell(value_width, 5, self._core_font_safe_text(value or "-"))
        self.set_x(self.l_margin)

    def normalize_text(self, text):
        """Sanitisiert jeden Text direkt vor der Übergabe an FPDF."""
        return super().normalize_text(self._core_font_safe_text(text))

    @staticmethod
    def _core_font_safe_text(value):
        """Bereitet Text für die eingebauten FPDF-Schriften (Latin-1) auf."""
        replacements = {
            "“": '"', "”": '"', "„": '"', "‟": '"',
            "‘": "'", "’": "'", "‚": "'", "‛": "'",
            "–": "-", "—": "-", "−": "-",
            "•": "-", "·": "-", "…": "...",
            "\u00a0": " ", "\u2009": " ", "\u202f": " ",
        }
        value = str(value)
        for source, target in replacements.items():
            value = value.replace(source, target)
        return value.encode("latin-1", errors="replace").decode("latin-1")

    def paragraph(self, text, line_height=6.5, paragraph_gap=3.5):
        """Setzt Latin-1-kompatiblen Fließtext mit variabler Zeilenhöhe."""
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*DARK)
        self.set_x(self.l_margin)
        usable_width = self.w - self.l_margin - self.r_margin
        self.multi_cell(usable_width, line_height, self._core_font_safe_text(text))
        self.set_x(self.l_margin)
        self.ln(paragraph_gap)

    def signature_block(self, prefix, name, title, city, document_date):
        self.ln(12)
        if self.get_y() > 235:
            self.add_page()

        x, y = 115, self.get_y() + 18
        signature_font = load_signature_font()
        if signature_font:
            try:
                self.add_font("MrDeHaviland", "", signature_font)
                self.set_xy(x, y - 17)
                self.set_font("MrDeHaviland", "", 25)
                self.set_text_color(*NAVY)
                self.cell(80, 16, name, align="C")
            except Exception:
                pass

        self.set_draw_color(*NAVY)
        self.line(x, y, x + 80, y)
        self.set_xy(x, y + 2)
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*NAVY)
        self.cell(80, 5, f"{prefix} {name}".strip(), align="C",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_x(x)
        self.set_font("Helvetica", "", 8)
        self.cell(80, 4, title, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_x(x)
        self.set_font("Helvetica", "", 8)
        self.cell(80, 4, f"{city}, den {document_date.strftime('%d.%m.%Y')}", align="C")


def build_hr_document(
    document_type: str,
    employee_name: str,
    employee_gender: str,
    employee_role: str,
    document_date: date,
    issuer_prefix: str,
    issuer_name: str,
    issuer_title: str,
    termination_date: date | None = None,
    termination_kind: str = "",
    reason: str = "",
    incident_date: date | None = None,
    incident_description: str = "",
    expected_conduct: str = "",
    suspension_end: date | None = None,
    suspension_type: str = "",
    instructions: str = "",
    issuing_department: str = "Human Resources",
    employment_start: date | None = None,
    employment_term: str = "unbefristet",
    probation_days: int = 14,
    compensation: str = "gemäß den jeweils geltenden SAMS-Vergütungsregelungen",
    work_schedule: str = "Die Dienstplanung erfolgt nach den betrieblichen Erfordernissen und den geltenden SAMS-Dienstanweisungen.",
) -> bytes:
    pdf = SAMSDocument(issuing_department=issuing_department)
    if document_type == "Arbeitsvertrag":
        paragraph_line_height, paragraph_gap = 5.8, 2.2
    elif document_type == "Kündigung":
        reason_length = len(reason.strip())
        if reason_length < 180:
            paragraph_line_height, paragraph_gap = 7.5, 6
        elif reason_length < 450:
            paragraph_line_height, paragraph_gap = 7, 4.5
        else:
            paragraph_line_height, paragraph_gap = 6.5, 3
    else:
        paragraph_line_height, paragraph_gap = 6.5, 3

    def add_paragraph(text):
        pdf.paragraph(
            text,
            line_height=paragraph_line_height,
            paragraph_gap=paragraph_gap,
        )

    pdf.add_page()
    is_female = employee_gender == "Frau"
    person_label = "Mitarbeiterin" if is_female else "Mitarbeiter"
    salutation = f"Sehr geehrte Frau {employee_name}," if is_female else f"Sehr geehrter Herr {employee_name},"

    if document_type == "Arbeitsvertrag":
        pdf.heading("Employment Agreement / Arbeitsvertrag")
        pdf.metadata("Arbeitgeber", "San Andreas State Medical Services (SAMS)")
        pdf.metadata("Arbeitnehmer", employee_name)
        pdf.metadata("Anrede", employee_gender)
        pdf.metadata("Dienststellung", employee_role or "Nach gesonderter Zuweisung")
        pdf.metadata("Beginn", (employment_start or document_date).strftime("%d.%m.%Y"))
        pdf.metadata("Vertragsdauer", employment_term)
        pdf.ln(3)
        add_paragraph("zwischen dem San Andreas State Medical Services (nachfolgend „Arbeitgeber“) und der oben genannten Person (nachfolgend „Arbeitnehmer“) wird folgender Dienst- und Arbeitsvertrag geschlossen:")

        contract_sections = [
            ("§ 1 – Gegenstand und Dauer", f"Das Beschäftigungsverhältnis beginnt am {(employment_start or document_date).strftime('%d.%m.%Y')} und wird {employment_term} geschlossen. Änderungen bedürfen der schriftlichen Bestätigung durch die zuständige Stelle des SAMS."),
            ("§ 2 – Tätigkeit und Dienstbereich", f"Der Arbeitnehmer wird in der Funktion „{employee_role or 'gemäß gesonderter Zuweisung'}“ beschäftigt. Die konkrete Zuweisung zu einer Dienststelle, Station oder Einheit erfolgt durch das SAMS. Der Arbeitnehmer kann im Rahmen seiner Qualifikation und dienstlichen Befugnisse an anderen SAMS-Standorten eingesetzt werden."),
            ("§ 3 – Probezeit", f"Die ersten {probation_days} Tage des Beschäftigungsverhältnisses gelten als Probezeit. Während dieser Zeit kann das Beschäftigungsverhältnis von beiden Parteien nach Maßgabe der geltenden SAMS-Regelungen beendet werden."),
            ("§ 4 – Dienstzeit und Verfügbarkeit", work_schedule),
            ("§ 5 – Vergütung", f"Die Vergütung richtet sich nach der für die jeweilige Funktion geltenden SAMS-Vergütungsregelung. Vereinbarte Vergütung bzw. individuelle Ergänzungen: {compensation}."),
            ("§ 6 – Aufgaben und Weisungsbefugnis", "Der Arbeitnehmer verpflichtet sich, die übertragenen Aufgaben gewissenhaft, professionell und im Rahmen seiner Ausbildung, Qualifikation sowie dienstlichen Befugnisse auszuführen. Rechtmäßige dienstliche Anweisungen der zuständigen Vorgesetzten sind zu befolgen."),
            ("§ 7 – Qualifikation und Fortbildung", "Der Arbeitnehmer hat erforderliche Qualifikationen und Berechtigungen aufrechtzuerhalten und an angeordneten oder genehmigten Fortbildungen teilzunehmen. Tätigkeiten, für die eine besondere Zulassung erforderlich ist, dürfen nur mit entsprechender Berechtigung ausgeübt werden."),
            ("§ 8 – Dienstmittel und Fahrzeuge", "Überlassene Ausrüstung, Schlüssel, Ausweise, Kommunikationsmittel und Fahrzeuge dürfen nur dienstlich und gemäß den einschlägigen SAMS-Anweisungen verwendet werden. Schäden oder Verluste sind unverzüglich zu melden."),
            ("§ 9 – Verhalten und Auftreten", "Der Arbeitnehmer wahrt gegenüber Patienten, Kollegen und anderen Stellen ein professionelles und respektvolles Auftreten und beachtet die geltenden Verhaltens-, Uniform- und Einsatzvorschriften des SAMS."),
            ("§ 10 – Vertraulichkeit und Datenschutz", "Patienteninformationen, interne Vorgänge und nicht öffentliche Informationen sind vertraulich zu behandeln. Eine Weitergabe oder Veröffentlichung ist nur zulässig, wenn sie dienstlich autorisiert ist und den geltenden SAMS-Vorschriften entspricht. Diese Pflicht gilt auch nach Ende des Beschäftigungsverhältnisses fort."),
            ("§ 11 – Nebentätigkeiten und Interessenkonflikte", "Nebentätigkeiten oder Tätigkeiten, die zu einem Interessenkonflikt mit dem SAMS führen können, sind der zuständigen Leitung vor Aufnahme anzuzeigen und bedürfen, soweit vorgesehen, einer Genehmigung."),
            ("§ 12 – Abwesenheit und Dienstunfähigkeit", "Abwesenheiten und die voraussichtliche Dauer einer Dienstunfähigkeit sind der zuständigen Führungskraft oder Personalstelle unverzüglich mitzuteilen. Weitere Nachweise können nach den geltenden SAMS-Regelungen verlangt werden."),
            ("§ 13 – Dienstkleidung und Sicherheit", "Die vorgeschriebene Dienstkleidung und persönliche Schutzausrüstung ist entsprechend der jeweiligen Funktion zu tragen. Sicherheits-, Hygiene- und Einsatzvorschriften sind jederzeit einzuhalten."),
            ("§ 14 – Öffentliches Auftreten und soziale Medien", "Fotos, Videos oder Informationen aus Einsätzen, von Patienten oder aus nicht öffentlichen SAMS-Bereichen dürfen ohne ausdrückliche Genehmigung nicht veröffentlicht werden. Der Arbeitnehmer hat die Reputation und Vertraulichkeit des SAMS zu wahren."),
            ("§ 15 – Beendigung des Beschäftigungsverhältnisses", "Das Beschäftigungsverhältnis kann durch beide Parteien nach Maßgabe der geltenden SAMS-Regelungen beendet werden. Eine Beendigung ist der jeweils anderen Partei in dokumentierter Form mitzuteilen. Das Recht zu außerordentlichen Maßnahmen aus wichtigem Grund bleibt unberührt."),
            ("§ 16 – Rückgabe von Eigentum", "Bei Beendigung oder auf Aufforderung sind sämtliche überlassenen Dienstmittel, Unterlagen, Schlüssel, Ausweise, Ausrüstungsgegenstände und Fahrzeuge unverzüglich zurückzugeben. Dienstliche Zugänge können entzogen werden."),
            ("§ 17 – Änderungen und Schlussbestimmungen", "Ergänzungen und Änderungen dieses Vertrages sollen schriftlich festgehalten und von beiden Parteien bestätigt werden. Sollte eine einzelne Bestimmung nicht durchführbar sein, bleiben die übrigen Bestimmungen davon unberührt. Es gelten die einschlägigen Regelungen des Staates San Andreas sowie die gültigen internen SAMS-Vorschriften.")
        ]
        for section_title, section_text in contract_sections:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*NAVY)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin, 5, pdf._core_font_safe_text(section_title))
            add_paragraph(section_text)

    elif document_type == "Kündigung":
        pdf.heading("Kündigung des Dienstverhältnisses")
        pdf.metadata(person_label, employee_name)
        pdf.metadata("Dienststellung", employee_role or "Nicht angegeben")
        pdf.metadata("Art der Kündigung", termination_kind)
        pdf.metadata("Beendigungsdatum", termination_date.strftime("%d.%m.%Y"))
        pdf.ln(7)
        add_paragraph(salutation)
        add_paragraph(
            f"hiermit teilt das San Andreas State Medical Services mit, dass "
            f"das mit Ihnen bestehende Dienstverhältnis {termination_kind.lower()} "
            f"zum {termination_date.strftime('%d.%m.%Y')} beendet wird."
        )
        if reason.strip():
            add_paragraph(f"Begründung:\n{reason.strip()}")
        add_paragraph(
            "Bitte stimmen Sie die Rückgabe sämtlicher überlassener Dienstmittel, "
            "Zugänge, Ausweise und Ausrüstungsgegenstände mit der zuständigen "
            "Personalstelle ab."
        )
        add_paragraph(
            "Wir danken Ihnen für Ihre bisherige Tätigkeit und wünschen Ihnen "
            "für Ihren weiteren beruflichen und persönlichen Weg alles Gute."
        )

    elif document_type == "Abmahnung":
        pdf.heading("Abmahnung")
        pdf.metadata(person_label, employee_name)
        pdf.metadata("Dienststellung", employee_role or "Nicht angegeben")
        pdf.metadata("Datum des Vorfalls", incident_date.strftime("%d.%m.%Y"))
        pdf.ln(7)
        add_paragraph(salutation)
        add_paragraph(
            "hiermit sprechen wir Ihnen eine förmliche Abmahnung aus. "
            "Anlass hierfür ist der nachfolgend beschriebene Vorfall:"
        )
        add_paragraph(incident_description.strip())
        if reason.strip():
            add_paragraph(f"Einordnung des Vorfalls:\n{reason.strip()}")
        add_paragraph(
            "Wir fordern Sie hiermit ausdrücklich auf, Ihr dienstliches Verhalten "
            "künftig an den geltenden Dienstanweisungen und den Anforderungen "
            "Ihrer Funktion auszurichten."
        )
        add_paragraph(f"Erwartetes Verhalten:\n{expected_conduct.strip()}")
        if instructions.strip():
            add_paragraph(f"Weitere Anweisungen:\n{instructions.strip()}")
        add_paragraph(
            "Bei erneuten gleichartigen oder vergleichbaren Pflichtverletzungen "
            "können weitere dienstliche Maßnahmen bis hin zur Beendigung des "
            "Dienstverhältnisses folgen."
        )

    elif document_type == "Suspendierung":
        pdf.heading("Suspendierung vom Dienst")
        pdf.metadata(person_label, employee_name)
        pdf.metadata("Dienststellung", employee_role or "Nicht angegeben")
        pdf.metadata("Art der Maßnahme", suspension_type)
        pdf.metadata(
            "Zeitraum",
            f"ab {document_date.strftime('%d.%m.%Y')} "
            + (f"bis {suspension_end.strftime('%d.%m.%Y')}" if suspension_end else "bis auf Weiteres"),
        )
        pdf.ln(7)
        add_paragraph(salutation)
        add_paragraph(
            f"hiermit werden Sie mit Wirkung zum {document_date.strftime('%d.%m.%Y')} "
            f"{suspension_type.lower()} vom aktiven Dienstbetrieb des San Andreas "
            "State Medical Services suspendiert."
        )
        if reason.strip():
            add_paragraph(f"Grund der Maßnahme:\n{reason.strip()}")
        add_paragraph(
            "Während der Suspendierung sind Ihnen dienstliche Tätigkeiten und "
            "die eigenständige Wahrnehmung dienstlicher Befugnisse nur gestattet, "
            "sofern dies ausdrücklich durch die Leitung des SAMS angeordnet wird."
        )
        if instructions.strip():
            add_paragraph(f"Verbindliche Anweisungen:\n{instructions.strip()}")
        add_paragraph(
            "Über eine Aufhebung oder Änderung dieser Maßnahme werden Sie durch "
            "die zuständige Leitung beziehungsweise Personalstelle informiert."
        )

    employee_signature_rect = None

    if document_type == "Arbeitsvertrag":
        pdf.ln(4)
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*DARK)
        closing_text = pdf._core_font_safe_text(
            "Mit ihrer Unterschrift bestätigen beide Parteien, den Vertrag gelesen "
            "und dessen Bedingungen verstanden zu haben."
        )
        usable_width = pdf.w - pdf.l_margin - pdf.r_margin
        closing_height = pdf.multi_cell(usable_width, 5, closing_text, dry_run=True, output="HEIGHT")
        block_height = closing_height + 28
        if pdf.get_y() + block_height > pdf.h - pdf.b_margin:
            pdf.add_page()
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(usable_width, 5, closing_text)
        sign_y = pdf.get_y() + 18
        left_x, right_x = 18, 112
        col_width = 78
        pdf.set_draw_color(*NAVY)
        pdf.set_line_width(0.35)
        pdf.line(left_x, sign_y, left_x + col_width, sign_y)
        pdf.line(right_x, sign_y, right_x + col_width, sign_y)

        # Linker Block: SAMS-Vertretung mit automatisch erzeugter Handschrift.
        issuer_signature_font = load_signature_font()
        if issuer_signature_font:
            try:
                pdf.add_font("MrDeHaviland", "", issuer_signature_font)
                pdf.set_xy(left_x + 5, sign_y - 17)
                pdf.set_font("MrDeHaviland", "", 25)
                pdf.set_text_color(*NAVY)
                pdf.cell(col_width - 10, 15, pdf._core_font_safe_text(issuer_name), align="C")
            except Exception:
                pass

        pdf.set_xy(left_x, sign_y + 2)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(col_width, 4, pdf._core_font_safe_text(f"{issuer_prefix} {issuer_name}".strip()), align="C")
        pdf.set_xy(left_x, sign_y + 7)
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(col_width, 4, pdf._core_font_safe_text(issuer_title), align="C")
        pdf.set_xy(left_x, sign_y + 12)
        pdf.cell(col_width, 4, pdf._core_font_safe_text(f"Für das SAMS - Los Santos, {document_date.strftime('%d.%m.%Y')}"), align="C")

        # Rechter Block: Arbeitnehmer (Text unter der Linie)
        pdf.set_xy(right_x, sign_y + 2)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(col_width, 4, pdf._core_font_safe_text(employee_name), align="C")
        pdf.set_xy(right_x, sign_y + 7)
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(col_width, 4, "Arbeitnehmer", align="C")
        pdf.set_xy(right_x, sign_y + 12)
        pdf.cell(col_width, 4, "Datum / Unterschrift", align="C")

        # Position des ausfüllbaren Feldes direkt über der Unterschriftenlinie (in mm)
        employee_signature_rect = (right_x + 2, sign_y - 13, right_x + col_width - 2, sign_y - 1)
    else:
        pdf.signature_block(
            issuer_prefix, issuer_name, issuer_title, "Los Santos", document_date
        )

    pdf_bytes = bytes(pdf.output())

    # Interaktives PDF-Formularfeld über der Arbeitnehmer-Linie einfügen.
    # Standard-PDF-Schrift ("TiIt") verwenden, da AcroForm-Textfelder in PDF-Readern
    # keine externen FPDF-Schriften zuverlässig unterstützen.
    if document_type == "Arbeitsvertrag" and fitz is not None and employee_signature_rect is not None:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page = doc[-1]
        widget = fitz.Widget()
        widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        widget.field_name = "employee_signature"
        widget.field_label = "Datum / Unterschrift Arbeitnehmer"
        widget.rect = fitz.Rect(*(c * 72 / 25.4 for c in employee_signature_rect))
        widget.text_font = "TiIt"
        widget.text_fontsize = 14
        widget.text_color = (0.0, 0.055, 0.17)
        widget.fill_color = (0.96, 0.97, 0.99)
        widget.border_width = 0
        widget.field_value = ""
        page.add_widget(widget)
        pdf_bytes = doc.tobytes(garbage=4, deflate=True)
        doc.close()

    return pdf_bytes


def apply_employee_signature_to_pdf(uploaded_pdf_bytes: bytes) -> bytes:
    """
    Übernimmt den ausgefüllten Arbeitnehmer-Signaturwert aus dem AcroForm-Feld,
    ersetzt das Feld durch echte Mr-De-Haviland-Schrift und gibt das finale PDF zurück.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF ist nicht installiert.")

    signature_font_path = load_signature_font()
    if not signature_font_path:
        raise RuntimeError("Die Schriftart Mr De Haviland konnte nicht geladen werden.")

    doc = fitz.open(stream=uploaded_pdf_bytes, filetype="pdf")
    found = False

    try:
        for page in doc:
            widgets = list(page.widgets() or [])
            for widget in widgets:
                if widget.field_name != "employee_signature":
                    continue

                signature_text = (widget.field_value or "").strip()
                if not signature_text:
                    raise ValueError("Das Unterschriftsfeld ist leer. Bitte zuerst die Unterschrift eintragen und das PDF speichern.")

                rect = fitz.Rect(widget.rect)
                page.delete_widget(widget)

                page.insert_font(fontname="SAMSsig", fontfile=signature_font_path)
                # Etwas Innenabstand, damit die Handschrift nicht an die Feldränder stößt.
                signature_rect = fitz.Rect(rect.x0 + 2, rect.y0, rect.x1 - 2, rect.y1)
                result = page.insert_textbox(
                    signature_rect,
                    signature_text,
                    fontname="SAMSsig",
                    fontsize=19,
                    color=(0.0, 0.055, 0.17),
                    align=fitz.TEXT_ALIGN_CENTER,
                )
                if result < 0:
                    # Bei längeren Namen kleinere Schriftgröße verwenden.
                    page.insert_textbox(
                        signature_rect,
                        signature_text,
                        fontname="SAMSsig",
                        fontsize=14,
                        color=(0.0, 0.055, 0.17),
                        align=fitz.TEXT_ALIGN_CENTER,
                    )
                found = True

        if not found:
            raise ValueError("Im hochgeladenen PDF wurde kein Arbeitnehmer-Unterschriftsfeld gefunden.")

        return doc.tobytes(garbage=4, deflate=True)
    finally:
        doc.close()


# ============================================================
# STREAMLIT-OBERFLÄCHE
# ============================================================

st.set_page_config(
    page_title="SAMS – Dokumentenzentrum",
    page_icon="📄",
    layout="centered",
)

st.title("SAMS – Dokumentenzentrum")
tab_cert, tab_hr = st.tabs(["Beförderungsurkunden", "Personalwesen"])

with tab_cert:
    st.caption("Erstellung von Beförderungsurkunden")

    group = st.selectbox("Dienstbereich", list(RANK_GROUPS.keys()), key="cert_group")
    rank = st.selectbox("Neuer Rang", RANK_GROUPS[group], key="cert_rank")

    if group == "Hospital Medical Staff" and rank in DOCTOR_RANKS:
        legal_basis = "San Andreas Medical Act, Part 1, Title 3, Abs. 2"
    else:
        legal_basis = "San Andreas Medical Act, Part 1, Title 3, Abs. 1"

    st.info(f"Rechtsgrundlage für diese Auswahl: **{legal_basis}**")

    with st.form("certificate_form"):
        col1, col2 = st.columns(2)
        recipient = col1.text_input("Name des Mitarbeiters")
        birth_date = col2.date_input("Geburtsdatum", value=date(2000, 1, 1))
        promotion_date = st.date_input("Datum der Beförderung", value=date.today())

        st.divider()
        st.subheader("Aussteller")
        issuer_col1, issuer_col2 = st.columns([1, 2])
        issuer_prefix = issuer_col1.text_input("Titel", placeholder="z. B. Dr. med.")
        issuer_name = issuer_col2.text_input("Name des Ausstellers")
        issuer_title = st.text_input("Dienststellung des Ausstellers", value="Chief of Medical Service")
        reason = st.text_input("Zusätzlicher Text (optional)")
        cert_submit = st.form_submit_button("Urkunde generieren", type="primary")

    if cert_submit:
        if not recipient.strip() or not issuer_name.strip():
            st.error("Bitte gib den Namen des Mitarbeiters und des Ausstellers ein.")
        else:
            pdf = SAMSCertificate()
            pdf_bytes = pdf.generate(
                recipient=recipient.strip(),
                birth_date=birth_date,
                promotion_date=promotion_date,
                rank=rank,
                group=group,
                legal_basis=legal_basis,
                issuer_prefix=issuer_prefix.strip(),
                issuer_name=issuer_name.strip(),
                issuer_title=issuer_title.strip(),
                reason=reason,
            )
            st.session_state["sams_pdf"] = pdf_bytes
            st.session_state["sams_filename"] = (
                f"SAMS_Beförderungsurkunde_{recipient.strip().replace(' ', '_')}.pdf"
            )
            st.success("Die Beförderungsurkunde wurde erstellt.")

    if "sams_pdf" in st.session_state:
        st.download_button(
            "Beförderungsurkunde herunterladen",
            data=st.session_state["sams_pdf"],
            file_name=st.session_state["sams_filename"],
            mime="application/pdf",
            key="download_certificate",
        )

with tab_hr:
    st.caption("Kündigung, Abmahnung und Suspendierung")
    document_type = st.selectbox(
        "Dokumenttyp",
        ["Kündigung", "Abmahnung", "Suspendierung", "Arbeitsvertrag"],
        key="hr_document_type",
    )
    if document_type == "Arbeitsvertrag" and fitz is None:
        st.warning(
            "Hinweis: `pymupdf` ist nicht installiert – das ausfüllbare Unterschriftsfeld "
            "kann in diesem Zustand nicht in das PDF eingefügt werden."
        )
    issuing_department = st.selectbox(
        "Ausstellende Stelle",
        ["Human Resources", "Command & Executive Level"],
        key="hr_issuing_department",
    )

    with st.form("hr_document_form"):
        st.subheader("Betroffene Person")
        employee_gender = st.selectbox("Anrede", ["Herr", "Frau"], key="hr_gender")
        employee_name = st.text_input("Name des Mitarbeiters", key="hr_employee")
        employee_role = st.text_input("Dienststellung / Rang", key="hr_role")
        document_date = st.date_input("Ausstellungsdatum", value=date.today(), key="hr_date")

        termination_date = None
        termination_kind = ""
        incident_date = None
        incident_description = ""
        expected_conduct = ""
        suspension_end = None
        suspension_type = ""
        reason_hr = ""
        instructions = ""

        employment_start = document_date
        employment_term = "unbefristet"
        probation_days = 14
        compensation = "gemäß den jeweils geltenden SAMS-Vergütungsregelungen"
        work_schedule = "Die Dienstplanung erfolgt nach den betrieblichen Erfordernissen und den geltenden SAMS-Dienstanweisungen."

        if document_type == "Arbeitsvertrag":
            st.subheader("Angaben zum Beschäftigungsverhältnis")
            employment_start = st.date_input("Beginn des Beschäftigungsverhältnisses", value=date.today(), key="employment_start")
            employment_term = st.selectbox("Vertragsdauer", ["unbefristet", "befristet bis zu einem gesondert festgelegten Datum"])
            probation_days = st.number_input("Probezeit (Tage)", min_value=0, max_value=90, value=14, step=1)
            compensation = st.text_input("Vergütung / Vergütungsregelung", value="gemäß den jeweils geltenden SAMS-Vergütungsregelungen")
            work_schedule = st.text_area("Dienstzeitregelung", value="Die Dienstplanung erfolgt nach den betrieblichen Erfordernissen und den geltenden SAMS-Dienstanweisungen.", height=75)

        elif document_type == "Kündigung":
            st.subheader("Angaben zur Kündigung")
            termination_kind = st.selectbox(
                "Art der Kündigung",
                ["ordentlich", "außerordentlich"],
            )
            termination_date = st.date_input(
                "Beendigungsdatum", value=date.today(), key="termination_date"
            )
            reason_hr = st.text_area("Begründung", height=110)

        elif document_type == "Abmahnung":
            st.subheader("Angaben zum Vorfall")
            incident_date = st.date_input(
                "Datum des Vorfalls", value=date.today(), key="incident_date"
            )
            incident_description = st.text_area(
                "Beschreibung des Vorfalls", height=130
            )
            reason_hr = st.text_area("Einordnung / verletzte Dienstpflicht", height=90)
            expected_conduct = st.text_area(
                "Erwartetes Verhalten", height=90
            )
            instructions = st.text_area("Weitere Anweisungen (optional)", height=70)

        elif document_type == "Suspendierung":
            st.subheader("Angaben zur Suspendierung")
            suspension_type = st.selectbox(
                "Art der Suspendierung",
                ["mit sofortiger Wirkung", "vorläufig"],
            )
            end_choice = st.radio(
                "Dauer",
                ["Bis auf Weiteres", "Bis zu einem festgelegten Datum"],
                horizontal=True,
            )
            if end_choice == "Bis zu einem festgelegten Datum":
                suspension_end = st.date_input(
                    "Enddatum", value=date.today(), key="suspension_end"
                )
            reason_hr = st.text_area("Grund der Maßnahme", height=110)
            instructions = st.text_area(
                "Verbindliche Anweisungen (optional)", height=90
            )

        st.divider()
        st.subheader("Aussteller")
        hr_col1, hr_col2 = st.columns([1, 2])
        hr_issuer_prefix = hr_col1.text_input("Titel des Ausstellers", placeholder="z. B. Dr. med.")
        hr_issuer_name = hr_col2.text_input("Name des Ausstellers")
        hr_issuer_title = st.text_input(
            "Dienststellung des Ausstellers", value="Chief of Medical Service"
        )

        hr_submit = st.form_submit_button("Dokument erstellen", type="primary")

    if hr_submit:
        missing = []
        if not employee_name.strip():
            missing.append("Name des Mitarbeiters")
        if not hr_issuer_name.strip():
            missing.append("Name des Ausstellers")
        if document_type == "Abmahnung" and not incident_description.strip():
            missing.append("Beschreibung des Vorfalls")
        if document_type == "Suspendierung" and not reason_hr.strip():
            missing.append("Grund der Suspendierung")
        if document_type == "Kündigung" and not reason_hr.strip():
            missing.append("Begründung der Kündigung")

        if missing:
            st.error("Bitte ergänze: " + ", ".join(missing) + ".")
        else:
            hr_pdf = build_hr_document(
                document_type=document_type,
                employee_name=employee_name.strip(),
                employee_gender=employee_gender,
                employee_role=employee_role.strip(),
                document_date=document_date,
                issuer_prefix=hr_issuer_prefix.strip(),
                issuer_name=hr_issuer_name.strip(),
                issuer_title=hr_issuer_title.strip(),
                termination_date=termination_date,
                termination_kind=termination_kind,
                reason=reason_hr,
                incident_date=incident_date,
                incident_description=incident_description,
                expected_conduct=expected_conduct,
                suspension_end=suspension_end,
                suspension_type=suspension_type,
                instructions=instructions,
                issuing_department=issuing_department,
                employment_start=employment_start,
                employment_term=employment_term,
                probation_days=int(probation_days),
                compensation=compensation,
                work_schedule=work_schedule,
            )
            safe_name = employee_name.strip().replace(" ", "_")
            st.session_state["sams_hr_pdf"] = hr_pdf
            st.session_state["sams_hr_filename"] = (
                f"SAMS_{document_type}_{safe_name}.pdf"
            )
            st.success(f"{document_type} wurde erstellt.")

    if "sams_hr_pdf" in st.session_state:
        st.download_button(
            "Personal-Dokument herunterladen",
            data=st.session_state["sams_hr_pdf"],
            file_name=st.session_state["sams_hr_filename"],
            mime="application/pdf",
            key="download_hr_document",
        )


    if document_type == "Arbeitsvertrag" and fitz is not None:
        st.divider()
        st.subheader("Arbeitnehmerunterschrift")
        st.caption(
            "Arbeitsvertrag herunterladen, das Unterschriftsfeld im PDF ausfüllen und "
            "das gespeicherte PDF hier wieder hochladen. Die eingetragene Unterschrift "
            "wird anschließend in Mr De Haviland umgewandelt."
        )
        signed_contract = st.file_uploader(
            "Ausgefüllten Arbeitsvertrag hochladen",
            type=["pdf"],
            key="signed_contract_upload",
        )
        if signed_contract is not None and st.button(
            "Unterschrift in Mr De Haviland übernehmen",
            type="primary",
            key="convert_employee_signature",
        ):
            try:
                final_contract = apply_employee_signature_to_pdf(signed_contract.getvalue())
                st.session_state["sams_final_contract"] = final_contract
                st.success("Die Arbeitnehmerunterschrift wurde in Mr De Haviland übernommen.")
            except Exception as exc:
                st.error(str(exc))

        if "sams_final_contract" in st.session_state:
            st.download_button(
                "Finalen Arbeitsvertrag herunterladen",
                data=st.session_state["sams_final_contract"],
                file_name="SAMS_Arbeitsvertrag_final.pdf",
                mime="application/pdf",
                key="download_final_contract",
            )
