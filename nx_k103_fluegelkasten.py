# -*- coding: utf-8 -*-
"""
Siemens NX Open Python-Journal: Flügelkasten K1.03 (Einheitsleiste 8x8 mm, v3.1)
================================================================================
HAW Hamburg · HFL WiSe 2026/27 · Gruppe 5
Kompatibel mit: Siemens NX 2412 Series & Designcenter NX 2606

Erzeugt ein vollparametrisches Multi-Body-Einzelteil (.prt) mit kompletter
Bauteilhistorie im Teilenavigator und verknüpften Ausdrücken (Strg+E):
  - Layer 10: Deck- & Bodenhaut (1,0 mm, 4 Körper)
  - Layer 20: Normale Seitenwände (1,0 mm, 6 Körper)
  - Layer 25: Testfeld-Seitenwände x = 300..400 mm (0,8 mm, blau hervorgehoben, 2 Körper)
  - Layer 30: Alle 14 8x8-mm-Längsstringer (OG durchlaufend, UG bündig gestuft)
  - Layer 40: 10 Rippenkörper (2,0 mm) inkl. 4-mm-Sperrholz-Stufenrippe an x = 400
              (Rippe_400_Stufe1_Y + Rippe_400_Stufe1_Z gekreuzt) & 8x8-Ausschnitten
  - Layer 50: Schubfeld-Stufenrahmen 8x8 mm (15 Körper):
              * Stufe 1 Hybrid: 3 Innen-Druckstäbe links (x = 391..399, Querriegel 48 mm
                über alle 4 A1-Stringer mit 2 mm Luft zu den 0,8-mm-Testfeldwänden!)
                + 5 Außen-Stäbe rechts (403..411)
              * Stufe 2 komplett links auf höherer A2-Seite (x = 591..599, 7 Stäbe)

Anwendung in Siemens NX / Designcenter NX:
  1. Neue metrische Datei anlegen: Datei -> Neu -> Modell (Einheiten: Millimeter!)
  2. Menü -> Werkzeuge -> Journal -> Ausführen... (Tastenkürzel: Alt+F8)
  3. Diese Datei (nx_k103_fluegelkasten.py) auswählen -> Ausführen
  4. Maße nachträglich ändern über: Werkzeuge -> Ausdrücke (Strg+E)
     (z. B. b, h1, h2, h3, t_ho, t_hu, t_st, t_tf, t_R, b_str, f_loch)
"""

import math
import NXOpen
import NXOpen.Features
import NXOpen.GeometricUtilities


# ============================================================================
# 1. PARAMETRISCHE AUSDRÜCKE (Strg+E in NX)
# ============================================================================
USER_EXPRESSIONS_MM = [
    ("L_kasten", "800",   "Gesamtlänge Kragarm [mm]"),
    ("b",        "54",    "Kasten-Außenbreite konstant [mm]"),
    ("h1",       "63",    "Höhe Abschnitt 1 (0..x_S1) [mm]"),
    ("h2",       "52",    "Höhe Abschnitt 2 (x_S1..x_S2) [mm]"),
    ("h3",       "40",    "Höhe Abschnitt 3 (x_S2..L) [mm]"),
    ("x_tf0",    "300",   "Beginn Testfeld (Pflichtrippe) [mm]"),
    ("x_S1",     "400",   "Stufe 1 & Ende Testfeld [mm]"),
    ("x_S2",     "600",   "Stufe 2 [mm]"),
    ("t_ho",     "1.0",   "Deckhautdicke [mm]"),
    ("t_hu",     "1.0",   "Bodenhautdicke [mm]"),
    ("t_st",     "1.0",   "Seitenwanddicke normal [mm]"),
    ("t_tf",     "0.8",   "Seitenwanddicke Testfeld 300-400 [mm]"),
    ("t_R",      "2.0",   "Rippendicke Einzellage [mm]"),
    ("b_str",    "8.0",   "Einheits-Stringermaß (8x8 mm überall) [mm]"),
]

# Dimensionsloser Flächenanteil der Rippen-Erleichterungslöcher (0.50 = 50 %)
USER_EXPRESSIONS_UNITLESS = [
    ("f_loch",   "0.50",  "Flächenanteil Erleichterungsloch Innenrippen [-]"),
]

# Abgeleitete Hilfsausdrücke (automatisch aktuell bei jeder Parameteränderung)
DERIVED_EXPRESSIONS_MM = [
    ("bi",        "b - 2*t_st"),
    ("g1",        "(bi - 4*b_str)/3"),
    ("g2",        "(bi - 3*b_str)/2"),
    ("x_s1_back", "x_S1 + 1.5*t_R"),
    ("z_top",     "h1"),
    ("z_b1",      "0"),
    ("z_b2",      "h1 - h2"),
    ("z_b3",      "h1 - h3"),
    ("h_st1",     "h1 - t_ho - t_hu"),
    ("h_st2",     "h2 - t_ho - t_hu"),
    ("h_st3",     "h3 - t_ho - t_hu"),
    ("hR1",       "h_st1 - 2*b_str"),
    ("hR2",       "h_st2 - 2*b_str"),
    ("hR3",       "h_st3 - 2*b_str"),
    ("z_og0",     "z_top - t_ho - b_str"),
    ("z_ug1_0",   "z_b1 + t_hu"),
    ("z_ug2_0",   "z_b2 + t_hu"),
    ("z_ug3_0",   "z_b3 + t_hu"),
    # 4 Stringer-y-Positionen (linke Kante) in Abschnitt 1:
    ("y4_1",      "-bi/2"),
    ("y4_2",      "-bi/2 + b_str + g1"),
    ("y4_3",      "bi/2 - 2*b_str - g1"),
    ("y4_4",      "bi/2 - b_str"),
    # 3 Stringer-y-Positionen (linke Kante) in Abschnitt 2 & 3:
    ("y3_1",      "-bi/2"),
    ("y3_2",      "-b_str/2"),
    ("y3_3",      "bi/2 - b_str"),
    # Rippen-Lochmaße (Flächenanteil f_loch -> Seitenfaktor sqrt(f_loch)):
    ("loch_b",    "bi * sqrt(f_loch)"),
    ("loch_h1",   "hR1 * sqrt(f_loch)"),
    ("loch_h2",   "hR2 * sqrt(f_loch)"),
    ("loch_h3",   "hR3 * sqrt(f_loch)"),
]

# Layer- & Farbschema (NX Standard-Farbindizes)
STYLE = {
    "Haeute":   (10, 36),   # Layer 10, helles Balsa-Gelb/Beige
    "Stege":    (20, 78),   # Layer 20, Ocker/Sand
    "Testfeld": (25, 211),  # Layer 25, Blau (Testfeld 0,8 mm hervorgehoben)
    "Stringer": (30, 181),  # Layer 30, Magenta/Rosa (8x8 Leisten)
    "Rippen":   (40, 108),  # Layer 40, Grün (2,0 mm Rippen)
    "Rahmen":   (50, 186),  # Layer 50, Rot-Orange (8x8 Stufenrahmen)
}


# ============================================================================
# 2. NX-OPEN HELFERFUNKTIONEN
# ============================================================================
def upsert_expression(work_part, name, rhs, unit):
    """Erstellt einen Ausdruck mit Einheit oder aktualisiert ihn, falls vorhanden."""
    try:
        exp = work_part.Expressions.FindObject(name)
        exp.RightHandSide = rhs
        return exp
    except Exception:
        if unit is not None:
            return work_part.Expressions.CreateWithUnits(f"{name} = {rhs}", unit)
        return work_part.Expressions.CreateExpression("Number", f"{name} = {rhs}")


def make_assoc_point(work_part, unit_mm, x_rhs, y_rhs, z_rhs):
    """Erzeugt einen voll assoziativen NXOpen.Point aus 3 Ausdrucksformeln."""
    ex = work_part.Expressions.CreateSystemExpressionWithUnits(x_rhs, unit_mm)
    ey = work_part.Expressions.CreateSystemExpressionWithUnits(y_rhs, unit_mm)
    ez = work_part.Expressions.CreateSystemExpressionWithUnits(z_rhs, unit_mm)

    dim_len = NXOpen.Scalar.DimensionalityType.Length
    upd_opt = NXOpen.SmartObject.UpdateOption.WithinModeling

    sx = work_part.Scalars.CreateScalarExpression(ex, dim_len, upd_opt)
    sy = work_part.Scalars.CreateScalarExpression(ey, dim_len, upd_opt)
    sz = work_part.Scalars.CreateScalarExpression(ez, dim_len, upd_opt)

    pt = work_part.Points.CreatePoint(sx, sy, sz, upd_opt)
    pt.SetVisibility(NXOpen.SmartObject.VisibilityOption.Invisible)
    return pt


def create_param_block(work_part, unit_mm, name, x_rhs, y_rhs, z_rhs,
                       dx_rhs, dy_rhs, dz_rhs, style_key=None):
    """
    Erzeugt einen vollparametrischen Quader im Teilenavigator:
      - Ursprung über assoziativen Point (aus Ausdrücken)
      - Kantenlängen (X, Y, Z) über Ausdrucksformeln
    Gibt (Feature, Body) zurück.
    """
    pt = make_assoc_point(work_part, unit_mm, x_rhs, y_rhs, z_rhs)
    builder = work_part.Features.CreateBlockFeatureBuilder(NXOpen.Features.Feature.Null)
    try:
        builder.Type = NXOpen.Features.BlockFeatureBuilder.Types.OriginAndEdgeLengths
        builder.BooleanOption.Type = NXOpen.GeometricUtilities.BooleanOperation.BooleanType.Create
        # SetOriginAndLengths legt die 3 Ausdrucksformeln für X/Y/Z-Längen an:
        builder.SetOriginAndLengths(NXOpen.Point3d(0.0, 0.0, 0.0), dx_rhs, dy_rhs, dz_rhs)
        # OriginPoint danach setzen, damit der Ursprung voll assoziativ bleibt:
        builder.OriginPoint = pt
        feat = builder.CommitFeature()
    finally:
        builder.Destroy()

    feat.SetName(name)
    bodies = feat.GetBodies()
    body = bodies[0] if bodies else None
    if body is not None:
        body.SetName(name)
        if style_key and style_key in STYLE:
            layer, color = STYLE[style_key]
            apply_display(work_part, [body], layer, color)
    return feat, body


def subtract_bodies(work_part, target_body, tool_bodies, feat_name, keep_tools=True):
    """
    Boolesche Subtraktion (target_body minus tool_bodies) als echtes Feature
    in der Bauteilhistorie. Bei keep_tools=True bleiben die Werkzeuge erhalten
    (z. B. Stringer für Durchsteck-Ausschnitte in Rippen).
    """
    if not tool_bodies:
        return None
    builder = work_part.Features.CreateBooleanBuilderUsingCollector(
        NXOpen.Features.BooleanFeature.Null
    )
    try:
        builder.Tolerance = 0.001
        builder.Operation = NXOpen.Features.Feature.BooleanType.Subtract
        builder.CopyTargets = False
        builder.CopyTools = bool(keep_tools)
        builder.RetainTarget = False
        builder.RetainTool = bool(keep_tools)

        builder.Targets.Add(target_body)
        builder.BooleanRegionSelect.AssignTargets([target_body])

        collector = work_part.ScCollectors.CreateCollector()
        rule = work_part.ScRuleFactory.CreateRuleBodyDumb(list(tool_bodies))
        collector.ReplaceRules([rule], False)
        builder.ToolBodyCollector = collector

        feat = builder.CommitFeature()
    finally:
        builder.Destroy()

    if feat is not None:
        feat.SetName(feat_name)
    return feat


def apply_display(work_part, bodies, layer, color_index):
    """Weist Körpern sauber Layer und Farbe zu."""
    the_session = NXOpen.Session.GetSession()
    dm = the_session.DisplayManager.NewDisplayModification()
    try:
        dm.ApplyToAllFaces = True
        dm.ApplyToOwningParts = False
        dm.NewLayer = int(layer)
        dm.NewColor = int(color_index)
        dm.Apply(list(bodies))
    finally:
        dm.Dispose()


# ============================================================================
# 3. HAUPTPROGRAMM – AUFBAU FLÜGELKASTEN K1.03 (EINHEITSLEISTE 8x8 mm)
# ============================================================================
def main():
    the_session = NXOpen.Session.GetSession()
    work_part = the_session.Parts.Work
    lw = the_session.ListingWindow
    lw.Open()

    if work_part is None:
        lw.WriteLine("FEHLER: Bitte zuerst ein neues metrisches Modell (.prt, mm) in NX öffnen!")
        return

    if not work_part.Preferences.Modeling.GetHistoryMode():
        lw.WriteLine("HINWEIS: Bitte Modellierung im Historienmodus (History Mode) verwenden.")

    mark_id = the_session.SetUndoMark(
        NXOpen.Session.MarkVisibility.Visible, "Fluegelkasten K1.03 (8x8) erstellen"
    )

    unit_mm = work_part.UnitCollection.FindObject("MilliMeter")
    lw.WriteLine("=== Erzeuge parametrischen Fluegelkasten K1.03 (Einheitsleiste 8x8 mm) ===")

    # ------------------------------------------------------------------
    # Schritt 1: Ausdrücke anlegen (Strg+E)
    # ------------------------------------------------------------------
    for name, rhs, _desc in USER_EXPRESSIONS_MM:
        upsert_expression(work_part, name, rhs, unit_mm)
    for name, rhs, _desc in USER_EXPRESSIONS_UNITLESS:
        upsert_expression(work_part, name, rhs, None)
    for name, rhs in DERIVED_EXPRESSIONS_MM:
        upsert_expression(work_part, name, rhs, unit_mm)
    the_session.UpdateManager.DoUpdate(mark_id)

    # ------------------------------------------------------------------
    # Schritt 2: Deck- & Bodenhaut (1,0 mm, Layer 10)
    #   Bodenhaut A1 läuft bis zur Rückseite der 4-mm-Stufenrippe (x_s1_back = 403 mm)
    # ------------------------------------------------------------------
    create_param_block(
        work_part, unit_mm, "Deckhaut_0_800",
        "0", "-bi/2", "z_top - t_ho",
        "L_kasten", "bi", "t_ho", "Haeute"
    )
    create_param_block(
        work_part, unit_mm, "Bodenhaut_A1",
        "0", "-bi/2", "z_b1",
        "x_s1_back", "bi", "t_hu", "Haeute"
    )
    create_param_block(
        work_part, unit_mm, "Bodenhaut_A2",
        "x_s1_back", "-bi/2", "z_b2",
        "x_S2 + t_R/2 - x_s1_back", "bi", "t_hu", "Haeute"
    )
    create_param_block(
        work_part, unit_mm, "Bodenhaut_A3",
        "x_S2 + t_R/2", "-bi/2", "z_b3",
        "L_kasten - x_S2 - t_R/2", "bi", "t_hu", "Haeute"
    )

    # ------------------------------------------------------------------
    # Schritt 3: Seitenwände normal (1,0 mm, Layer 20) & Testfeld (0,8 mm, Layer 25)
    # Hinweis: Testfeld-Stege (0,8 mm) liegen innen bündig auf den 8x8-Stringern
    # (y = +-bi/2), sodass im FEM kein 0,2-mm-Luftspalt entsteht!
    # ------------------------------------------------------------------
    for side, y_st, y_tf in [("L", "-b/2", "-bi/2 - t_tf"), ("R", "bi/2", "bi/2")]:
        create_param_block(
            work_part, unit_mm, f"Steg_A1_{side}",
            "0", y_st, "z_b1",
            "x_tf0", "t_st", "h1", "Stege"
        )
        create_param_block(
            work_part, unit_mm, f"Steg_Testfeld_08mm_{side}",
            "x_tf0", y_tf, "z_b1",
            "x_S1 - x_tf0", "t_tf", "h1", "Testfeld"
        )
        create_param_block(
            work_part, unit_mm, f"Steg_A2_{side}",
            "x_S1", y_st, "z_b2",
            "x_S2 - x_S1", "t_st", "h2", "Stege"
        )
        create_param_block(
            work_part, unit_mm, f"Steg_A3_{side}",
            "x_S2", y_st, "z_b3",
            "L_kasten - x_S2", "t_st", "h3", "Stege"
        )

    # ------------------------------------------------------------------
    # Schritt 4: Längsstringer 8x8 mm (Layer 30)
    #   Alle Stringer laufen durch Ausschnitte in ihren begrenzenden Rippen
    #   und enden bündig (flush) mit der jeweiligen Rippen-Außenfläche:
    #   - Obergurt: 2x Eck 0..800 mm, 2x Zwischen 0..x_s1_back (403, flush an 4-mm-Rippe 400 +X)
    #   - Untergurt A1 (4x): 0 .. x_s1_back (403)      (flush an Rippe 000 -X & 4-mm-Rippe 400 +X)
    #   - Untergurt A2 (3x): x_S1-t_R/2 .. x_S2+t_R/2  (399..601, durch beide Lagen der 4-mm-Rippe!)
    #   - Untergurt A3 (3x): x_S2-t_R/2 .. L_kasten    (599..800, flush an Rippe 600 -X & 800 +X)
    # ------------------------------------------------------------------
    _, b_og_eL = create_param_block(
        work_part, unit_mm, "Str_OG_Eck_L",
        "0", "y4_1", "z_og0",
        "L_kasten", "b_str", "b_str", "Stringer"
    )
    _, b_og_eR = create_param_block(
        work_part, unit_mm, "Str_OG_Eck_R",
        "0", "y4_4", "z_og0",
        "L_kasten", "b_str", "b_str", "Stringer"
    )
    _, b_og_zL = create_param_block(
        work_part, unit_mm, "Str_OG_Zw1_L",
        "0", "y4_2", "z_og0",
        "x_s1_back", "b_str", "b_str", "Stringer"
    )
    _, b_og_zR = create_param_block(
        work_part, unit_mm, "Str_OG_Zw1_R",
        "0", "y4_3", "z_og0",
        "x_s1_back", "b_str", "b_str", "Stringer"
    )

    str_ug_a1 = []
    for idx, y_sym in enumerate(["y4_1", "y4_2", "y4_3", "y4_4"], 1):
        _, body = create_param_block(
            work_part, unit_mm, f"Str_UG_A1_{idx}",
            "0", y_sym, "z_ug1_0",
            "x_s1_back", "b_str", "b_str", "Stringer"
        )
        str_ug_a1.append(body)

    str_ug_a2 = []
    for idx, y_sym in enumerate(["y3_1", "y3_2", "y3_3"], 1):
        _, body = create_param_block(
            work_part, unit_mm, f"Str_UG_A2_{idx}",
            "x_S1 - t_R/2", y_sym, "z_ug2_0",
            "x_S2 - x_S1 + t_R", "b_str", "b_str", "Stringer"
        )
        str_ug_a2.append(body)

    str_ug_a3 = []
    for idx, y_sym in enumerate(["y3_1", "y3_2", "y3_3"], 1):
        _, body = create_param_block(
            work_part, unit_mm, f"Str_UG_A3_{idx}",
            "x_S2 - t_R/2", y_sym, "z_ug3_0",
            "L_kasten - x_S2 + t_R/2", "b_str", "b_str", "Stringer"
        )
        str_ug_a3.append(body)

    # ------------------------------------------------------------------
    # Schritt 5: Schubfeld-Stufenrahmen 8x8 mm (Layer 50, Variante 1 v3.1, 15 Stäbe)
    #   - Stufe 1 Hybrid (x = 400):
    #     * Links (x = 391..399, y = -24..+24 -> 2 mm Luft zu beiden 0,8-mm-Testfeldwänden!):
    #       1 durchlaufender Druck-Querriegel (48 mm) über alle 4 Str_UG_A1 und hinter
    #       allen 3 Str_UG_A2 (6/8 mm außen + 8/8 mm Mitte) + 2 innere vertikale Pfosten (3 Stäbe, 122 mm)
    #     * Rechts hinter 4-mm-Sperrholzrippe (x = 403..411 in A2): 2 äußere
    #       Eckpfosten an den 1,0-mm-Seitenwänden + 2 untere Querriegel zw. Str_UG_A2
    #       + 1 oberer Querriegel hinter Str_OG_Zw1 (5 Stäbe, 132 mm)
    #   - Stufe 2 komplett links auf höherer A2-Seite (x = 591..599, 7 Stäbe, 166 mm):
    #     * 3 vertikale Pfosten direkt auf Str_UG_A2 hinter Str_UG_A3 + 4 Querriegel
    # ------------------------------------------------------------------
    # Stufe 1 Teil A – Innen-Druckrahmen links (391..399, 2 mm Luft zu Testfeldwänden!)
    x_s1_in = "x_S1 - t_R/2 - b_str"
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_In_Hor_U",
        x_s1_in, "-bi/2 + 2.0", "z_ug1_0 + b_str",
        "b_str", "bi - 4.0", "b_str", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_In_Vert_L",
        x_s1_in, "y4_2", "z_ug1_0 + 2*b_str",
        "b_str", "b_str", "z_og0 - (z_ug1_0 + 2*b_str)", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_In_Vert_R",
        x_s1_in, "y4_3", "z_ug1_0 + 2*b_str",
        "b_str", "b_str", "z_og0 - (z_ug1_0 + 2*b_str)", "Rahmen"
    )

    # Stufe 1 Teil B – Außenrahmen rechts hinter 4-mm-Rippe (403..411 in A2)
    x_s1_out = "x_s1_back"
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_Out_Vert_L",
        x_s1_out, "y3_1", "z_ug2_0 + b_str",
        "b_str", "b_str", "z_og0 - (z_ug2_0 + b_str)", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_Out_Vert_R",
        x_s1_out, "y3_3", "z_ug2_0 + b_str",
        "b_str", "b_str", "z_og0 - (z_ug2_0 + b_str)", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_Out_Hor_U1",
        x_s1_out, "y3_1 + b_str", "z_ug2_0",
        "b_str", "g2", "b_str", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_Out_Hor_U2",
        x_s1_out, "y3_2 + b_str", "z_ug2_0",
        "b_str", "g2", "b_str", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S1_Out_Hor_O",
        x_s1_out, "y3_1 + b_str", "z_og0",
        "b_str", "bi - 2*b_str", "b_str", "Rahmen"
    )

    # Stufe 2 – Kompletter Stufenrahmen links auf höherer A2-Seite (591..599)
    x_s2_in = "x_S2 - t_R/2 - b_str"
    create_param_block(
        work_part, unit_mm, "Rahmen_S2_Vert_1",
        x_s2_in, "y3_1", "z_ug2_0 + b_str",
        "b_str", "b_str", "z_og0 - (z_ug2_0 + b_str)", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S2_Vert_2",
        x_s2_in, "y3_2", "z_ug2_0 + b_str",
        "b_str", "b_str", "(z_top - t_ho) - (z_ug2_0 + b_str)", "Rahmen"
    )
    create_param_block(
        work_part, unit_mm, "Rahmen_S2_Vert_3",
        x_s2_in, "y3_3", "z_ug2_0 + b_str",
        "b_str", "b_str", "z_og0 - (z_ug2_0 + b_str)", "Rahmen"
    )
    for lbl, z_h in [("U", "z_ug3_0"), ("O", "z_og0 - b_str")]:
        create_param_block(
            work_part, unit_mm, f"Rahmen_S2_Hor_{lbl}1",
            x_s2_in, "y3_1 + b_str", z_h, "b_str", "g2", "b_str", "Rahmen"
        )
        create_param_block(
            work_part, unit_mm, f"Rahmen_S2_Hor_{lbl}2",
            x_s2_in, "y3_2 + b_str", z_h, "b_str", "g2", "b_str", "Rahmen"
        )

    # ------------------------------------------------------------------
    # Schritt 6: Alle 10 Rippenkörper (2,0 mm, Layer 40) + parametrische Ausschnitte
    #   - Stufe 1 (x = 400): 4-mm-Sperrholz-Stufenrippe aus 2 gekreuzten 2-mm-Lagen
    #     (Rippe_400_Stufe1_Y bei 399..401 + Rippe_400_Stufe1_Z bei 401..403)
    #   - 50-%-Erleichterungsloch nur in den 5 Innenrippen
    #   - Exakte 8x8-Stringerdurchbrüche per Boolescher Subtraktion (KeepTool=True)
    # ------------------------------------------------------------------
    str_pass_a1 = [b_og_eL, b_og_eR, b_og_zL, b_og_zR] + str_ug_a1
    str_pass_s1 = [b_og_eL, b_og_eR, b_og_zL, b_og_zR] + str_ug_a1 + str_ug_a2
    str_pass_a2 = [b_og_eL, b_og_eR] + str_ug_a2
    str_pass_s2 = [b_og_eL, b_og_eR] + str_ug_a2 + str_ug_a3
    str_pass_a3 = [b_og_eL, b_og_eR] + str_ug_a3

    rib_specs = [
        # (name, x_orig, z_orig, dz, has_cutout, loch_h_expr, hR_expr, passing_stringers)
        ("Rippe_000_End_Wurzel",  "0",              "z_b1 + t_hu", "h_st1", False, None,      None,  str_pass_a1),
        ("Rippe_100_Innen_A1",    "100 - t_R/2",    "z_b1 + t_hu", "h_st1", True,  "loch_h1", "hR1", str_pass_a1),
        ("Rippe_200_Innen_A1",    "200 - t_R/2",    "z_b1 + t_hu", "h_st1", True,  "loch_h1", "hR1", str_pass_a1),
        ("Rippe_300_Pflicht_TF",  "x_tf0 - t_R/2",  "z_b1 + t_hu", "h_st1", True,  "loch_h1", "hR1", str_pass_a1),
        ("Rippe_400_Stufe1_Y",    "x_S1 - t_R/2",   "z_b1 + t_hu", "h_st1", False, None,      None,  str_pass_s1),
        ("Rippe_400_Stufe1_Z",    "x_S1 + t_R/2",   "z_b1 + t_hu", "h_st1", False, None,      None,  str_pass_s1),
        ("Rippe_500_Innen_A2",    "(x_S1+x_S2)/2 - t_R/2", "z_b2 + t_hu", "h_st2", True, "loch_h2", "hR2", str_pass_a2),
        ("Rippe_600_Stufe2",      "x_S2 - t_R/2",   "z_b2 + t_hu", "h_st2", False, None,      None,  str_pass_s2),
        ("Rippe_700_Innen_A3",    "(x_S2+L_kasten)/2 - t_R/2", "z_b3 + t_hu", "h_st3", True, "loch_h3", "hR3", str_pass_a3),
        ("Rippe_800_End_Spitze",  "L_kasten - t_R", "z_b3 + t_hu", "h_st3", False, None,      None,  str_pass_a3),
    ]

    for r_name, x_r, z_r, dz_r, has_hole, loch_h, hR_sym, str_tools in rib_specs:
        _, rib_body = create_param_block(
            work_part, unit_mm, r_name,
            x_r, "-bi/2", z_r,
            "t_R", "bi", dz_r, "Rippen"
        )
        # 50-%-Erleichterungsloch (falls Innenrippe)
        if has_hole:
            _, hole_body = create_param_block(
                work_part, unit_mm, f"{r_name}_LochWerkzeug",
                f"({x_r}) - 1.0",
                "-loch_b/2",
                f"({z_r}) + b_str + ({hR_sym} - {loch_h})/2",
                "t_R + 2.0",
                "loch_b",
                loch_h,
                style_key=None
            )
            subtract_bodies(
                work_part, rib_body, [hole_body],
                f"{r_name}_Ausschnitt_50pct", keep_tools=False
            )
        # Stringer-Durchbrüche (Werkzeuge behalten!)
        subtract_bodies(
            work_part, rib_body, str_tools,
            f"{r_name}_Ausschnitte_Stringer", keep_tools=True
        )

    # ------------------------------------------------------------------
    # Abschluss: Modell aktualisieren & Ansicht einpassen
    # ------------------------------------------------------------------
    the_session.UpdateManager.DoUpdate(mark_id)
    try:
        work_part.ModelingViews.WorkView.Fit()
    except Exception:
        pass

    lw.WriteLine("FERTIG! 51 benannte Volumenkörper (K1.03 v3.1, Variante 1) auf Layern 10/20/25/30/40/50 angelegt.")
    lw.WriteLine("  - Stufe 1 (x=400): 4-mm-Sperrholzrippe (Y+Z) + Hybrid-Rahmen (48-mm-Querriegel links mit 2 mm Testfeld-Luft + Außen rechts)")
    lw.WriteLine("  - Stufe 2 (x=600): Kompletter 8x8-Stufenrahmen links auf höherer A2-Seite (x=591..599)")
    lw.WriteLine("Nächster Schritt: nx_k103_balsa_material.py (v3.1) per Alt+F8 ausführen (6 orthotrope Materialien, CAD-Masse ~84,88 g).")


if __name__ == "__main__":
    main()
