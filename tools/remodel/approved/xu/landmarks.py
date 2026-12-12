"""R04 landmarks. Coordinates are on the unscaled 1536x1024 sheet, before splitting."""
import json
from pathlib import Path

import cv2
import numpy as np
import paths

# Crown, outsole, centre of each view. The side-view origin goes through the hips.
VIEWS = dict(front=(37, 972, 191.5), side=(38, 968, 532.5), back=(37, 972, 841))
# Traced exterior contour with explicit occlusion turns along the arms and around the shoes.
FRONT = [
    (193,37),(210,39),(224,48),(235,65),(244,88),(249,112),(249,130),(243,146),(232,156),
    (218,160),(219,163),(233,168),(241,178),(241,187),(277,201),(285,210),(292,231),
    (302,298),(306,339),(305,359),(310,409),(310,441),(307,458),(308,489),(303,489),
    (306,530),(299,552),(290,561),(305,639),(284,644),(253,649),(250,688),(251,715),
    (256,758),(255,790),(243,845),(232,890),(233,910),(237,925),(240,936),(245,950),
    (246,964),(243,970),(201,972),(194,970),(192,935),(198,909),(205,889),(203,842),
    (199,784),(199,750),(201,716),(196,686),(194,652),(185,652),(185,683),(179,718),
    (181,762),(181,786),(176,819),(175,880),(183,902),(191,930),(192,967),(187,972),
    (146,972),(137,969),(137,956),(146,926),(147,893),(141,854),(127,797),(123,772),
    (125,723),(128,710),(125,652),(80,640),(91,561),(81,554),(72,532),(74,490),
    (68,489),(70,458),(65,442),(71,367),(76,327),(86,253),(93,223),(101,206),
    (108,201),(148,187),(150,173),(166,162),(157,157),(140,151),(132,135),(131,119),
    (135,96),(144,72),(153,56),(170,42)]
SIDE = [
    (527,38),(547,39),(563,48),(576,66),(586,100),(589,125),(585,146),(574,160),(564,162),
    (567,179),(564,189),(578,219),(583,248),(584,336),(581,358),(573,370),(566,378),
    (574,393),(573,408),(577,423),(587,451),(595,507),(612,635),(555,649),(554,682),
    (562,727),(564,777),(550,863),(548,906),(556,911),(565,959),(561,965),(536,967),
    (534,964),(507,968),(477,968),(440,965),(425,960),(425,947),(431,936),(458,929),
    (473,919),(494,898),(503,895),(507,853),(503,763),(503,718),(488,660),(487,655),
    (459,655),(433,642),(439,518),(446,455),(451,420),(447,420),(449,389),(441,375),
    (447,355),(454,305),(458,273),(469,253),(485,230),(478,227),(472,216),(473,203),
    (480,193),(493,187),(511,187),(503,164),(484,165),(479,164),(476,159),(476,153),
    (473,150),(475,146),(471,144),(471,141),(473,134),(466,130),(464,127),(469,118),
    (474,110),(473,104),(470,97),(465,104),(462,88),(465,72),(477,56),(501,44)]
BACK = [
    (841,37),(861,40),(878,51),(888,69),(899,96),(903,128),(900,145),(881,165),(891,184),
    (891,192),(928,207),(935,218),(940,234),(954,312),(959,350),(959,391),(963,421),
    (958,461),(957,488),(951,492),(956,533),(950,551),(941,558),(948,646),(911,653),
    (907,715),(909,760),(909,782),(897,837),(888,903),(891,928),(901,949),(901,962),
    (890,972),(856,972),(849,967),(849,952),(854,920),(857,886),(851,795),(852,730),
    (849,694),(849,658),(840,658),(835,714),(836,783),(832,843),(831,888),(837,918),
    (841,960),(836,972),(801,972),(789,962),(790,944),(801,922),(798,878),(779,782),
    (778,737),(781,718),(778,652),(732,647),(744,561),(729,552),(722,531),(727,490),
    (721,487),(724,451),(720,420),(728,369),(730,317),(746,232),(751,218),(758,211),
    (759,207),(797,193),(797,180),(806,165),(791,151),(784,131),(786,107),(794,75),
    (802,57),(819,44)]


def fit():
    reg = {}
    for name, outline in zip(VIEWS, (FRONT, SIDE, BACK)):
        top, base, cx = VIEWS[name]
        start, end = paths.PANELS[name]
        reg[name] = dict(top=top, bottom=base-1, cx=cx-start, scale=(base-top)/paths.CFG['height'])
        mask = np.zeros((4096, (end-start+1)*4), np.uint8)
        cv2.fillPoly(mask, [(np.asarray(outline, np.int32) - [start, 0]).astype(np.int32) * 4], 255)
        mask = cv2.resize(mask, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
        for key in ('isnet-general-use', 'u2net_human_seg'):
            cv2.imwrite(f'mask_{key}_{name}.png', mask)
    Path('registration.json').write_text(json.dumps(reg, indent=2))
    from fit_face import PROFILE_LOW, targets, warp_head
    from refviews import load_views
    from glbio import Glb
    from meshutil import adjacency, weld
    from scipy.sparse.csgraph import connected_components
    import fit_face
    views = load_views()
    # The chin is five pixels lower in profile. Register the features, not the scanlines.
    profile = np.array([474,474,471,467,465,464.5,472,473,471,474,476,477,477,479,485])
    xyz, depth, _, template = targets(views)
    z = (profile - VIEWS['side'][2]) / views['side'].scale
    d = depth - depth[1]
    alpha = np.clip(np.polyfit(d[PROFILE_LOW], z, 1)[0], .88, 1.05)
    tgt = np.column_stack((xyz, alpha*d + (z-alpha*d[PROFILE_LOW]).mean()))
    old_targets = fit_face.face_targets
    fit_face.face_targets = lambda _: (tgt, template, dict(zip(PROFILE_LOW, z)), alpha)
    try:
        primitives = {p['material']: p for p in Glb(paths.TEMPLATE).primitives()}
        s = primitives['Skin']
        v, t, inv = weld(s['POSITION'].astype(float), s['indices'])
        _, labels = connected_components(adjacency(t, len(v)))
        head = labels == np.argmax(np.bincount(labels))
        eyes = primitives['high-poly']['POSITION'].astype(float).copy()
        left = eyes[:, 0] > 0
        v[head], (eyes[left], eyes[~left]), info, _ = warp_head(v[head], views, [eyes[left], eyes[~left]])
    finally:
        fit_face.face_targets = old_targets
    print('face', info)
    np.savez('step1_face.npz', welded=v, T=t, inv=inv, eyes=eyes, head=head)
