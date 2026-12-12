extends "res://tests/support/test_suite.gd"
## The settings are local. The suite exercises the same controls and state as a real session.
const INTERFACE := preload("res://game/presentation/ui/game_ui.tscn")

static func contrast(a: Color,b: Color) -> float:
	var first:=a.srgb_to_linear().get_luminance()
	var second:=b.srgb_to_linear().get_luminance()
	return (maxf(first,second)+0.05)/(minf(first,second)+0.05)

func test_materials_and_migration() -> void:
	for canvas: Color in [Color("1a1f24"),Color("c8c8c8"),Color("e8eef2")]:
		var bright:=canvas.get_luminance()>0.6
		var backing:=canvas.lerp(UISkin.GLASS,0.85 if bright else 0.78)
		for ink: Color in [UISkin.INK,UISkin.MUTED,UISkin.ACCENT,UISkin.WARM,UISkin.DANGER]:
			check(contrast(ink,backing)>=4.5 and contrast(ink,UISkin.SHADE)>=4.5,"T-U1 text stays legible on classroom, wall and sky")
	for ink: Color in [UISkin.INK, UISkin.MUTED, UISkin.ACCENT]:
		check(is_equal_approx(ink.r, ink.g) and is_equal_approx(ink.g, ink.b), "text colors stay neutral across UI screens")
	check(GameSettings.normalize({},"Android").glass==1 and GameSettings.normalize({},"Linux").glass==0,"platform defaults on new and migrated configurations")
	check(GameSettings.normalize({"glass":30},"Android").glass==1 and GameSettings.normalize({"glass":-3},"Linux").glass==0,"malformed glass values recover")
	var path:=_test_path.get_base_dir()+"/glass-v5.json"
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file:=FileAccess.open(path,FileAccess.WRITE)
	file.store_string(JSON.stringify({"version":5,"values":{"quality":5,"render_scale":75,"fps_limit":40,"grain":0}}))
	file.close()
	var old:=GameSettings.new(path,"Android")
	check(old.load_file() and old.values.glass==1 and old.values.render_scale==75 and old.values.fps_limit==40 and old.values.quality==5,"v5 custom graphics survive the UI migration")
	var mood:=HorrorGlassState.new()
	for tier in 4:
		mood.patrol(tier,tier==3)
		mood.step(1.0,true)
		check(is_equal_approx(mood.fog,HorrorGlassState.FOG[tier]),"T-U3 graded fog")
	mood.uneasy=true
	mood.distortion=0
	mood.shake=false
	mood.step(.05,true)
	check(mood.refraction()==0.0 and mood.breath==0.0 and mood.lag_seconds()==0.0,"T-U4 comfort settings remove movement")
	mood.pause_open()
	check(not mood.handprint,"first day has no print")
	mood.weather(true,false,2)
	for i in 3:
		mood.step(1200,true)
		mood.pause_open()
		check(mood.handprint,"a print can appear after its game-time interval")
		mood.pause_open()
		check(not mood.handprint,"reopening pause preserves the cap")
	mood.step(1200,true)
	mood.pause_open()
	check(not mood.handprint and mood.prints==3,"same session caps marks")
	var resumed:=HorrorGlassState.new()
	resumed.restore_limiter(mood.limiter_record())
	resumed.day=2
	resumed.step(1200,true)
	resumed.pause_open()
	check(not resumed.handprint and resumed.prints==3,"local cooldown survives saving and continuing")
	mood.reset_run()
	mood.day=2
	mood.reduced=true
	mood.pause_open()
	check(not mood.handprint,"T-U4 reduced flashes suppresses the handprint")
	var archive:=ArchiveRules.new({"deaths":[{"id":"p","secret":false},{"id":"x","secret":true}],"cuts":[]})
	check(archive.visible("deaths").size()==1 and archive.visible("deaths")[0].id=="p","T-U10 unknown secrets do not disclose a row or inflate the public total")
	archive.state.unlocked.x=true
	check(archive.visible("deaths").size()==2 and archive.visible("deaths").filter(func(row: Dictionary) -> bool: return not row.secret).size()==1,"T-U10 a discovery adds only its private entry")
	var behavior:=FileAccess.get_file_as_string("res://game/presentation/ui/horror_glass_state.gd")
	check(not behavior.contains("res://game/features/") and not behavior.contains("get_module(") and not behavior.contains("school.san"),"T-U11 mood receives presentation signals only")
	var plain:=FileAccess.get_file_as_string("res://content/ui/glass/frosted_surface.gdshader")
	check(not plain.contains("hint_screen_texture"),"T-U5 static shader cannot implicitly copy the screen")

func test_interface() -> void:
	var ui: GameUI=INTERFACE.instantiate()
	root.add_child(ui)
	await process_frame
	ui.set_mode("play")
	ui.show_status("教学楼一楼","第四节","warn","17:42")
	ui.show_prompt("打开教室门")
	ui.show_notice("门外响起了脚步。")
	var native:=ui.glass.capable
	for pref in [0,1,2]:
		ui.apply_glass_settings(GameSettings.normalize({"glass":pref,"quality":2}))
		ui.glass._probe_done=true
		ui.glass.budget_ms=INF
		await process_frame
		await process_frame
		check(ui.glass.copies<=1 and ui.glass.live_count<=3,"T-U2 one copy and up to three live panes")
		if pref>0 or not native:
			check(ui.glass._copy==null and ui.glass.live_count==0,"T-U5 unavailable or disabled modes allocate no copy")
	ui.glass.capable=false
	ui.apply_glass_settings(GameSettings.normalize({"glass":0,"quality":4}))
	check(ui.glass.effective==1,"T-U6 no mipmapped screen sampling selects the fallback")
	ui.glass.capable=native
	for tier in [0,1]:
		ui.apply_glass_settings(GameSettings.normalize({"glass":0,"quality":tier}))
		await process_frame
		check(ui.glass._copy==null,"U1 smooth and balanced remain free of live copies")
	check(not ui._status_card.has_meta(&"glass_surface") and not ui.get_node("%Prompt").has_meta(&"glass_surface"), "status and prompt use unbacked text")
	ui.show_stamina(50, 100, false)
	ui.show_guidance("去北门核对底联。")
	await process_frame
	await process_frame
	var clock := ui.get_node("%Runtime") as Label
	check(clock.get_global_rect().end.y <= ui._status_line.get_global_rect().position.y
		and ui._status_line.get_global_rect().end.y <= ui._guidance.get_global_rect().position.y
		and ui._guidance.get_global_rect().end.y <= ui._stamina.get_global_rect().position.y,
		"clock, place and period, guidance, then stamina share a single top-left stack")
	var source:=FileAccess.get_file_as_string("res://content/ui/glass/window.gdshaderinc")
	check(source.contains("text_mask(p)") and source.contains("permitted*(fog+") and source.contains("wiped_rects[i]"),"T-U3 shader masks weather inside all text rectangles")
	ui.apply_touch_scale(85)
	ui.set_touch_enabled(true)
	for id: String in TouchLayout.IDS:
		var button:=ui.touch_control(id)
		var minimum:=48.0 if id in ["stick","sprint","interact"] else 40.0
		check(minf(button.size.x,button.size.y)>=minimum,"T-U7 touch target "+id)
	var action:=ui.touch_control("interact") as TouchActionButton
	check(action._symbol == "interact" and not action.has_meta(&"glass_surface"), "T-U7 interaction draws a plain glyph")
	ui.apply_text_scale(150)
	ui.set_mode("pause")
	ui.show_settings(GameSettings.normalize({"glass":2,"text":150}))
	for i in 4: await process_frame
	check(ui.settings_panel.shell.get_theme_stylebox("panel") is StyleBoxEmpty
		and not ui.settings_panel._nav.has_meta(&"glass_surface"),
		"settings inherit the monochrome theme over a full-screen shade without card backgrounds")
	var pane := ui.settings_panel.shell
	check(not ui._screen_stains.is_visible_in_tree(), "pause settings show no corner stains")
	ui.set_mode("menu")
	ui.show_settings(GameSettings.normalize({"glass":2,"text":150}))
	await process_frame
	var marks := ui._screen_stains
	check(marks.is_visible_in_tree() and marks.get_child_count() == 4, "menu settings show one stain per screen corner")
	var scrim := ui.menu.get_node("MenuScrim")
	check(marks.get_parent() == ui.menu and marks.z_index == ui.menu_screen.z_index
		and scrim.get_index() < marks.get_index() and marks.get_index() < ui.menu_screen.get_index(),
		"stains render above the corridor and its scrim, below the menu text")
	var stain_extent := 2.0 * minf(124.0, minf(marks.size.x, marks.size.y) * 0.24)
	var setting := pane.find_child("Setting_ui_size", true, false)
	check(setting.get_parent().get_theme_stylebox("panel") is StyleBoxEmpty, "setting rows are transparent")
	for i in marks.get_child_count():
		var mark := marks.get_child(i) as ColorRect
		var rect := mark.get_rect()
		var x := rect.position.x if i % 2 == 0 else marks.size.x - rect.end.x
		var y := rect.position.y if i < 2 else marks.size.y - rect.end.y
		check(is_zero_approx(x) and is_zero_approx(y)
			and rect.size.is_equal_approx(Vector2.ONE * stain_extent)
			and mark.mouse_filter == Control.MOUSE_FILTER_IGNORE, "double-sized stains stay pinned to their corners and accept no input")
	ui.settings_panel.set_values(GameSettings.normalize({"ui_size": 100}))
	await process_frame
	check(is_equal_approx(pane.scale.x, 1.0) and GameSettings.normalize({"ui_size": 91}).ui_size == 100,
		"interface size changes independently and invalid presets fall back to 100%")
	var original_size:=root.size
	for dimensions: Vector2i in [Vector2i(960,540),Vector2i(960,600),Vector2i(1170,540),Vector2i(1200,540)]:
		root.size=dimensions
		for i in 3: await process_frame
		check(ui.settings_panel.controls.has("glass") and ui.settings_panel._close.is_visible_in_tree() and root.get_visible_rect().grow(1.0).encloses(ui.settings_panel._close.get_global_rect()),"T-U8 large text keeps the close button reachable "+str(dimensions))
	root.size=original_size
	ui.set_menu_presentation(true, false)
	ui.apply_glass_settings(GameSettings.normalize({"quality":0}))
	var shade := ui._sheet_shade
	var copy := shade.get_child(0) as BackBufferCopy
	var close := ui.settings_panel._close
	close.grab_focus()
	ui.show_touch_layout_editor()
	await process_frame
	check(shade.is_visible_in_tree() and shade.get_index()+1 == ui._layout_editor.get_index()
		and copy.copy_mode == BackBufferCopy.COPY_MODE_VIEWPORT and copy.show_behind_parent
		and (shade.material as ShaderMaterial).get_shader_parameter(&"compact"),
		"FIX-11 low quality and reduced motion keep a compact full-screen blur below layout controls")
	check(close.get_focus_mode_with_override() == Control.FOCUS_NONE
		and close.get_mouse_filter_with_override() == Control.MOUSE_FILTER_IGNORE,
		"FIX-11 covered settings cannot receive focus or pointer input")
	ui._layout_editor.cancelled.emit()
	for i in 2: await process_frame
	check(shade.get_index()+1 == ui.settings_panel.get_index() and root.gui_get_focus_owner() == close,
		"FIX-11 closing layout restores settings and the previous focus")
	ui.settings_panel.dismiss()
	check(not shade.visible, "FIX-11 closing settings removes the menu capture")
	ui.show_selection("选择天赋", "测试", [])
	var selection := ui.selection_panel
	selection.cast_button.grab_focus()
	selection.list_scroll._velocity = Vector2(0, 720)
	selection.list_scroll.set_process(true)
	selection.cast_picker.open(StudentCast.IDS[0])
	var picker_blur := selection.cast_picker.get_node("PickerBlur") as ColorRect
	check(not selection.list_scroll.is_processing() and selection.list_scroll._velocity == Vector2.ZERO,
		"UI-02 opening character selection stops the covered list's inertia")
	check(picker_blur.is_visible_in_tree() and not shade.visible,
		"UI-01 only the picker copies the underlying talent list")
	ui.show_settings(GameSettings.normalize({"quality":0}))
	check(not picker_blur.is_visible_in_tree() and shade.visible and shade.get_index()+1 == ui.settings_panel.get_index(),
		"UI-01 another modal above the picker retains only the top capture")
	var shortcut := InputEventKey.new()
	shortcut.physical_keycode = KEY_2
	shortcut.pressed = true
	root.push_input(shortcut)
	check(selection.cast_picker.selected == StudentCast.IDS[0],
		"UI-02 character shortcuts cannot fire underneath settings")
	var escape := InputEventKey.new()
	escape.physical_keycode = KEY_ESCAPE
	escape.keycode = KEY_ESCAPE
	escape.pressed = true
	root.push_input(escape)
	check(not ui.settings_panel.visible and picker_blur.is_visible_in_tree() and not shade.visible
		and root.gui_get_focus_owner() == selection.cast_picker.cards[StudentCast.IDS[0]],
		"UI-02 closing settings restores the picker focus and its own capture")
	selection.cast_picker.close()
	check(shade.visible and root.gui_get_focus_owner() == selection.cast_button,
		"UI-02 closing the picker restores talent selection")
	ui.hide_choice()
	ui.show_choice("选择", ["甲", "乙"])
	var choices: Array[int] = []
	var capture_choice := func(index: int) -> void: choices.append(index)
	ui.choice_selected.connect(capture_choice)
	ui.show_settings(GameSettings.normalize({"quality":0}))
	root.push_input(shortcut)
	check(choices.is_empty(), "UI-02 global number keys cannot trigger a covered choice")
	ui.settings_panel.dismiss()
	root.push_input(shortcut)
	check(choices == [1], "UI-02 returning to the choice re-enables number keys")
	ui.choice_selected.disconnect(capture_choice)
	ui.hide_choice()
	ui.set_mode("play")
	ui.bag_panel.show()
	ui.choose_bag_target(["目标"], func(_index: int) -> void: pass)
	check(shade.visible and not ui._world_shade.visible and shade.get_index()+1 == ui._bag_transfer_panel.get_index(),
		"FIX-11 transfer uses one blur above the bag")
	ui._close_bag_transfer()
	check(not shade.visible and ui._world_shade.visible, "FIX-11 returning to the bag releases the modal copy")
	var phone := PhonePanel.new()
	ui.add_world_sheet(phone)
	phone.show()
	ui.bag_panel.hide()
	ui.bag_panel.show()
	check(shade.visible and shade.get_index()+1 == ui.bag_panel.get_index() and phone.get_index() < shade.get_index(),
		"FIX-11 reopening an earlier panel moves it above a later one")
	ui.hide_bag()
	phone.select("camera","","",false)
	phone._open_photo(UIArt.item("phone"),"照片",phone.flash_button)
	check(shade.visible and shade.get_index()+1 == phone._photo_cover.get_index()
		and phone._photo_cover.material == null, "FIX-11 photo viewer shares the frontmost capture")
	ui.set_mode("pause")
	check(not phone.photo_open() and not shade.visible, "FIX-11 mode change clears the photo overlay")
	phone.hide()
	ui.set_mode("play")
	check(not marks.is_visible_in_tree(), "gameplay hides screen stains")
	check(not ui._status_line.text.to_lower().contains("san") and not ui._status_card.find_child("*San*",true,false),"T-U9 status contains no numerical sanity display")
	ui.queue_free()
	await process_frame
