import streamlit as st
import requests
import tempfile
from pathlib import Path
from io import BytesIO
from datetime import date
from fpdf import FPDF
from fpdf.enums import XPos, YPos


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


# ============================================================
# STREAMLIT-OBERFLÄCHE
# ============================================================

st.set_page_config(
    page_title="SAMS – Urkunden-Generator",
    page_icon="📜",
    layout="centered",
)

st.title("SAMS – Urkunden-Generator")
st.caption("Erstellung von Beförderungsurkunden")

# Dienstbereich und Rang stehen bewusst außerhalb des Formulars:
# Streamlit aktualisiert abhängige Auswahlfelder dadurch sofort bei Änderungen.
group = st.selectbox("Dienstbereich", list(RANK_GROUPS.keys()))
rank = st.selectbox("Neuer Rang", RANK_GROUPS[group])

# Rechtsgrundlage wird passend zum gewählten Dienstbereich/Rang angezeigt.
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
    issuer_name = issuer_col2.text_input("Name des Ausstellers", value="")
    issuer_title = st.text_input("Dienststellung des Ausstellers", value="Chief of Medical Service")
    reason = st.text_input(
        "Zusätzlicher Text (optional)",
        placeholder="z. B. in Anerkennung besonderer Leistungen",
    )

    submitted = st.form_submit_button("Urkunde generieren", type="primary")

if submitted:
    if not recipient.strip():
        st.error("Bitte gib den Namen des Mitarbeiters ein.")
    elif not issuer_name.strip():
        st.error("Bitte gib den Namen des Ausstellers ein.")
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
        "PDF herunterladen",
        data=st.session_state["sams_pdf"],
        file_name=st.session_state["sams_filename"],
        mime="application/pdf",
    )
