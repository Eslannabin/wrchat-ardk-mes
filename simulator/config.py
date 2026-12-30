"""Configuration globale du simulateur WRCHAT-ARDK."""
from datetime import timedelta, timezone

TZ = timezone(timedelta(hours=1))  # CET (Algérie)
WORK_START_HOUR = 8
WORK_END_HOUR = 16  # 8 h productives / jour (Dimanche -> Jeudi)
WEEKEND_DAYS = {4, 5}  # Python weekday(): Vendredi=4, Samedi=5

WORKSHOPS = [
    {
        "id": "ATELIER-03",
        "zone": "Boumerdès (Centre)",
        "quality": 94.0,
        "capacity": 260,
        "parallel_lines": 2,
        "speed_mult": 1.05,
        "affinities": {"FAB-BOUCLE-140": 1.15, "FAB-COTTON-220": 1.00},
    },
    {
        "id": "ATELIER-02",
        "zone": "Bordj Ménaïel",
        "quality": 90.0,
        "capacity": 300,
        "parallel_lines": 2,
        "speed_mult": 1.00,
        "affinities": {"FAB-BOUCLE-140": 0.90, "FAB-COTTON-220": 1.15},
    },
    {
        "id": "ATELIER-01",
        "zone": "Thénia",
        "quality": 88.0,
        "capacity": 220,
        "parallel_lines": 1,
        "speed_mult": 0.94,
        "affinities": {"FAB-BOUCLE-140": 0.95, "FAB-COTTON-220": 1.05},
    },
    {
        "id": "ATELIER-04",
        "zone": "Khemis El Khechna",
        "quality": 82.0,
        "capacity": 180,
        "parallel_lines": 1,
        "speed_mult": 0.88,
        "affinities": {"FAB-BOUCLE-140": 0.80, "FAB-COTTON-220": 0.95},
    },
]

# (jalon, type de scan, durée nominale en min pour 60 pièces, taux de défaut de base)
WIP_STAGES = [
    ("DECOUPE", "QR", 30, 0.008),
    ("SURJET", "QR", 45, 0.014),
    ("ASSEMBLAGE", "NFC", 70, 0.022),
    ("POSE_SANGLE", "NFC", 35, 0.014),
    ("ACCESSOIRES_NFC", "NFC", 25, 0.016),
    ("FINITIONS", "QR", 35, 0.010),
]

# Catégories alignées sur l'inspection visuelle (Volet 2)
DEFECT_TYPES_BY_STAGE = {
    "DECOUPE": ["fabric_tear", "hole", "misalignment"],
    "SURJET": ["skipped_stitch", "thread_sagging", "fabric_tear"],
    "ASSEMBLAGE": ["broken_stitch", "crooked_seam", "pinched_fabric", "stain"],
    "POSE_SANGLE": ["crooked_seam", "broken_stitch", "stain"],
    "ACCESSOIRES_NFC": ["label_fault", "missing_tag", "nfc_read_error"],
    "FINITIONS": ["stain", "thread_sagging", "label_fault"],
}

OPERATORS = ["Yacine", "Nora", "Hanen", "Karim", "Salma", "Amine"]
NFC_LOCATIONS = ["interieur_col", "poche_interieure", "cote_gauche_bas"]
FABRICS = ["FAB-BOUCLE-140", "FAB-COTTON-220"]
MODELS = [("9CHABIYA C", "9C"), ("HOUDIE ATLAS", "HA")]

QTY_CHOICES = [60, 120, 180, 240, 320, 400]
QTY_WEIGHTS = [0.22, 0.30, 0.22, 0.12, 0.08, 0.06]

SCENARIO_CHOICES = [
    "nominal",
    "bottleneck_wip",
    "quality_spike",
    "scan_gap",
    "capacity_shock",
]
SCENARIO_WEIGHTS = [0.45, 0.22, 0.15, 0.10, 0.08]
