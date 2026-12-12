"""R05 lower four panels. Keep panel coordinates at two samples per source pixel like the R05 boy."""
from PIL import Image
from hashlib import sha256
from pathlib import Path
import sys

def prepare(path, work=Path('.')):
    sheet = Path(path)
    if sha256(sheet.read_bytes()).hexdigest() != 'c8423f6d9c1763be2c43481e501ecb2600bfbad51bee2c0457fe8d291d81849e':
        raise ValueError('R05 sheet SHA-256 differs from the approved master')
    row = Image.open(sheet).convert('RGB').crop((0,512,1536,1024)).resize((3072,1024),Image.Resampling.LANCZOS)
    row.save(work / 'R05.png')
    for i, view in enumerate(('front','side','back','close')):
        row.crop((i*768,0,(i+1)*768,1024)).save(work / f'panel_{view}.png')

if __name__ == '__main__':
    prepare(sys.argv[1])
