"""Index material slots by GLTF primitive.

X01–07 have head and hand materials with identical display names and
different texture sources. A name lookup can send the entire face to a
192 px palm atlas. Keep older, versioned replay code unchanged.
"""

from finish_mesh import Finish


class Asset(Finish):
    def __init__(self, path):
        super().__init__(path)
        self._material = {
            id(part): self.doc["materials"][spec["material"]]
            for part, spec in zip(self.parts, self.specs, strict=True)
        }

    def material(self, part):
        return self._material[id(part)]

    def source(self, part):
        pbr = self.material(part).get("pbrMetallicRoughness", {})
        tex = pbr.get("baseColorTexture")
        return self.doc["textures"][tex["index"]]["source"] if tex else None
