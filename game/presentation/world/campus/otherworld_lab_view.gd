class_name OtherworldLabView
extends Node3D

var _person: StudentAvatar
var _label := Label3D.new()


func _ready() -> void:
	position = OtherworldBranch.SERVER
	var packed := load("res://assets/campus/props/server_console.glb") as PackedScene
	if packed != null:
		var console := packed.instantiate() as Node3D
		console.rotation.y = -PI * .5
		add_child(console)
	_person = StudentAvatar.new()
	_person.dress_teacher()
	_person.position = Vector3(-.18, 0, -1.10)
	_person.rotation.y = -PI * .5
	add_child(_person)
	_person.advance("idle", .04)
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.modulate = Color("#ca6363")
	_label.font_size = 40
	_label.pixel_size = .007
	_label.position = Vector3(0, 1.86, 0)
	add_child(_label)


func present(stage: String, delta: float) -> void:
	_person.visible = stage == "briefing"
	if _person.visible: _person.advance("idle", delta)
	_label.text = "✿  安超派智能\n达奥里" if stage == "briefing" else "✿  安超派智能\n本地实例 · 运行中"
