"""R05 lower row. Coordinates refer to the doubled panels in prepare.py."""
TEMPLATE_COMMIT = 'beea420'
_COLLAR = {'front': [(146,217,312,459)], 'side': [(135,208,356,448)], 'back': [(145,176,323,462)]}
ITEMS = {'r05': dict(
    id='class_girl', page=23,
    template_sha='fe021b8d9f7618bf1186c02ca3a5b76c65e91d3445f2bc886125b076d3b9f119',
    panels={'front':(0,767), 'side':(768,1535), 'back':(1536,2303), 'close':(2304,3071)},
    height=1.7103608, shoes='shoes04', face_box=(6,204,275,497), ignore=_COLLAR,
    scalp_ignore={**_COLLAR, 'side':_COLLAR['side']+[(73,318,438,486)]},
    # The side photo is less head-down than the portrait. The contour here follows the
    # bridge, nose, lips and chin in PROFILE_LOW order, not identical photo scanlines.
    profile=[341,340,338,336,333,334,342,343,340,345,347,347,349,351,357],
    shoe_fit=([0.975,0.97,1.055], -.078,.089,-.036),
    collar_colour=('back',(156,166),(17,34)), hair='shell', side_ear=(85,116,383,406),
    hair_back_w=.45, mirror_side=True,
    collar_shape=dict(fold=(.025,.022,.019), spread=(.015,.034,.072),
                      drop=(.022,.029,.060), gap=(.13,1.02,.055)),
    polo_top=.028, material='R05', accessories='acc_girl')}
