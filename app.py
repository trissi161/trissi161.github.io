import streamlit as st
import requests
from io import BytesIO
from datetime import date
from fpdf import FPDF
from fpdf.enums import XPos, YPos


# ============================================================
# SAMS URKUNDEN-GENERATOR
# ============================================================
# Hier später die öffentliche URL des SAMS-Logos eintragen.
SAMS_LOGO_URL = "HIER_LOGO_URL_EINFUEGEN"

# Optional: URL einer eingescannten Unterschrift eintragen.
# Leer lassen, wenn keine Bildunterschrift verwendet werden soll.
SIGNATURE_URL = ""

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
