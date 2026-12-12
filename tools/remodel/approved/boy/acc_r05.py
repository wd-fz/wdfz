import dental, groom, trim
SKIN_ATLAS_ROUGHNESS={'polo':.93,'hair':.97}
def build(parts,jk,neck,Pc,Tc,tree): pass
def textures(): pass
def prims(parts,add_prim,first,orient_outward):
    dental.geometry(parts,add_prim,first,orient_outward)
    groom.geometry(parts,add_prim,first+1,orient_outward)
    trim.geometry(parts,add_prim,first+2)
def images(add_image,work):
    return {'Teeth':dental.texture(add_image,work),'Fringe':groom.texture(add_image,work),'Trim':trim.images(add_image,work)}
def materials(tex):
    return [dental.material(tex['Teeth']),groom.material(tex['Fringe'])]+trim.materials(tex['Trim'])
