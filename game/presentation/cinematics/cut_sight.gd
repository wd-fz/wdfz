extends RefCounted
## A single image of the unmodified room for static inserts. The live
## camera keeps its original cull mask, exposure and projection.
static func capture(parent: Node3D, eye: Camera3D, pose: Transform3D, size: int, angle: float, reach: float) -> SubViewport:
	var view := SubViewport.new()
	view.size = Vector2i(size,size)
	view.gui_disable_input = true
	view.handle_input_locally = false
	view.world_3d = eye.get_world_3d()
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	parent.add_child(view)
	var lens := Camera3D.new()
	lens.environment = eye.environment
	lens.cull_mask = eye.cull_mask & ~(CampusLighting.CUT_LAYER | CampusLighting.HAND_LAYER)
	lens.near = eye.near
	lens.far = reach
	lens.fov = angle
	view.add_child(lens)
	lens.global_transform = pose
	lens.make_current()
	return view
