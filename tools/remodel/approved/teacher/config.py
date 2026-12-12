"""R06 – 2026-12-05 approved sheet, 1536 × 1024 PNG (panel boundaries are inclusive)."""

EXCLUDE = {"front": [(149, 194, 130, 260)], "back": [(140, 175, 137, 234)], "side": [(145, 195, 100, 195)]}
CONFIG = dict(
    id="teacher",
    page=26,
    sheet_sha="0c4e5a779a3e5d5393e9b5a6eeaf1e83d51c7f804d21e123a4f658f80e48d538",
    template_sha="e74b2fea70a345d335e39de988a348ae93721c4854f71c5b3f2c8620fea536c7",
    panels={"front": (1, 376), "side": (379, 645), "back": (648, 1013), "close": (1016, 1535)},
    height=1.736252,
    shoes="shoes03",
    cloth=("male_elegantsuit01",),
    face_box=(1, 198, 95, 291),
    ignore=EXCLUDE,
    scalp_ignore=EXCLUDE,
    collar_colour=("back", (155, 162), (-19, 16)),
    hair="shell",
    side_ear=(88, 119, 135, 153),
    hair_back_w=0.4,
    mirror_side=True,
    shoe_scale_reg=0.7,
    collar="none",
    material="R06",
    accessories="spectacles",
)
