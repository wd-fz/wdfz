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
}
