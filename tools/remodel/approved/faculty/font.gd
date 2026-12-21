extends SceneTree
## Use the project's shipped Chinese font for the school reader.

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var font := ResourceLoader.load(args[0]) as FontFile
	var out := FileAccess.open(args[1], FileAccess.WRITE)
	if font == null or out == null or font.data.is_empty():
		quit(1)
		return
	out.store_buffer(font.data)
	out.close()
	quit()
