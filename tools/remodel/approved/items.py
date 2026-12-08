"""Per-item settings of the approved-sheet rebuild (docs/plan/审定原图逐项重建模.md).

Panels are the first and last column of each panel on the 1536 x 1024 sheet image. Boxes are
(row0, row1, col0, col1) and lines ((x0, y0), (x1, y1), width), both in panel pixels."""

TEMPLATE_COMMIT = 'beea420'   # main before the first rebuilt model was swapped in; every template is read from here

ITEMS = {
    'r01': dict(
        id='lin', page=19,
        sheet_sha='64596e1a9590cf41843bf4b0fdd9c14a14eb18392ada2bbe4dd3edba9a73a5cc',
        template_sha='44b85f85918934f63d9b48d680959e878a8a59c48307fe2915dab9eff0687405',
        panels={'front': (1, 382), 'side': (386, 663), 'back': (667, 1038), 'close': (1041, 1535)},
        height=1.735,                 # top of the hair in metres, as the playable model
        shoes='shoes02',
        # the fit leaves out the collar, and at the side the camera and the strap: they are modelled apart
        ignore={'front': [(145, 207, 120, 270)], 'back': [(140, 172, 135, 255)],
                'side': [(140, 178, 105, 205), (326, 380, 60, 100)]},
        ignore_lines={'side': [((86, 332), (106, 240), 9)]},
        scalp_ignore={'front': [(145, 207, 120, 270)], 'back': [(140, 172, 135, 255)], 'side': [(140, 178, 105, 205)]},
        collar_colour=('back', (150, 162), (-30, -12)),   # rows; columns from the centre line: the collar at the nape
        material='R01',
        accessories='acc_r01',
    ),
    'r02': dict(
        id='shen', page=20,
        sheet_sha='a91499ab32b976b1d7f865054ca2a8019fd617e47381cc84913106d609829ba1',
        template_sha='5e853c16bf22f65fc9537299ebe6eb9cdb3411f079601ba88228fce0e7a04699',
        panels={'front': (0, 352), 'side': (355, 665), 'back': (667, 1010), 'close': (1013, 1535)},
        height=1.717,
        shoes='shoes04',
        ignore={'front': [(150, 200, 120, 235)], 'back': [(145, 175, 120, 225)], 'side': [(150, 190, 100, 200)]},
        scalp_ignore={'front': [(150, 200, 120, 235)], 'back': [(145, 175, 120, 225)], 'side': [(150, 190, 100, 200)]},
        collar_colour=('back', (150, 160), (-15, 15)),
        acc_top={'front': 180, 'side': 180, 'back': 170},   # bag and strap pixels start below the collar
        hair='shell',                 # the side hair reaches the ears: a shell of its own (hair.py), not the scalp pushed out
        side_ear=(88.75, 117.5, 160, 178.75),   # the ear in the side panel; the template's ears sit forward of it (ears.py)
        hair_back_w=0.0,              # the back panel's hair is ~1.5 cm wider on +X than the front's: the front alone sets the width (step3b.py)
        # the jacket's collar is folded: it stands to the jaw at the sides and falls open over the chest (parts.fall_collar)
        collar_shape=dict(fold=(0.033, 0.041, 0.029), spread=(0.006, 0.012, 0.038), drop=(0.028, 0.030, 0.050),
                          gap=(0.30, 0.85, 0.20)),
        polo_top=0.030,               # the shirt collar shows lower in the folded collar's opening than R01's (step3c.py)
        material='R02',
        accessories='acc_r02',
        # files acc_r02 makes on its own: the panels without the glasses frame once the face landmarks exist,
        # and the frame's projection (step3c) with the panels cleaned along it. A rerun from these steps or
        # earlier ones removes them first (build.py), so it gives the same model as a build from an empty folder
        remade={'facelm.py': ('clean_*.png', 'glasses_mask_*.png'),
                'step3c.py': ('glasses_proj_*.png', 'clean_*_g.png', 'glasses_mask_*_g.png')},
    ),
}
