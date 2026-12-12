"""Per-item settings of the approved-sheet rebuild (docs/plan/审定原图逐项重建模.md).

Panels are the first and last column of each panel on the 1536 x 1024 sheet image. Boxes are
(row0, row1, col0, col1) and lines ((x0, y0), (x1, y1), width), both in panel pixels."""

TEMPLATE_COMMIT = 'beea420'   # main before the first rebuilt model was swapped in; every template is read from here
# R03: loose strands beside the face in the front panel, from the temple to the jaw on the left, beside the neck on
# the right (down to the shoulder); below the hair the hair mask leaves out
R03_STRANDS = [(100, 140, 136, 160), (108, 165, 216, 236)]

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
    'r03': dict(
        id='qiao', page=21,
        sheet_sha='b1677c0cc0140d3f6bc3b1e9cdf2fd2ad6f9acc9bd2d5efb9d7157d6c1126ce9',
        template_sha='8c3b6439e7fa8e0f8fa3a32f288bdc1315e9aad17ee64e899bbb713aa7bebbff',
        panels={'front': (0, 380), 'side': (386, 667), 'back': (673, 1032), 'close': (1039, 1535)},
        height=1.714,
        shoes='shoes05',
        cloth=('female_casualsuit01', 'male_casualsuit02'),   # the T-shirt has a material of its own (step2_body.py)
        collar='none',                # a crew neck: no collar and no shirt collar (step3c.py)
        skin_gr=0.6,                  # the red T-shirt is not skin: skin keeps >= 0.6 of its red in green (bake.py)
        # loose strands hang beside the face in the front panel and the ponytail behind the head in the side
        # panel: the scalp is not pushed out to them, nor the face and the neck by the body fits (the ponytail is
        # left out of the body fit by acc_r03.mask); the face kept a flap out to each strand
        scalp_ignore={'front': R03_STRANDS, 'side': [(60, 240, 176, 232)]},
        ignore={'front': R03_STRANDS},
        # nor is the head baked there from the front panel and the close-up: on the sides of the face the strands
        # and the backdrop between them printed as dark flaps; the side panels give the sides (bake.py)
        front_strands=R03_STRANDS,
        side_ear=(79, 107.5, 130, 148.5),   # the ear in the side panel; the template's sit about 1 cm forward of it (ears.py)
        shoe_scale_reg=0.5,           # the trousers hide the heels in the side panel: the shoes keep near their size (step2c.py)
        rigid_arms=True,              # short sleeves: the bare arms keep their fit (step3a.py), their joints go with them (export_glb.py)
        mirror_side=True,             # the body fits take the side panel mirrored for the +X side too (step2_body.py)
        lift_neckline=True,           # the T-shirt's neckline lifted to the sheet's at the sides and the back (step3a.py)
        level_hem=True,               # the T-shirt's hem laid at the sheet's height all round (step3a.py)
        material='R03',
        accessories='acc_r03',
    ),
}

_R05_COLLAR={'front': [(141,203,310,456)],'side':[(132,187,368,451)],'back':[(134,164,311,454)]}
ITEMS['r05']=dict(id='class_boy',page=23,panels={'front':(0,767),'side':(768,1535),'back':(1536,2303),'close':(2304,3071)},
    height=1.7236325,shoes='shoes04',face_box=(6,204,275,497),ignore=_R05_COLLAR,scalp_ignore=_R05_COLLAR,
    collar_colour=('back',(143,151),(-16,16)),hair='shell', side_ear=(83,113,381,400),hair_back_w=0.2,mirror_side=True,
    collar_shape=dict(fold=(0.038,0.041,0.030), spread=(0.012,0.042,0.067),drop=(0.026,0.038,0.064),gap=(0.18,0.85,0.075)),
    polo_top=0.028,material='R05',accessories='acc_r05')
