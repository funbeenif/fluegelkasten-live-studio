# -*- coding: utf-8 -*-
"""
Siemens NX Open Python-Journal: Orthotrope Balsa-Materialien für K1.03 (v3.0)
=============================================================================
HAW Hamburg · HFL WiSe 2026/27 · Gruppe 5
Kompatibel mit: Siemens NX 2412 Series & Designcenter NX 2606

Legt sechs exakt orientierte orthotrope lokale Materialien im geöffneten
K1.03-Einzelteil (.prt, Variante 1, 51 Körper) an (oder aktualisiert sie bei
erneutem Ausführen) und weist sie allen Volumenkörpern gemäß realer
Holzfaserrichtung zu (für FEM mit CORDM = Absolute -> 1 = X, 2 = Y, 3 = Z):

  1) Balsa_Brett_Orthotrop  -> Layer 10, 20, 25 (Häute, Stege, Testfeld: 12 Körper)
       Faser in X (Längsrichtung): E1 = 2000, E2 = E3 = 100 MPa,
       G12 = G13 = 150, G23 = 50 MPa, nu12 = nu13 = nu23 = 0.30

  2) Balsa_Brett_FaserZ     -> Layer 40 *_Stufe1_Z (Z-Lage der 4-mm-Sperrholzrippe: 1 Körper)
       Faser in Z (vertikal): E3 = 2000, E1 = E2 = 100 MPa,
       G13 = G23 = 150, G12 = 50 MPa, nu12 = 0.30, nu13 = nu23 = 0.015

  3) Balsa_Brett_FaserY     -> Layer 40 übrige Rippen (inkl. Rippe_400_Stufe1_Y: 9 Körper)
       Faser in Y (quer zw. Seitenwänden): E2 = 2000, E1 = E3 = 100 MPa,
       G12 = G23 = 150, G13 = 50 MPa, nu12 = 0.015, nu13 = nu23 = 0.30

  4) Balsa_Leiste_Orthotrop -> Layer 30 (alle 14 Längsstringer 8x8: 14 Körper)
       Faser in X (Längsrichtung): E1 = 3000, E2 = E3 = 100 MPa,
       G12 = G13 = 150, G23 = 50 MPa, nu12 = nu13 = nu23 = 0.30

  5) Balsa_Leiste_FaserY    -> Layer 50 *_Hor_* (8 horiz. Stufenrahmen-Querriegel)
       Faser in Y (quer zw. Seitenwänden): E2 = 3000, E1 = E3 = 100 MPa,
       G12 = G23 = 150, G13 = 50 MPa, nu12 = 0.010, nu13 = nu23 = 0.30

  6) Balsa_Leiste_FaserZ    -> Layer 50 *_Vert_* (7 vert. Stufenrahmen-Pfosten)
       Faser in Z (vertikal): E3 = 3000, E1 = E2 = 100 MPa,
       G13 = G23 = 150, G12 = 50 MPa, nu12 = 0.30, nu13 = nu23 = 0.010

Anwendung in Siemens NX (englische Oberfläche):
  1. Geöffnetes K1.03-Einzelteil (.prt) aktiv lassen (Körper NICHT löschen!)
  2. Menu -> Tools -> Journal -> Play... (Tastenkürzel: Alt+F8)
  3. Diese Datei (nx_k103_balsa_material.py) auswählen -> Run
  4. Kontrolle:
       - Materialien: Tools -> Materials -> Manage Materials (6 lokale Balsa-Materialien)
       - Gesamtmasse: File -> Properties -> Mass -> Sollwert netto ca. 0.0848 kg (84,76 g)
"""

import re
import NXOpen

try:
    import NXOpen.CAE
except Exception:
    pass
try:
    import NXOpen.Fields
except Exception:
    pass
try:
    import NXOpen.PhysMat
except Exception:
    pass


# ============================================================================
# 1. MATERIALDATEN (1:1 abgeglichen mit Auslegung K1.03 v3.0 & Simcenter Nastran)
#    Alle Tensoren sind exakt gedrehte Kopien von Balsa Brett/Leiste für
#    CORDM = Absolute (1=X, 2=Y, 3=Z) -> identische Eigenwerte, positiv definit.
# ============================================================================
MATERIALS = [
    {
        "name": "Balsa_Brett_Orthotrop",
        "category": "Wood",
        "description": (
            "Balsa Brettware K1.03 Faser X (Layer 10/20/25: Haeute, Stege, Testfeld) | "
            "rho=150 kg/m3, E1=2000 MPa, E2=E3=100 MPa, G12=G13=150 MPa, G23=50 MPa, "
            "nu12=nu13=nu23=0.30"
        ),
        "layers": (10, 20, 25),
        "name_contains": None,
        "rho_kg_m3": 150.0,
        "E1_mpa": 2000.0,
        "E2_mpa": 100.0,
        "E3_mpa": 100.0,
        "nu12": 0.30,   # Major Poisson's ratio (nu21 = nu12 * E2/E1 = 0.015)
        "nu13": 0.30,   # Major Poisson's ratio (nu31 = nu13 * E3/E1 = 0.015)
        "nu23": 0.30,   # Querebene (nu32 = nu23 * E3/E2 = 0.30)
        "G12_mpa": 150.0,
        "G13_mpa": 150.0,
        "G23_mpa": 50.0,
        # Optionale Festigkeitskennwerte (werden gesetzt, falls im PropertyTable vorhanden):
        "strength_mpa": {
            "Xt1": 10.0, "Xc1": 10.0,
            "Xt2": 1.0,  "Xc2": 1.0,
            "Xt3": 1.0,  "Xc3": 1.0,
            "S12": 2.0,  "S13": 2.0, "S23": 1.0,
        },
    },
    {
        "name": "Balsa_Brett_FaserZ",
        "category": "Wood",
        "description": (
            "Balsa Brettware K1.03 Faser Z (Layer 40 *_Stufe1_Z: Z-Lage 4-mm-Sperrholzrippe) | "
            "rho=150 kg/m3, E3=2000 MPa, E1=E2=100 MPa, G13=G23=150 MPa, G12=50 MPa, "
            "nu12=0.30, nu13=nu23=0.015"
        ),
        "layers": (40,),
        "name_contains": ("_stufe1_z", "_faserz"),
        "optional": True,
        "rho_kg_m3": 150.0,
        "E1_mpa": 100.0,
        "E2_mpa": 100.0,
        "E3_mpa": 2000.0,
        "nu12": 0.30,   # Querebene X-Y (nu21 = 0.30)
        "nu13": 0.015,  # Major Poisson's ratio (nu31 = 0.30 -> nu13 = 0.30 * 100/2000 = 0.015)
        "nu23": 0.015,  # Major Poisson's ratio (nu32 = 0.30 -> nu23 = 0.30 * 100/2000 = 0.015)
        "G12_mpa": 50.0,
        "G13_mpa": 150.0,
        "G23_mpa": 150.0,
        "strength_mpa": {
            "Xt1": 1.0,  "Xc1": 1.0,
            "Xt2": 1.0,  "Xc2": 1.0,
            "Xt3": 10.0, "Xc3": 10.0,
            "S12": 1.0,  "S13": 2.0, "S23": 2.0,
        },
    },
    {
        "name": "Balsa_Brett_FaserY",
        "category": "Wood",
        "description": (
            "Balsa Brettware K1.03 Faser Y (Layer 40: alle 9 Rippen quer zw. Stegen) | "
            "rho=150 kg/m3, E2=2000 MPa, E1=E3=100 MPa, G12=G23=150 MPa, G13=50 MPa, "
            "nu12=0.015, nu13=nu23=0.30"
        ),
        "layers": (40,),
        "name_contains": None,
        "rho_kg_m3": 150.0,
        "E1_mpa": 100.0,
        "E2_mpa": 2000.0,
        "E3_mpa": 100.0,
        "nu12": 0.015,  # Major Poisson's ratio (nu21 = 0.30 -> nu12 = 0.30 * 100/2000 = 0.015)
        "nu13": 0.30,   # Querebene X-Z (nu31 = 0.30)
        "nu23": 0.30,   # Faser Y -> Z (nu32 = 0.30 * 100/2000 = 0.015)
        "G12_mpa": 150.0,
        "G13_mpa": 50.0,
        "G23_mpa": 150.0,
        "strength_mpa": {
            "Xt1": 1.0,  "Xc1": 1.0,
            "Xt2": 10.0, "Xc2": 10.0,
            "Xt3": 1.0,  "Xc3": 1.0,
            "S12": 2.0,  "S13": 1.0, "S23": 2.0,
        },
    },
    {
        "name": "Balsa_Leiste_Orthotrop",
        "category": "Wood",
        "description": (
            "Balsa Leistenware 8x8 mm K1.03 Faser X (Layer 30: 14 Laengsstringer) | "
            "rho=150 kg/m3, E1=3000 MPa, E2=E3=100 MPa, G12=G13=150 MPa, G23=50 MPa, "
            "nu12=nu13=nu23=0.30"
        ),
        "layers": (30,),
        "name_contains": None,
        "rho_kg_m3": 150.0,
        "E1_mpa": 3000.0,
        "E2_mpa": 100.0,
        "E3_mpa": 100.0,
        "nu12": 0.30,   # Major Poisson's ratio (nu21 = nu12 * E2/E1 = 0.010)
        "nu13": 0.30,   # Major Poisson's ratio (nu31 = nu13 * E3/E1 = 0.010)
        "nu23": 0.30,   # Querebene (nu32 = nu23 * E3/E2 = 0.30)
        "G12_mpa": 150.0,
        "G13_mpa": 150.0,
        "G23_mpa": 50.0,
        "strength_mpa": {
            "Xt1": 10.0, "Xc1": 10.0,
            "Xt2": 1.0,  "Xc2": 1.0,
            "Xt3": 1.0,  "Xc3": 1.0,
            "S12": 2.0,  "S13": 2.0, "S23": 1.0,
        },
    },
    {
        "name": "Balsa_Leiste_FaserY",
        "category": "Wood",
        "description": (
            "Balsa Leistenware 8x8 mm K1.03 Faser Y (Layer 50 *_Hor_*: 10 Querriegel) | "
            "rho=150 kg/m3, E2=3000 MPa, E1=E3=100 MPa, G12=G23=150 MPa, G13=50 MPa, "
            "nu12=0.010, nu13=nu23=0.30"
        ),
        "layers": (50,),
        "name_contains": ("_hor_",),
        "rho_kg_m3": 150.0,
        "E1_mpa": 100.0,
        "E2_mpa": 3000.0,
        "E3_mpa": 100.0,
        "nu12": 0.010,  # Major Poisson's ratio (nu21 = 0.30 -> nu12 = 0.30 * 100/3000 = 0.010)
        "nu13": 0.30,   # Querebene X-Z (nu31 = 0.30)
        "nu23": 0.30,   # Faser Y -> Z (nu32 = 0.30 * 100/3000 = 0.010)
        "G12_mpa": 150.0,
        "G13_mpa": 50.0,
        "G23_mpa": 150.0,
        "strength_mpa": {
            "Xt1": 1.0,  "Xc1": 1.0,
            "Xt2": 10.0, "Xc2": 10.0,
            "Xt3": 1.0,  "Xc3": 1.0,
            "S12": 2.0,  "S13": 1.0, "S23": 2.0,
        },
    },
    {
        "name": "Balsa_Leiste_FaserZ",
        "category": "Wood",
        "description": (
            "Balsa Leistenware 8x8 mm K1.03 Faser Z (Layer 50 *_Vert_*: 7 vert. Pfosten) | "
            "rho=150 kg/m3, E3=3000 MPa, E1=E2=100 MPa, G13=G23=150 MPa, G12=50 MPa, "
            "nu12=0.30, nu13=nu23=0.010"
        ),
        "layers": (50,),
        "name_contains": ("_vert_",),
        "rho_kg_m3": 150.0,
        "E1_mpa": 100.0,
        "E2_mpa": 100.0,
        "E3_mpa": 3000.0,
        "nu12": 0.30,   # Querebene X-Y (nu21 = 0.30)
        "nu13": 0.010,  # Major Poisson's ratio (nu31 = 0.30 -> nu13 = 0.30 * 100/3000 = 0.010)
        "nu23": 0.010,  # Major Poisson's ratio (nu32 = 0.30 -> nu23 = 0.30 * 100/3000 = 0.010)
        "G12_mpa": 50.0,
        "G13_mpa": 150.0,
        "G23_mpa": 150.0,
        "strength_mpa": {
            "Xt1": 1.0,  "Xc1": 1.0,
            "Xt2": 1.0,  "Xc2": 1.0,
            "Xt3": 10.0, "Xc3": 10.0,
            "S12": 1.0,  "S13": 2.0, "S23": 2.0,
        },
    },
]

# Schlüsselwörter, die beim dynamischen PropertyTable-Abgleich ausgeschlossen werden
# (verhindert Verwechslung mit komplexen, temperatur- oder druckabhängigen Feldern)
EXCLUDE_TOKENS = (
    "complex", "temppress", "temperature", "pressure", "damping", "loss", "imag",
    "thermal", "expan", "conduct", "specific", "secant", "tangent",
    "plastic", "fatigue", "creep", "acoustic", "magnetic", "electric",
    "hardening", "yield", "strain", "energy", "cost", "weight", "visco",
    "flexural", "buckling",
)

# Exakte Kandidatenlisten für NX 12 bis NX 2412 / Designcenter NX 2606
EXACT_CANDIDATES = {
    "rho": [
        "MassDensity", "MassDensityConstant", "DensityConstant", "Density",
    ],
    "E1": [
        "YoungsModulus",
        "YoungsModulus1Constant", "YoungsModulusE1Constant", "YoungsModulus11Constant",
        "YoungsModulusXConstant", "YoungsModulusXXConstant",
        "YoungsModulusConstant1", "YoungsModulusConstantE1", "YoungsModulusConstantX",
        "YoungsModulus1", "YoungsModulusE1", "YoungsModulus11",
        "YoungsModulusX", "YoungsModulusXX",
        "ElasticModulus1Constant", "ElasticModulus1", "E1Constant", "E1",
    ],
    "E2": [
        "YoungsModulus2",
        "YoungsModulus2Constant", "YoungsModulusE2Constant", "YoungsModulus22Constant",
        "YoungsModulusYConstant", "YoungsModulusYYConstant",
        "YoungsModulusConstant2", "YoungsModulusConstantE2", "YoungsModulusConstantY",
        "YoungsModulusE2", "YoungsModulus22",
        "YoungsModulusY", "YoungsModulusYY",
        "ElasticModulus2Constant", "ElasticModulus2", "E2Constant", "E2",
    ],
    "E3": [
        "YoungsModulus3",
        "YoungsModulus3Constant", "YoungsModulusE3Constant", "YoungsModulus33Constant",
        "YoungsModulusZConstant", "YoungsModulusZZConstant",
        "YoungsModulusConstant3", "YoungsModulusConstantE3", "YoungsModulusConstantZ",
        "YoungsModulusE3", "YoungsModulus33",
        "YoungsModulusZ", "YoungsModulusZZ",
        "ElasticModulus3Constant", "ElasticModulus3", "E3Constant", "E3",
    ],
    "nu12": [
        "PoissonsRatio",
        "PoissonsRatio12Constant", "PoissonsRatioNU12Constant", "PoissonsRatioXYConstant",
        "PoissonsRatioConstant12", "PoissonsRatioConstantNU12", "PoissonsRatioConstantXY",
        "PoissonsRatio12", "PoissonsRatioNU12", "PoissonsRatioXY",
        "NU12Constant", "Nu12Constant", "NU12", "Nu12",
    ],
    "nu21": [
        "PoissonsRatio21Constant", "PoissonsRatioNU21Constant", "PoissonsRatioYXConstant",
        "PoissonsRatioConstant21", "PoissonsRatioConstantNU21", "PoissonsRatioConstantYX",
        "PoissonsRatio21", "PoissonsRatioNU21", "PoissonsRatioYX",
        "NU21Constant", "Nu21Constant", "NU21", "Nu21",
    ],
    "nu13": [
        "PoissonsRatio3",
        "PoissonsRatio13Constant", "PoissonsRatioNU13Constant", "PoissonsRatioXZConstant",
        "PoissonsRatioConstant13", "PoissonsRatioConstantNU13", "PoissonsRatioConstantXZ",
        "PoissonsRatio13", "PoissonsRatioNU13", "PoissonsRatioXZ",
        "NU13Constant", "Nu13Constant", "NU13", "Nu13",
    ],
    "nu31": [
        "PoissonsRatio31Constant", "PoissonsRatioNU31Constant", "PoissonsRatioZXConstant",
        "PoissonsRatioConstant31", "PoissonsRatioConstantNU31", "PoissonsRatioConstantZX",
        "PoissonsRatio31", "PoissonsRatioNU31", "PoissonsRatioZX",
        "NU31Constant", "Nu31Constant", "NU31", "Nu31",
    ],
    "nu23": [
        "PoissonsRatio2",
        "PoissonsRatio23Constant", "PoissonsRatioNU23Constant", "PoissonsRatioYZConstant",
        "PoissonsRatioConstant23", "PoissonsRatioConstantNU23", "PoissonsRatioConstantYZ",
        "PoissonsRatio23", "PoissonsRatioNU23", "PoissonsRatioYZ",
        "NU23Constant", "Nu23Constant", "NU23", "Nu23",
    ],
    "nu32": [
        "PoissonsRatio32Constant", "PoissonsRatioNU32Constant", "PoissonsRatioZYConstant",
        "PoissonsRatioConstant32", "PoissonsRatioConstantNU32", "PoissonsRatioConstantZY",
        "PoissonsRatio32", "PoissonsRatioNU32", "PoissonsRatioZY",
        "NU32Constant", "Nu32Constant", "NU32", "Nu32",
    ],
    "G12": [
        "ShearModulus",
        "ShearModulus12Constant", "ShearModulusG12Constant", "ShearModulusXYConstant",
        "ShearModulusConstant12", "ShearModulusConstantG12", "ShearModulusConstantXY",
        "ShearModulus12", "ShearModulusG12", "ShearModulusXY",
        "G12Constant", "G12",
    ],
    "G13": [
        "ShearModulus2",
        "ShearModulus13Constant", "ShearModulusG13Constant", "ShearModulusXZConstant",
        "ShearModulusConstant13", "ShearModulusConstantG13", "ShearModulusConstantXZ",
        "ShearModulus13", "ShearModulusG13", "ShearModulusXZ",
        "G13Constant", "G13",
    ],
    "G23": [
        "ShearModulus3",
        "ShearModulus23Constant", "ShearModulusG23Constant", "ShearModulusYZConstant",
        "ShearModulusConstant23", "ShearModulusConstantG23", "ShearModulusConstantYZ",
        "ShearModulus23", "ShearModulusG23", "ShearModulusYZ",
        "G23Constant", "G23",
    ],
    "Xt1": [
        "TensileStressLimit1", "TensileStressLimitX", "TensileStressLimit11",
        "TensileStrength1", "TensileStrengthX", "TensionStressLimit1",
        "StrengthLimitTension1", "UltimateTensileStrength1",
    ],
    "Xc1": [
        "CompressiveStressLimit1", "CompressiveStressLimitX", "CompressiveStressLimit11",
        "CompressiveStrength1", "CompressiveStrengthX", "CompressionStressLimit1",
        "StrengthLimitCompression1",
    ],
    "Xt2": [
        "TensileStressLimit2", "TensileStressLimitY", "TensileStressLimit22",
        "TensileStrength2", "TensileStrengthY", "TensionStressLimit2",
        "StrengthLimitTension2", "UltimateTensileStrength2",
    ],
    "Xc2": [
        "CompressiveStressLimit2", "CompressiveStressLimitY", "CompressiveStressLimit22",
        "CompressiveStrength2", "CompressiveStrengthY", "CompressionStressLimit2",
        "StrengthLimitCompression2",
    ],
    "Xt3": [
        "TensileStressLimit3", "TensileStressLimitZ", "TensileStressLimit33",
        "TensileStrength3", "TensileStrengthZ", "TensionStressLimit3",
        "StrengthLimitTension3", "UltimateTensileStrength3",
    ],
    "Xc3": [
        "CompressiveStressLimit3", "CompressiveStressLimitZ", "CompressiveStressLimit33",
        "CompressiveStrength3", "CompressiveStrengthZ", "CompressionStressLimit3",
        "StrengthLimitCompression3",
    ],
    "S12": [
        "MaxInPlaneShearStress",
        "ShearStressLimit12", "ShearStressLimitXY", "ShearStrength12",
        "ShearStrengthXY", "StrengthLimitShear12",
    ],
    "S13": [
        "ShearStress13",
        "ShearStressLimit13", "ShearStressLimitXZ", "ShearStrength13",
        "ShearStrengthXZ", "StrengthLimitShear13",
    ],
    "S23": [
        "ShearStress23",
        "ShearStressLimit23", "ShearStressLimitYZ", "ShearStrength23",
        "ShearStrengthYZ", "StrengthLimitShear23",
    ],
}

# Regex-Fallback auf normalisierten Property-Namen (nur Buchstaben & Ziffern, klein)
REGEX_FALLBACKS = {
    "rho":  r"^(mass)?density(constant)?$",
    "E1":   r"^((youngs|elastic|elasticity)modulus|modulusofelasticity)(constant)?(e?1|e?11|xx?)(constant)?$",
    "E2":   r"^((youngs|elastic|elasticity)modulus|modulusofelasticity)(constant)?(e?2|e?22|yy?)(constant)?$",
    "E3":   r"^((youngs|elastic|elasticity)modulus|modulusofelasticity)(constant)?(e?3|e?33|zz?)(constant)?$",
    "nu12": r"^(poissons?ratio(constant)?(nu)?|nu)(12|xy)(constant)?$",
    "nu21": r"^(poissons?ratio(constant)?(nu)?|nu)(21|yx)(constant)?$",
    "nu13": r"^(poissons?ratio(constant)?(nu)?|nu)(13|xz)(constant)?$",
    "nu31": r"^(poissons?ratio(constant)?(nu)?|nu)(31|zx)(constant)?$",
    "nu23": r"^(poissons?ratio(constant)?(nu)?|nu)(23|yz)(constant)?$",
    "nu32": r"^(poissons?ratio(constant)?(nu)?|nu)(32|zy)(constant)?$",
    "G12":  r"^(shearmodulus(constant)?g?|g)(12|xy)(constant)?$",
    "G13":  r"^(shearmodulus(constant)?g?|g)(13|xz)(constant)?$",
    "G23":  r"^(shearmodulus(constant)?g?|g)(23|yz)(constant)?$",
}


# ============================================================================
# 2. PHYSIK- & EINHEITEN-HELFER
# ============================================================================
def check_positive_definite(spec):
    """Prüft die thermodynamische Positiv-Definitheit des 3D-Nachgiebigkeitstensors (Nastran MAT8/MAT9ORT)."""
    e1, e2, e3 = spec["E1_mpa"], spec["E2_mpa"], spec["E3_mpa"]
    nu12, nu13, nu23 = spec["nu12"], spec["nu13"], spec["nu23"]
    nu21 = nu12 * e2 / e1
    nu31 = nu13 * e3 / e1
    nu32 = nu23 * e3 / e2
    d12 = 1.0 - nu12 * nu21
    d13 = 1.0 - nu13 * nu31
    d23 = 1.0 - nu23 * nu32
    delta = 1.0 - nu12 * nu21 - nu23 * nu32 - nu13 * nu31 - 2.0 * nu21 * nu32 * nu13
    if not (e1 > 0 and e2 > 0 and e3 > 0 and spec["G12_mpa"] > 0 and spec["G13_mpa"] > 0 and spec["G23_mpa"] > 0):
        raise ValueError(f"{spec['name']}: Alle Moduln müssen > 0 sein.")
    if not (d12 > 0 and d13 > 0 and d23 > 0 and delta > 0):
        raise ValueError(
            f"{spec['name']}: Orthotroper Tensor nicht positiv definit (delta={delta:.4f})."
        )
    return {"nu21": nu21, "nu31": nu31, "nu32": nu32, "delta": delta}


def find_unit(work_part, exact_names, abbr_hints, measure_hints):
    """Sucht eine NXOpen.Unit robust über Name, Abkürzung und Messgröße."""
    uc = work_part.UnitCollection
    for name in exact_names:
        try:
            u = uc.FindObject(name)
            if u is not None:
                return u
        except Exception:
            pass

    abbr_set = {a.lower() for a in abbr_hints}
    meas_set = {m.lower() for m in measure_hints}
    name_low = {n.lower() for n in exact_names}
    for u in uc:
        u_name = (getattr(u, "Name", "") or "").lower()
        u_abbr = (getattr(u, "Abbreviation", "") or "").lower()
        u_meas = (getattr(u, "MeasureName", "") or "").lower()
        if u_name in name_low:
            return u
        if u_abbr in abbr_set and (not meas_set or any(m in u_meas for m in meas_set)):
            return u
    return None


def resolve_orthotropic_type():
    """Ermittelt den exakten Enum-Wert für 3D-Orthotropie aus NXOpen.PhysicalMaterial.Type."""
    t_enum = NXOpen.PhysicalMaterial.Type
    for name in ("Orthotropic", "Orthotropic3d", "Orthotropic3D"):
        if hasattr(t_enum, name):
            return getattr(t_enum, name), name
    candidates = [a for a in dir(t_enum) if "orthotrop" in a.lower()]
    if candidates:
        return getattr(t_enum, candidates[0]), candidates[0]
    avail = [a for a in dir(t_enum) if not a.startswith("_")]
    raise RuntimeError(
        f"Kein Orthotrop-Typ in NXOpen.PhysicalMaterial.Type gefunden. Verfügbar: {avail}"
    )


def find_existing_material(mat_mgr, mat_name):
    """Sucht ein bereits vorhandenes lokales PhysicalMaterial anhand des Namens."""
    for m in mat_mgr:
        try:
            if m.Name == mat_name:
                return m
        except Exception:
            pass
    try:
        return mat_mgr.FindObject(f"PhysicalMaterial[{mat_name}]")
    except Exception:
        return None


# ============================================================================
# 3. PROPERTY-TABLE-INTROSPEKTION & WERTSETZUNG
# ============================================================================
def _norm_key(key):
    return re.sub(r"[^a-z0-9]", "", key.lower())


def list_property_names(prop_table):
    """Liest alle internen Property-Schlüssel eines NXOpen.CAE.PropertyTable aus."""
    names = []
    try:
        cnt = prop_table.GetPropertyCount()
        for i in range(cnt):
            names.append(prop_table.GetPropertyNameByIndex(i))
    except Exception:
        pass
    return names


def match_property_key(prop_names, logical_id, used_keys):
    """Findet den passenden internen NX-Property-Schlüssel (NX 12 bis NX 2412+)."""
    norm_to_orig = {}
    for orig in prop_names:
        if orig in used_keys:
            continue
        nk = _norm_key(orig)
        if any(tok in nk for tok in EXCLUDE_TOKENS):
            continue
        norm_to_orig.setdefault(nk, orig)

    # 1. Bevorzugt exakte Treffer in Prioritätsreihenfolge (*Constant vor Basisname)
    for cand in EXACT_CANDIDATES.get(logical_id, []):
        nc = _norm_key(cand)
        if nc in norm_to_orig:
            return norm_to_orig[nc]

    # 2. Regex-Fallback auf normalisierten Namen (*Constant bevorzugt)
    pat = REGEX_FALLBACKS.get(logical_id)
    if pat:
        rx = re.compile(pat)
        hits = [orig for nk, orig in norm_to_orig.items() if rx.match(nk)]
        if hits:
            hits.sort(key=lambda s: (0 if "constant" in s.lower() else 1, len(s)))
            return hits[0]

    return None


def _update_expression(work_part, expr, val_str, unit):
    """Aktualisiert eine bestehende NX-Expression mit oder ohne Einheit."""
    if unit is not None:
        try:
            work_part.Expressions.EditWithUnits(expr, unit, val_str)
            return
        except Exception:
            pass
    try:
        work_part.Expressions.Edit(expr, val_str)
        return
    except Exception:
        pass
    try:
        expr.RightHandSide = val_str
        return
    except Exception:
        pass
    null_unit = getattr(NXOpen.Unit, "Null", None)
    work_part.Expressions.EditWithUnits(expr, null_unit, val_str)


def _create_system_expression(work_part, val_str, unit):
    """Erzeugt eine System-Expression mit oder ohne Einheit."""
    if unit is not None:
        return work_part.Expressions.CreateSystemExpressionWithUnits(val_str, unit)
    try:
        return work_part.Expressions.CreateSystemExpression(val_str)
    except Exception:
        null_unit = getattr(NXOpen.Unit, "Null", None)
        return work_part.Expressions.CreateSystemExpressionWithUnits(val_str, null_unit)


def set_property_value(work_part, prop_table, prop_name, value, unit):
    """Setzt einen Skalarwert robust im Material-PropertyTable (ScalarFieldWrapper / ScalarWithData / Double)."""
    val_str = f"{float(value):g}"
    last_err = None

    # Pfad 1a: Vorhandenen ScalarFieldWrapper abrufen (Standard in NX 12 - NX 2412+)
    wrapper = None
    try:
        wrapper = prop_table.GetScalarFieldWrapperPropertyValue(prop_name)
    except Exception as exc:
        last_err = exc

    if wrapper is not None:
        try:
            expr = None
            try:
                expr = wrapper.GetExpression()
            except Exception:
                expr = None
            if expr is not None:
                _update_expression(work_part, expr, val_str, unit)
            else:
                expr = _create_system_expression(work_part, val_str, unit)
            wrapper.SetExpression(expr)
            prop_table.SetScalarFieldWrapperPropertyValue(prop_name, wrapper)
            return True, "ScalarFieldWrapper"
        except Exception as exc:
            last_err = exc

    # Pfad 1b: Neuen ScalarFieldWrapper über FieldManager anlegen (für noch leere Felder)
    if hasattr(work_part, "FieldManager"):
        try:
            expr = _create_system_expression(work_part, val_str, unit)
            new_wrapper = work_part.FieldManager.CreateScalarFieldWrapperWithExpression(expr)
            prop_table.SetScalarFieldWrapperPropertyValue(prop_name, new_wrapper)
            return True, "NewScalarFieldWrapper"
        except Exception as exc:
            last_err = exc

    # Pfad 2: BaseScalarWithData (Fallback für direkte Skalar-Felder)
    null_unit = getattr(NXOpen.Unit, "Null", None)
    u_arg = unit if unit is not None else null_unit
    for v_arg in (float(value), val_str):
        try:
            prop_table.SetBaseScalarWithDataPropertyValue(prop_name, v_arg, u_arg)
            return True, "BaseScalarWithData"
        except Exception as exc:
            last_err = exc

    # Pfad 3: Reiner Double-Wert (Fallback für dimensionslose Felder)
    try:
        prop_table.SetDoublePropertyValue(prop_name, float(value))
        return True, "Double"
    except Exception as exc:
        last_err = exc

    return False, str(last_err)


# ============================================================================
# 4. MATERIAL ANLEGEN / AKTUALISIEREN
# ============================================================================
def upsert_orthotropic_material(work_part, spec, ortho_type, unit_density, unit_stress, lw):
    """Legt ein orthotropes lokales Material an oder aktualisiert es und gibt das PhysicalMaterial zurück."""
    derived = check_positive_definite(spec)
    mat_mgr = work_part.MaterialManager.PhysicalMaterials
    existing = find_existing_material(mat_mgr, spec["name"])

    if existing is not None:
        get_mt = getattr(existing, "GetMaterialType", None)
        existing_type = get_mt() if callable(get_mt) else getattr(existing, "MaterialType", None)
        if existing_type is not None and existing_type != ortho_type:
            lw.WriteLine(
                f"  ! WARNUNG: Bestehendes Material '{spec['name']}' hat Typ {existing_type} "
                f"(statt Orthotrop). Bitte ggf. unter Tools -> Materials -> Manage Materials löschen "
                f"und das Journal erneut ausführen."
            )
        mat_builder = mat_mgr.CreatePhysicalMaterialEditBuilder(existing)
        mode_lbl = "aktualisiert"
    else:
        mat_builder = mat_mgr.CreatePhysicalMaterialBuilder(ortho_type)
        mat_builder.ItemName = spec["name"]
        mode_lbl = "neu angelegt"

    set_log = []
    missing_core = []
    all_prop_names = []

    try:
        try:
            mat_builder.ItemDescription = spec["description"]
        except Exception:
            pass

        prop_table = mat_builder.ItemPropertyTable
        all_prop_names = list_property_names(prop_table)

        try:
            prop_table.SetStringPropertyValue("Category", spec["category"])
        except Exception:
            pass

        used_keys = set()

        # Kern-Kenngrößen: Dichte, E1/E2/E3, G12/G13/G23
        core_items = [
            ("rho", spec["rho_kg_m3"], unit_density, "kg/m³"),
            ("E1",  spec["E1_mpa"],    unit_stress,  "MPa"),
            ("E2",  spec["E2_mpa"],    unit_stress,  "MPa"),
            ("E3",  spec["E3_mpa"],    unit_stress,  "MPa"),
            ("G12", spec["G12_mpa"],   unit_stress,  "MPa"),
            ("G13", spec["G13_mpa"],   unit_stress,  "MPa"),
            ("G23", spec["G23_mpa"],   unit_stress,  "MPa"),
        ]
        for lid, val, u_obj, u_txt in core_items:
            key = match_property_key(all_prop_names, lid, used_keys)
            if key is None:
                missing_core.append(lid)
                continue
            ok, method = set_property_value(work_part, prop_table, key, val, u_obj)
            if ok:
                used_keys.add(key)
                set_log.append(f"  - {lid:<4} = {val:g} {u_txt:<5}  -> {key} ({method})")
            else:
                missing_core.append(f"{lid} [Fehler bei '{key}': {method}]")

        # PoissonsRatioType auslesen (NX-Standard: 0 = Major NU12/NU13/NU23, 1 = Minor NU21/NU31/NU32)
        pr_type = None
        if "PoissonsRatioType" in all_prop_names:
            try:
                pr_type = prop_table.GetIntegerPropertyValue("PoissonsRatioType")
            except Exception:
                pr_type = None
        use_minor_on_generic = (pr_type == 1)
        if pr_type is not None:
            pr_lbl = "Minor (NU21/NU31/NU32)" if use_minor_on_generic else "Major (NU12/NU13/NU23)"
            set_log.append(f"  - PoissonsRatioType = {pr_type} ({pr_lbl})")

        # Querkontraktionszahlen: automatisch passend zu PoissonsRatioType bzw. NX-Schlüsselnamen
        nu_pairs = [
            (("nu12", spec["nu12"]), ("nu21", derived["nu21"])),
            (("nu13", spec["nu13"]), ("nu31", derived["nu31"])),
            (("nu23", spec["nu23"]), ("nu32", derived["nu32"])),
        ]
        for (maj_id, maj_val), (min_id, min_val) in nu_pairs:
            key_maj = match_property_key(all_prop_names, maj_id, used_keys)
            if key_maj is not None:
                is_generic_nx = key_maj in ("PoissonsRatio", "PoissonsRatio2", "PoissonsRatio3")
                lbl_id = min_id if (is_generic_nx and use_minor_on_generic) else maj_id
                val_use = min_val if (is_generic_nx and use_minor_on_generic) else maj_val
                ok, method = set_property_value(work_part, prop_table, key_maj, val_use, None)
                if ok:
                    used_keys.add(key_maj)
                    set_log.append(f"  - {lbl_id:<4} = {val_use:g} -      -> {key_maj} ({method})")
                    continue
            key_min = match_property_key(all_prop_names, min_id, used_keys)
            if key_min is not None:
                ok, method = set_property_value(work_part, prop_table, key_min, min_val, None)
                if ok:
                    used_keys.add(key_min)
                    set_log.append(f"  - {min_id:<4} = {min_val:g} -      -> {key_min} ({method})")
                    continue
            missing_core.append(f"{maj_id}/{min_id}")

        # Optionale Festigkeitsgrenzen (falls im NX-Materialdialog vorhanden)
        opt_count = 0
        for s_id, s_val in spec.get("strength_mpa", {}).items():
            key = match_property_key(all_prop_names, s_id, used_keys)
            if key is not None:
                ok, _ = set_property_value(work_part, prop_table, key, s_val, unit_stress)
                if ok:
                    used_keys.add(key)
                    opt_count += 1

        committed = mat_builder.Commit()
    finally:
        mat_builder.Destroy()

    phys_mat = committed if (committed is not None and hasattr(committed, "AssignObjects")) else None
    if phys_mat is None:
        phys_mat = find_existing_material(mat_mgr, spec["name"])
    if phys_mat is None:
        raise RuntimeError(f"Material '{spec['name']}' konnte nach Commit() nicht gefunden werden.")

    lw.WriteLine(f"[{spec['name']}] {mode_lbl} (3D-Stabilität delta = {derived['delta']:.4f} > 0):")
    for line in set_log:
        lw.WriteLine(line)
    if opt_count > 0:
        lw.WriteLine(f"  - Festigkeitsgrenzen: {opt_count} optionale Kennwerte gesetzt.")
    if missing_core:
        lw.WriteLine(f"  ! WARNUNG - Nicht gesetzte Kernwerte: {', '.join(missing_core)}")
        mech_keys = [
            k for k in all_prop_names
            if any(w in k.lower() for w in ("dens", "young", "elast", "poiss", "shear", "modul", "nu", "g1", "g2", "e1", "e2", "e3"))
        ]
        lw.WriteLine(f"  ! Verfügbare Mechanik-Schlüssel in NX ({len(mech_keys)}): {', '.join(mech_keys[:40])}")

    return phys_mat, missing_core


# ============================================================================
# 5. HAUPTPROGRAMM
# ============================================================================
def main():
    the_session = NXOpen.Session.GetSession()
    work_part = the_session.Parts.Work
    lw = the_session.ListingWindow
    lw.Open()

    if work_part is None:
        lw.WriteLine("FEHLER: Bitte zuerst das K1.03-Einzelteil (.prt) in Siemens NX öffnen!")
        return

    lw.WriteLine("=== Weise orthotrope Balsa-Materialien für K1.03 (v3.0, X/Y/Z-Faser) zu ===")

    unit_density = find_unit(
        work_part,
        exact_names=["KilogramPerCubicMeter", "kg_per_m3"],
        abbr_hints=["kg/m^3", "kg/m³", "kg/m3"],
        measure_hints=["mass density", "density"],
    )
    unit_stress = find_unit(
        work_part,
        exact_names=["MegaPascal", "NewtonPerSquareMilliMeter", "MPa", "N_per_mm2"],
        abbr_hints=["MPa", "N/mm^2", "N/mm²", "N/mm2"],
        measure_hints=["stress", "pressure"],
    )
    if unit_density is None or unit_stress is None:
        lw.WriteLine(
            f"FEHLER: Benötigte metrische Einheiten nicht gefunden "
            f"(Density={unit_density}, Stress={unit_stress}). Ist die Datei metrisch (mm)?"
        )
        return

    ortho_type, ortho_type_name = resolve_orthotropic_type()
    lw.WriteLine(f"Materialtyp: NXOpen.PhysicalMaterial.Type.{ortho_type_name}")
    lw.WriteLine(
        f"Einheiten:   Dichte = {getattr(unit_density, 'Name', str(unit_density))}, "
        f"Moduln = {getattr(unit_stress, 'Name', str(unit_stress))}"
    )

    mark_id = the_session.SetUndoMark(
        NXOpen.Session.MarkVisibility.Visible,
        "K1.03 Balsa-Materialien v3.0 (X/Y/Z) zuweisen"
    )

    # Alle Volumenkörper nach Layer gruppieren (unabhängig von aktueller Layer-Sichtbarkeit)
    bodies_by_layer = {}
    for body in work_part.Bodies:
        try:
            if not body.IsSolidBody:
                continue
            lyr = int(body.Layer)
            bodies_by_layer.setdefault(lyr, []).append(body)
        except Exception:
            pass

    known_layers = set()
    assigned_ids = set()
    total_assigned = 0
    active_mats = 0
    any_missing = False

    for spec in MATERIALS:
        tokens = spec.get("name_contains")
        target_bodies = []
        layer_summary = []
        for lyr in spec["layers"]:
            known_layers.add(lyr)
            grp = bodies_by_layer.get(lyr, [])
            matched = []
            for b in grp:
                if id(b) in assigned_ids:
                    continue
                if tokens:
                    bname = (getattr(b, "Name", "") or "").lower()
                    if not any(tok in bname for tok in tokens):
                        continue
                matched.append(b)
                assigned_ids.add(id(b))
            target_bodies.extend(matched)
            tag = f"L{lyr}({','.join(tokens)}):{len(matched)}" if tokens else f"L{lyr}:{len(matched)}"
            layer_summary.append(tag)

        if not target_bodies and spec.get("optional"):
            lw.WriteLine(
                f"[{spec['name']}] übersprungen (optional, kein passender Körper auf Layer {spec['layers']})."
            )
            continue

        phys_mat, missing = upsert_orthotropic_material(
            work_part, spec, ortho_type, unit_density, unit_stress, lw
        )
        if missing:
            any_missing = True

        if target_bodies:
            phys_mat.AssignObjects(target_bodies)
            total_assigned += len(target_bodies)
            active_mats += 1
            lw.WriteLine(
                f"  -> Zugewiesen an {len(target_bodies)} Volumenkörper ({', '.join(layer_summary)})."
            )
        else:
            any_missing = True
            lw.WriteLine(
                f"  ! WARNUNG: Keine Volumenkörper für '{spec['name']}' "
                f"(Layer {spec['layers']}, Filter={tokens}) gefunden."
            )

    unassigned_known = []
    for lyr in sorted(known_layers):
        for b in bodies_by_layer.get(lyr, []):
            if id(b) not in assigned_ids:
                unassigned_known.append(f"L{lyr}:{getattr(b, 'Name', '?')}")
    if unassigned_known:
        any_missing = True
        lw.WriteLine(f"  ! WARNUNG - Nicht zugewiesene Körper auf bekannten Layern: {', '.join(unassigned_known)}")

    other_layers = {lyr: len(b) for lyr, b in sorted(bodies_by_layer.items()) if lyr not in known_layers}
    if other_layers:
        lw.WriteLine(f"Hinweis: Übersprungene Volumenkörper auf anderen Layern: {other_layers}")

    the_session.UpdateManager.DoUpdate(mark_id)

    lw.WriteLine("--------------------------------------------------------------")
    if not any_missing and total_assigned in (51, 52):
        lw.WriteLine(
            f"FERTIG! Alle {total_assigned} Volumenkörper haben ihre exakt orientierten "
            f"Balsa-Materialien ({active_mats} Materialien, X/Y/Z) erhalten."
        )
    else:
        lw.WriteLine(f"ABGESCHLOSSEN: {total_assigned} Volumenkörper zugewiesen (bitte Hinweise oben prüfen).")
    lw.WriteLine(f"Kontrolle Materialien: Tools -> Materials -> Manage Materials ({active_mats} lokale Materialien)")
    lw.WriteLine("Kontrolle CAD-Masse:   File -> Properties -> Mass (Soll netto v3.0: 0.0848 kg = 84,76 g)")
    lw.WriteLine(f"Hinweis FEM (Pre/Post): Alle {active_mats} PSOLID-Collectors auf CORDM = Absolute setzen (X/Y/Z ist im Material codiert).")


def get_unload_option(dummy):
    return NXOpen.Session.LibraryUnloadOption.Immediately


if __name__ == "__main__":
    main()
