"""Matte the four panels of the item's approved sheet with two rembg models (masks go to the work folder)."""
import sys, time
from PIL import Image
from rembg import new_session, remove
import paths

im = Image.open(paths.SHEET).convert('RGB')
panels = paths.PANELS
for model in sys.argv[1:] or ['isnet-general-use', 'u2net_human_seg']:
    t = time.time()
    s = new_session(model)
    for name, (a, b) in panels.items():
        crop = im.crop((a, 0, b + 1, 1024))
        m = remove(crop, session=s, only_mask=True)
        m.save(f'mask_{model}_{name}.png')
    print(model, 'done', round(time.time() - t, 1), 's', flush=True)
