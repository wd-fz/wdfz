extends RefCounted
## An insert can own moving parts, never the stage or its actors. Local
## positive Z points into the shot. Anything mounted to a borrowed prop
## must instead live on a temporary child of the shot.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const PAPER := Color("d0c6a9")
const BRASS := Color("bc9353")
const RUST := Color("a0462f")
const DARK := Color("202c2d")
const ALLOY := Color("88928e")
const JADE := Color("376960")
var cause: String
var onsite: bool
var anchor: Node3D
var moving: MeshInstance3D
var pieces: Array[Node3D] = []
var batches: Array[MeshInstance3D] = []


func build(id: String, root: Node3D, props: Dictionary, live: bool) -> void:
	cause = id
	onsite = live
	assemble(root,props)


func assemble(_root: Node3D, _props: Dictionary) -> void:
	pass


func sample(_t: float) -> void:
	pass


static func arc(kit: Parts, at: Vector3, radius: float, width: float, color: Color, count := 20, plane := Basis.IDENTITY) -> void:
	var last := at+plane.x*radius
	for i in range(1,count+1):
		var a := TAU*i/count
		var point := at+plane*Vector3(cos(a)*radius,sin(a)*radius,0.)
		Detail.stroke(kit,last,point,width,color)
		last = point


func panel(parent: Node3D, kit: Parts, title: String, at := Vector3.ZERO, level := .24) -> MeshInstance3D:
	var mesh := Detail.mount(parent,kit,title,false,level)
	batches.append(mesh)
	mesh.position = at
	return mesh


func moving_batch(parent: Node3D, kit: Parts, count: int, title: String) -> Array[Node3D]:
	var group: Array[Node3D] = []
	var base := panel(parent,kit,title)
	group.append(base)
	for i in range(1,count):
		var piece := base.duplicate() as MeshInstance3D
		parent.add_child(piece)
		group.append(piece)
	return group
