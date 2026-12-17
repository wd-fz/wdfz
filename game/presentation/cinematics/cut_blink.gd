extends RefCounted
## A closed pose of the existing lid margins, in the actor's head space.
## Values in millimetres: inner and outer corners (x,y), central lower
## and upper margins, depth of the skin and recession of the upper edge.
## Keep the asymmetry in the scans, including the different eye heights.
const LIDS := {
	"teacher":[[Vector4(-21.,61.2,-41.5,61.7),Vector4(59.8,64.6,56.1,1.5)],
		[Vector4(21.9,61.8,42.8,62.3),Vector4(60.,65.2,56.6,1.45)]],
	"lin":[[Vector4(-25.6,50.9,-43.9,52.3),Vector4(48.8,55.8,65.,2.3)],
		[Vector4(13.1,51.4,34.4,53.3),Vector4(50.1,56.6,66.,2.1)]],
	"qiao":[[Vector4(-19.3,39.5,-40.9,44.1),Vector4(38.1,47.8,61.,.95)],
		[Vector4(17.3,38.9,37.7,42.),Vector4(37.,46.2,63.,.94)]],
	"shen":[[Vector4(-26.8,55.4,-47.7,58.4),Vector4(53.4,62.5,65.,2.78)],
		[Vector4(11.6,55.6,32.5,58.2),Vector4(53.35,62.8,65.,2.72)]],
	"xu":[[Vector4(-20.,41.,-42.7,44.1),Vector4(39.2,48.1,75.,.71)],
		[Vector4(17.6,40.9,40.9,43.),Vector4(38.4,47.9,75.,.74)]]
}

static var _models: Dictionary[String,WeakRef] = {}


static func clear_cache() -> void:
	_models.clear()


static func fit(part: MeshInstance3D, id: String, head: Transform3D, voice := Callable()) -> bool:
	if not LIDS.has(id) or not part.mesh is ArrayMesh or part.get_blend_shape_count()>0: return false
	var source := part.mesh as ArrayMesh
	var skin := -1
	var eyes := -1
	for i in source.get_surface_count():
		var mat := source.surface_get_material(i)
		if mat==null: continue
		match mat.resource_name.to_lower():
			"skin": skin = i
			"high-poly": eyes = i
	if skin<0 or eyes<0: return false
	# Replacing the only instance of a GLB subresource can release
	# the import. A second costume still has the same subresource path.
	var key := id+"/"+(source.resource_path if not source.resource_path.is_empty() else str(source.get_instance_id()))
	if voice.is_valid(): key += "/call"
	var ref := _models.get(key) as WeakRef
	var fitted: ArrayMesh
	if ref: fitted = ref.get_ref()
	if fitted==null:
		# A graphics change may request a different actor resource.
		for previous in _models.keys():
			if _models[previous].get_ref()==null: _models.erase(previous)
		var to_head := head.affine_inverse()*part.global_transform
		fitted = _close(source,skin,eyes,to_head,LIDS[id],voice)
		if fitted==null: return false
		_models[key] = weakref(fitted)
	part.mesh = fitted
	return true


static func _close(source: ArrayMesh, skin: int, eyes: int, to_head: Transform3D, margins: Array, voice: Callable) -> ArrayMesh:
	# Duplicate only for the local doubles. Preserve every original
	# surface, material, skin weight and UV, including the spectacles.
	var model := ArrayMesh.new()
	model.add_blend_shape("SlowBlink")
	if voice.is_valid(): model.add_blend_shape("Call")
	model.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
	var surfaces: Array = source.get("_surfaces")
	for i in source.get_surface_count():
		var arrays := source.surface_get_arrays(i)
		var closed := []
		closed.resize(Mesh.ARRAY_MAX)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		# Xu’s eyelashes share a material with the hair. Only the
		# two little combs at the rim should follow the moving margin.
		var lashes := source.surface_get_material(i)!=null and source.surface_get_material(i).resource_name=="R04_Locks"
		if i==skin or i==eyes or lashes:
			points = points.duplicate()
			var moved := 0
			var back := to_head.basis.inverse()
			for j in points.size():
				var v := (to_head*points[j])*1000.
				if v.y<24. or v.y>81. or v.z> -44. or absf(v.x)>51.: continue
				if lashes and (v.y<36. or v.y>52. or v.x< -44.5 or v.x>42. or v.z> -68.): continue
				var pair: Array = margins[0 if v.x<0. else 1]
				var change := _fold(v,pair[0],pair[1],i==eyes,lashes)
				if change.is_zero_approx(): continue
				points[j] += back*change*.001
				moved += 1
			if moved<12 and not lashes: return null
		closed[Mesh.ARRAY_VERTEX] = points
		closed[Mesh.ARRAY_NORMAL] = arrays[Mesh.ARRAY_NORMAL]
		closed[Mesh.ARRAY_TANGENT] = arrays[Mesh.ARRAY_TANGENT]
		var flags := source.surface_get_format(i)&Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
		var lods := _levels(surfaces[i].get("lods",[]),points.size()) if i<surfaces.size() else {}
		var poses := [closed]
		if voice.is_valid():
			var call_pose := closed.duplicate()
			call_pose[Mesh.ARRAY_VERTEX] = voice.call(arrays,to_head) if i==skin else arrays[Mesh.ARRAY_VERTEX]
			poses.append(call_pose)
		model.add_surface_from_arrays(source.surface_get_primitive_type(i),arrays,poses,lods,flags)
		model.surface_set_name(i,source.surface_get_name(i))
		model.surface_set_material(i,source.surface_get_material(i))
	return model


# Godot stores alternating screen thresholds and packed triangle
# indices on the imported surface. Restore each level on the local copy.
static func _levels(pairs: Array, vertices: int) -> Dictionary:
	var result := {}
	for i in range(1,pairs.size(),2):
		var bytes: PackedByteArray = pairs[i]
		var indices := PackedInt32Array()
		if vertices>65536: indices = bytes.to_int32_array()
		else:
			indices.resize(bytes.size()>>1)
			for j in indices.size(): indices[j] = bytes.decode_u16(j*2)
		result[pairs[i-1]] = indices
	return result


static func _fold(v: Vector3, corners: Vector4, iris: Vector4, globe: bool, lashes: bool) -> Vector3:
	var t := inverse_lerp(corners.x,corners.z,v.x)
	var u := t*2.-1.
	if absf(u)>=1.135: return Vector3.ZERO
	var oval := sqrt(maxf(0.,1.-u*u*.925))
	var middle := lerpf(corners.y,corners.w,t)+oval*((iris.x+iris.y-corners.y-corners.w)*.5)
	var half := (iris.y-iris.x)*.5*oval
	var y := v.y-middle
	var rim := 1.-smoothstep(.903,1.135,absf(u))
	if globe:
		# Set the cornea back under the moving skin at closure.
		return Vector3.BACK*3.115*rim*smoothstep(iris.z-12.,iris.z-3.,-v.z)
	var roll := smoothstep(-.77,.77,y)
	var rise := (half*.352+.375)*smoothstep(-half-8.,-half-1.1,y)
	var fall := (half*1.648+.636)*(1.-smoothstep(half+1.32,half+12.3,y))
	# Follow the upper lid past its forward arc. The tips point
	# slightly down at full closure instead of staying above the lid.
	if lashes: fall += 1.42*clampf(y-half,0.,3.51)
	var up := lerpf(rise,-fall,roll)
	var cover := smoothstep(iris.z-11.,iris.z-5.,-v.z)
	var tilt := -up*iris.w/maxf(half*1.648,2.)
	return Vector3(0.,up,tilt)*rim*cover
