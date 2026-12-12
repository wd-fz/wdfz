class_name RenderMaterials
extends RefCounted
## Godot 4.6's GeometryInstance3D setter releases its old Ref before updating the
## RenderingServer instance. Keep it alive until that update has been submitted,
## so an immediate dependency refresh cannot inspect an already freed material.


## The jacket hardware and the seated pupils' atlases both carry authored vertex colours.
static func apply_character_palette(mesh: Mesh) -> void:
	if mesh == null: return
	for surface in mesh.get_surface_count():
		var material := mesh.surface_get_material(surface) as BaseMaterial3D
		if material == null: continue
		# GLTFDocument preserves extras, but ignores KHR_materials_specular.
		# Convert glTF's dielectric reflectance (0.04 * factor) to the
		# Godot specular slider (0.16 * slider²). Leave legacy meshes alone.
		var extras: Variant = material.get_meta(&"extras", {})
		if extras is Dictionary and extras.has("wdfz_specular_factor"):
			var factor := clampf(float(extras["wdfz_specular_factor"]), 0.0, 1.0)
			var specular: float = 0.5 * sqrt(factor)
			if not is_equal_approx(material.metallic_specular, specular):
				material.metallic_specular = specular
		if material.vertex_color_use_as_albedo: continue
		if material.resource_name in ["CampusCloth", "SeatedBoyTwill", "SeatedGirlTwill"]:
			material.vertex_color_use_as_albedo = true


static func set_override(instance: GeometryInstance3D, material: Material) -> void:
	var previous := instance.material_override
	if previous == material: return
	instance.material_override = material
	# Release after the setter, without a GPU flush or retaining resources across frames.
	previous = null


static func set_surface_override(instance: MeshInstance3D, surface: int, material: Material) -> void:
	var previous := instance.get_surface_override_material(surface)
	if previous == material: return
	instance.set_surface_override_material(surface, material)
	previous = null
