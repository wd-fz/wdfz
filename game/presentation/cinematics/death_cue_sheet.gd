class_name DeathCueSheet
extends RefCounted
## Omen, contact, loss, last subjective sound, clean tail. The catalogue supplies
## their actual scene-specific timecodes. Captions belong to the sound, not a HUD notice.
const TWIN_DEPART := 4.453
const TWIN_STEP := .211
const WEATHER := ["whiteout","fog_weather","snow_weather","frost_weather"]
const FOG_STEPS := [0.,.457,.93,1.423,1.941,2.553]
# Cue onset and duration of each visible puff in seconds. The breath
# recordings swell for 550 ms before the peak of the exhale.
const BREATH_PEAK := .55
const BREATHS := [Vector2(.0,.577),Vector2(.76,.421),Vector2(1.91,.284)]
const SOUNDS := {
	"misread": ["dread.radio","death.misread","world.crackle","dread.whisper","dread.radio"],
	"patrol": ["threat.precursor","dread.steps","death.grip","threat.breath","dread.call"],
	"garage": ["world.lampFlicker","step.garage","death.shadow","threat.breath","scene.relay"],
	"car_entry": ["car.doorOpen","world.creak","death.hand","threat.breath","car.doorShut"],
	"drive_caught": ["scene.engine","dread.knock","death.hand","threat.breath","car.doorShut"],
	"drive_crash": ["scene.engine","scene.skid","death.shatter","distant.tinnitus","scene.relay"],
	"drive_return_school": ["dread.radio","world.lampFlicker","dread.call","event.bell","distant.slam"],
	"car_chase": ["scene.engine","scene.skid","death.shatter","distant.tinnitus","ui.click"],
	"san": ["distant.tinnitus","threat.heartLow","death.chalk","world.chalkScratch","foley.chalkDrop"],
	"assimilation": ["dread.call","dread.chair","world.chalkScratch","dread.whisper","foley.chalk"],
	"trash": ["foley.bag","death.trash","dread.knock","threat.breath","foley.drawerShut"],
	"liftdoor": ["lift.doorsClose","threat.breath","death.liftdoor","world.creak","lift.ding"],
	"drown": ["world.patter","anomaly.raindots","death.drown","threat.breath","world.drip"],
	"swarm": ["world.moth","world.mothThump","death.swarm","world.moth","world.moth"],
	"follow": ["world.chant","step.track","death.follow","world.chant","step.track"],
	"ring": ["world.chalkScratch","anomaly.rite","death.ring","foley.chalk","world.chalkScratch"],
	"neck": ["dread.steps","world.creak","death.neck","threat.breath","step.road"],
	"twin": ["step.roof","dread.steps","death.twin","dread.whisper","foley.door"],
	"floor": ["foley.cupFall","anomaly.cup","death.floor","threat.breath","foley.cupHit"],
	"campus_fall": ["world.flagpole","step.roof","void.fall","void.thud","void.gust"],
	"paper_sender": ["dread.knock","take.paper","death.slit","foley.paper","drop.paper"],
	"window_gaze": ["threat.breath","dread.knock","death.gaze","threat.breath","world.creak"],
	"mirror": ["world.drip","step.wet","death.twin","threat.breath","ui.click"],
	"laugh": ["distant.giggle","dread.whisper","death.laugh","threat.breath","distant.giggle"],
	"trap_out": ["take.cloth","foley.door","death.loop","dread.steps","world.creak"],
	"trap_wall": ["take.cloth","foley.stairs","death.squeeze","threat.breath","world.settle"],
	"trap_beg": ["dread.call","step.road","death.face","dread.whisper","dread.steps"],
	"void": ["void.ping","foley.door","death.void","void.gust","void.moan"],
	"crowd": ["event.liftOverload","threat.breath","death.crowd","threat.heartLow","lift.ding"],
	"abyss": ["void.gust","void.fall","death.abyss","threat.breath","void.thud"],
	"rules_knock": ["dread.knock","threat.breath","world.chalkScratch","dread.whisper","dread.call"],
	"exam_caught": ["step.tile", "dread.chair", "dread.whisper", "take.cloth", "ui.click"],
	"whiteout": ["void.gust", "threat.breath", "world.crackle", "threat.breath", "foley.brollyClose"],
	"snowman": ["drop.cloth", "world.chalkScratch", "threat.breath", "void.gust", "distant.tinnitus"],
	"snow_weather": ["void.gust", "threat.breath", "distant.tinnitus", "threat.heartLow", "void.gust"],
	"frost_weather": ["threat.breath", "threat.breath", "dread.whisper", "distant.tinnitus", "void.gust"],
	"fog_weather": ["void.gust", "step.road", "dread.whisper", "distant.tinnitus", "void.gust"],
	"freeze": ["world.creak","anomaly.cold","death.freeze","threat.breath","world.creak"],
	"deep": ["dread.chair","anomaly.feast","death.deep","dread.hum","foley.cupHit"],
	"bell": ["event.bigBell","event.bigBell","death.bell","distant.tinnitus","event.bell"],
}
const CAPTIONS := {
	"misread":["［话筒里有电流声］","［广播声变成了你的声音］","［扬声器失真］"],
	"exam_caught":["［鞋底停在椅子旁］", "交出来。", "［屏幕熄了］"],
	"whiteout":["［伞布在风里翻动］", "是谁在替我撑伞？", "［伞骨合拢，风声停了］"],
	"snowman":["［雪团落在身后］", "它没有脚印。", "［黑色眼窝贴近］"],
	"snow_weather":["［落雪打在袖口］", "手指已经握不住了。", "［雪继续落］"],
	"frost_weather":["［呼吸一下比一下浅］", "最后一口白气留在眼前。", "［听不见呼吸了］"],
	"fog_weather":["［雾里有很轻的脚步声］", "那个人停在了和我一样的位置。", "［脚步声在雾里停下］"],
	"patrol":["［灯闪了三下，走廊里有脚步］","［有人点到你的名字］","到。"],
	"garage":["［车库里只剩下灯管的嗡鸣］","［脚步停了。头顶传来低响］","［车灯亮了一下］"],
	"car_entry":["［车顶灯亮了］","［后座响了一声］","［车门关上］"],
	"drive_caught":["［一双手按在后窗上］","［后座的车门打开了］","［车门又轻轻关上］"],
	"drive_crash":["［轮胎在护栏边尖叫］","［挡风玻璃碎了］","［双闪还亮着］"],
	"drive_return_school":["［电台里响起下课铃］","前面……还是学校。","［闸门在身后合上］"],
	"car_chase":["［引擎声变尖］","［前窗裂开］","［电台停了］"],
	"san":["［耳鸣］","［心跳停了］","［粉笔落地］"],
	"assimilation":["［讲台上点到了你的名字］","［椅脚擦过地面］","［有人继续写字］"],
	"trash":["［塑料袋在桶里响］","［桶壁上有敲击声］","［桶盖扣紧］"],
	"liftdoor":["［电梯门正在合拢］","［门缝里响起呼吸声］","［电梯到层］"],
	"drown":["［雨点落在镜头上］","［雨声沉入水下］","［最后一滴水］"],
	"swarm":["［灯边有扑翅声］","［蛾翼擦过眼睑］","［扇翅声远去］"],
	"follow":["一、二、三、四。","［七双脚同时落下］","［操场上只剩脚步声］"],
	"ring":["［粉笔划过地面］","［圈合上了］","［粉笔停下］"],
	"neck":["［围栏外有脚步声］","［栏杆扭动］","［脚步远去］"],
	"twin":["［两串脚步错了半拍］","［两串脚步重合］","［楼梯门关上］"],
	"floor":["［头顶一声闷响］","［杯口里传来呼吸］","［白杯轻轻落地］"],
	"campus_fall":["［栏杆回弹，风声骤起］","［只剩风声］","［天台上的风］"],
	"paper_sender":["［窗户被拍了两下］","［纸张展开］","［最后一架纸飞机落地］"],
	"window_gaze":["［窗外有人呼吸］","［一只手按在玻璃上］","［窗框轻响］"],
	"mirror":["［水龙头滴水］","［镜里的人先迈了一步］","［灯熄了］"],
	"laugh":["［你轻轻笑了一声］","［身边的笑声同时停下］","［远处还有一声笑］"],
	"trap_out":["［衣服擦过铁门］","［铁门反复打开］","［门轴响了一下］"],
	"trap_wall":["［手掌擦过砖面］","［墙内传来呼吸声］","［砖面轻响］"],
	"trap_beg":["请问……","你知道怎么出去吗？","［脚步渐远］"],
	"void":["［门缝里传来声响］","［门上的标记变了］","［远处的低鸣］"],
	"crowd":["［满员蜂鸣］","［身后有人呼吸］","［电梯到层］"],
	"abyss":["［风从脚下升起］","［手电开关声］","［远处一声闷响］"],
	"rules_knock":["［门外响了三下］","［名牌上有粉笔摩擦声］","在吗？查寝。"],
	"bell":["［远处传来钟声］","［钟声越来越近］","［第十三下］"],
	"deep":["［椅脚挪动］","［餐具轻响］","［餐厅恢复安静］"],
	"freeze":["［窗缝发出轻响］","［布料擦过衣架］","［衣架摇晃］"],
}

# Additional actions have measured offsets in seconds; transient environmental
# sounds can be muted independently from the theme and the resolving sound.
# `around` puts one near the head instead of where the picture's subject is: radians from the gaze.
const ACTIONS := {
	"misread":[[1.42,"dread.radio",.33],[2.52,"drop.hard",.42],[3.08,"ui.click",.4]],
	"patrol":[[.38,"dread.steps",.36],[.77,"step.tile",.35],[2.88,"death2.patrol.strike",.53]],
	"garage":[[1.52,"step.garage",.40],[2.32,"step.garage",.44]],
	"car_entry":[[.40,"ui.click",.32],[3.62,"world.creak",.40]],
	"drive_caught":[[2.63,"car.doorOpen",.40]],
	"drive_crash":[[2.65,"scene.relay",.43],[3.35,"scene.relay",.36],[4.05,"scene.relay",.43]],
	"drive_return_school":[[.22,"event.bell",.16,{"lp":.3}]],
	"car_chase":[[2.65,"scene.wiper",.50],[3.42,"dread.knock",.41]],
	"san":[[.32,"threat.heartLow",.28],[.65,"threat.heartLow",.24]],
	"assimilation":[[1.58,"dread.call",.36],[4.92,"world.chalkScratch",.32]],
	"trash":[[3.75,"dread.knock",.4],[4.28,"dread.knock",.37]],
	"liftdoor":[[2.75,"world.creak",.4],[3.46,"threat.breath",.35]],
	"drown":[[.17,"world.patter",.38],[.31,"world.patter",.45],[.52,"world.patter",.4],[.66,"world.patter",.5],[.83,"world.patter",.46],
		[4.42,"threat.heartLow",.3],[4.92,"threat.heartLow",.28]],
	"swarm":[[.41,"world.moth",.31,{"around":-1.1}],[.76,"world.moth",.36,{"around":.7}],[1.23,"world.moth",.34,{"around":2.3}],[1.49,"world.moth",.4,{"around":-.5}],
		[1.72,"world.moth",.38,{"around":1.4}],[1.93,"world.moth",.44,{"around":-2.}],[2.15,"world.lampFlicker",.34],[2.27,"world.moth",.45,{"around":.4}],
		[2.44,"world.moth",.46,{"around":-1.5}],[2.60,"world.moth",.5,{"around":2.8}],[3.85,"world.mothThump",.34],[4.44,"world.moth",.3,{"around":1.9}]],
	"follow":[[1.66,"step.track",.42],[2.06,"step.track",.42],[3.74,"world.chant",.37]],
	"ring":[[1.55,"step.tile",.36],[2.32,"foley.chalk",.4]],
	"neck":[[1.82,"world.creak",.38],[3.30,"world.creak",.32]],
	"twin":[[.42,"step.roof",.35],[1.77,"step.roof",.37],[3.62,"foley.door",.26],
		[TWIN_DEPART+TWIN_STEP,"step.roof",.38],
		[TWIN_DEPART+2.*TWIN_STEP,"step.roof",.296],
		[TWIN_DEPART+3.*TWIN_STEP,"step.roof",.207]],
	"floor":[[2.54,"foley.cupHit",.35],[4.15,"world.drip",.24]],
	"campus_fall":[[1.72,"void.gust",.3],[2.95,"distant.aah",.25]],
	"paper_sender":[[.40,"dread.knock",.46],[1.48,"dread.run",.42],[1.79,"take.paper",.36,{"around":1.2}],[2.33,"take.paper",.42,{"around":-1.4}],[2.69,"foley.lockTurn",.34]],
	"window_gaze":[[2.98,"threat.breath",.35],[3.88,"dread.knock",.48]],
	"mirror":[[2.82,"world.creak",.30],[3.55,"world.crackle",.3]],
	"laugh":[[1.61,"distant.giggle",.33],[2.68,"distant.giggle",.32]],
	"trap_out":[[1.90,"foley.door",.35],[3.52,"foley.door",.31]],
	"trap_wall":[[1.50,"step.road",.36],[2.42,"step.road",.35]],
	"fog_weather":[[FOG_STEPS[1],"step.road",.31],[FOG_STEPS[3],"step.road",.43],
		[FOG_STEPS[4],"step.road",.48],[FOG_STEPS[5],"step.road",.51]],
	"frost_weather":[[BREATHS[2].x,"threat.breath",.247]],
	"exam_caught":[[.31,"step.tile",.40]],
	"trap_beg":[[2.11,"dread.whisper",.36]],
	"void":[[2.83,"void.ping",.3]],
	"crowd":[[.42,"event.liftOverload",.34],[2.23,"threat.breath",.41]],
	"abyss":[[3.04,"ui.click",.32]],
	"rules_knock":[[.30,"dread.whisper",.30],[.48,"dread.knock",.40],[.96,"dread.knock",.42],[2.13,"threat.breath",.35],[4.20,"world.chalkScratch",.4]],
}

# Where a scene needs another balance: the gains of its five sounds in order, from the first on.
const GAINS := {"frost_weather":[.414,.319],"bell":[.10,.24],"drown":[.5,.46,.78],"campus_fall":[.5,.46,.68,.95],
	"drive_crash":[.5,.9],"car_chase":[.5,.9]}

# The last sound has until the silence before the card. One that rises slowly, or says something, starts
# this many seconds before its picture, or it is cut off before anybody has heard it.
const LEAD := {"misread":.5,"patrol":.45,"san":.25,"assimilation":.5,"bell":.35,"campus_fall":.7,"trap_beg":.9,"rules_knock":.3,
	"snowman":.45,"snow_weather":.9,"frost_weather":.9,"fog_weather":.9,"void":1.5,"crowd":.3,"abyss":.35}
# Where it comes from, when that is not what the picture shows.
const LAST := {"patrol":{"bearing":2.3,"metres":16.},"trap_beg":{"bearing":-2.5,"metres":7.}}

## What is left when everything else has stopped: the one thing the picture is about, or the air around it.
## Loop -> [second, LUFS], straight from one to the next, nothing before the first or after the last.
## `under`: how far something has closed over it, water or a lid, from 0 to 1.
const HELD := {
	"misread":{"lamp":[[0,-41],[3.04,-40]]},
	"patrol":{"hum":[[0,-39],[.17,-39],[.19,-64],[.29,-64],[.31,-39],[.45,-39],[.47,-64],[.55,-64],[.57,-39],[.73,-39],[.75,-64],[.88,-64],[.92,-43],[2.3,-45]]},
	"garage":{"hum":[[0,-39],[2.8,-37],[4.3,-41]],"rumble":[[0,-40],[4.4,-40],[5.2,-52]]},
	"car_entry":{"pad_garage_calm":[[0,-37],[4.05,-38],[4.69,-46],[5.1,-60]],"under":[[.9,.2],[4.05,.3],[4.69,1]]},
	"drive_caught":{"wind":[[0,-36],[.75,-36],[2.6,-46],[3.3,-36],[4.44,-36],[5.1,-58]],"under":[[0,.5],[2.63,.5],[3.3,.1],[4.44,.1],[5.1,.9]]},
	"drive_crash":{"wind":[[0,-33],[2.5,-31]]},
	"drive_return_school":{"wind":[[0,-36],[2.6,-38],[4.9,-50]]},
	"car_chase":{"wind":[[0,-33],[2.1,-31]]},
	"assimilation":{"hum":[[0,-45],[6,-45]],"pad_in_calm":[[0,-42],[4.4,-43],[5.6,-40],[6,-40]]},
	"trash":{"hum":[[0,-42],[4.3,-46]],"pad_in_calm":[[0,-39],[4.3,-43],[4.8,-55]],"under":[[0,.2],[2.46,.6],[4.3,.85],[4.8,1]]},
	"liftdoor":{"lift":[[0,-39],[4,-40],[4.8,-47]]},
	"drown":{"rain":[[0,-23],[2.5,-21],[3.1,-32],[4.6,-38],[4.95,-50]],"under":[[1,0],[3,1],[4.8,1],[4.85,0]]},
	"swarm":{"lamp":[[0,-39],[1.6,-37],[2.5,-43]]},
	"follow":{"wind":[[0,-41],[6,-41]]},
	"neck":{"wind":[[0,-37],[2.5,-38],[2.7,-60],[4.8,-60],[5.1,-38],[5.4,-38]]},
	"twin":{"wind":[[0,-35],[2.5,-36],[2.8,-46],[4,-46],[5.2,-37],[5.8,-37]]},
	"floor":{"wind":[[0,-38],[.8,-36],[2.2,-40]]},
	"campus_fall":{"wind":[[0,-36],[.8,-30],[2.4,-20],[3.6,-17],[3.7,-60],[4.5,-60],[4.6,-37],[5,-37]]},
	"paper_sender":{"pad_in_calm":[[0,-42],[2.6,-42]]},
	"window_gaze":{"pad_in_calm":[[0,-43],[1.1,-43]]},
	"mirror":{"hum":[[0,-40],[5.36,-40]]},
	"trap_out":{"wind":[[0,-39],[5.4,-39]]},
	"trap_wall":{"wind":[[0,-37],[3.2,-40],[4.2,-50],[5.1,-50],[5.2,-38],[5.6,-38]],"under":[[1,0],[4.2,1],[5.1,1],[5.2,0]]},
	"trap_beg":{"wind":[[0,-39],[2.7,-42]]},
	"void":{"void":[[0,-34],[3.6,-36],[4.6,-48]]},
	"crowd":{"lift":[[0,-35],[3.9,-39],[4.8,-46]]},
	"abyss":{"void":[[0,-36],[2,-44]],"wind":[[0,-44],[.9,-32],[2.25,-24],[4.3,-20]]},
	"rules_knock":{"pad_in_calm":[[0,-43],[6.5,-43]]},
	"exam_caught":{"hum":[[0,-43],[3.7,-43]],"pad_in_calm":[[0,-40],[3.7,-40]]},
	"whiteout":{"wind":[[0,-27],[2.2,-23],[3,-31],[4.82,-33]],"under":[[2.2,0],[3,.5],[4.8,.5]]},
	"snowman":{"wind":[[0,-32],[2,-33],[3.5,-40],[4.5,-47]],"under":[[2,0],[3.5,.6],[4.5,.9]]},
	"snow_weather":{"wind":[[0,-31],[2.45,-33],[3.6,-39],[4.3,-39],[4.4,-33],[4.7,-33]],"under":[[1.6,0],[3.4,.7],[4.1,.7],[4.4,0]]},
	"frost_weather":{"far_wire":[[0,-43],[4.2,-43]]},
	"fog_weather":{"pad_day_calm":[[0,-43],[4.9,-43]]},
	"freeze":{"far_wire":[[0,-43],[5,-43]]},
	"deep":{"pad_in_calm":[[0,-41],[3.4,-43]]},
	"bell":{"wind":[[0,-40],[5,-40]]},
}


static func _score(id: String) -> String:
	return id if SOUNDS.has(id) else String(DeathSceneCatalog.PREVIEW_FAMILIES.get(id,id))


## The loops that still sound at this point of the scene, for AudioFx.update().
static func held(id: String, t: float) -> Dictionary:
	var out := {}
	var family := _score(id)
	var lines: Dictionary = HELD.get(family,{})
	var seconds := t*float(DeathSceneCatalog.SCENES[family][2])
	for name: String in lines:
		var line: Array = lines[name]
		if name != "under" and (seconds < line[0][0] or seconds > line[-1][0]): continue
		var value := float(line[0][1])
		for i in range(1,line.size()):
			value = lerpf(value,float(line[i][1]),clampf(inverse_lerp(line[i-1][0],line[i][0],seconds),0,1))
		out[name] = value
	return out


static func script_for(id: String) -> Array:
	var family := _score(id)
	var sounds: Array = SOUNDS[family]
	var captions: Array = CAPTIONS[family]
	var b: Dictionary = DeathSceneCatalog.BEATS[id]
	var loss := float(b.jolt) if b.jolt >= 0 else float(b.loss[0]) + .04
	var impact_gain := .68 if b.budget == "strong" else (.48 if b.budget == "soft" else .34)
	var length := float(DeathSceneCatalog.SCENES[family][2])
	var lead := float(LEAD.get(family,0.))/length
	var last := {"k":.43,"last":true,"lead":lead,"subtitle":captions[2]}
	last.merge(LAST.get(family,{}))
	var rows := [
		[0.0,sounds[0],{"k":.5,"ambient":true,"subtitle":captions[0]}],
		[b.contact[0],sounds[1],{"k":.46,"ambient":true}],
		[loss,sounds[2],{"k":impact_gain,"subtitle":captions[1]}],
		[b.last[0],sounds[3],{"k":.38,"lp":.24,"cinematic_close":true,"ambient":true}],
		[b.coda[0]-lead,sounds[4],last],
	]
	# What the scene is known by.
	rows[1 if String(sounds[1]).begins_with("death.") else 2][2]["theme"] = true
	var opening: Array = GAINS.get(family,[])
	for i in opening.size(): rows[i][2].k = opening[i]
	for extra: Array in ACTIONS.get(family,[]):
		var time := float(extra[0])/length
		var opts := {"k":extra[2],"ambient":extra[1] != "death2.patrol.strike"}
		if extra.size() > 3: opts.merge(extra[3])
		if id == "rules_knock" and extra[0]==.30: opts["subtitle"] = "门外：「在。」——是我的声音。"
		if id == "rules_knock" and extra[0]==4.20: opts["subtitle"] = "门牌上的名字，被人又描了一遍。"
		rows.append([time,extra[1],opts])
	rows.sort_custom(func(a: Array,b: Array) -> bool: return a[0]<b[0])
	return rows


## The same for a cause that is known by now, in the time DeathSceneCatalog.sample_time() leaves it: what falls
## into the cuts goes, but for the blow itself, and the end begins early enough to be heard.
static func short_script_for(id: String) -> Array:
	var b: Dictionary = DeathSceneCatalog.BEATS[id]
	var length := float(DeathSceneCatalog.SCENES[id][2])
	var captions: Array = CAPTIONS[_score(id)]
	var rows := []
	for row: Array in script_for(id):
		var opts: Dictionary = row[2]
		var at := .6*float(row[0])/float(b.omen[1])
		if opts.has("last"):
			at = 1.2-clampf(float(opts.lead)*length+.15,.15,.55)
			opts.lead = (1.2-at)/DeathSceneCatalog.SHORT_SECONDS
		elif id == "campus_fall" and row[1] == "void.thud":
			at = 1.2                     # the ground comes with the second cut
			opts["stays"] = true
		elif row[0] >= b.omen[1]:
			at = 1.2-(float(b.loss[1])-float(row[0]))*length
			if opts.has("theme"):
				at = clampf(at,.6,.75)
				opts["subtitle"] = captions[1]
			elif at < .6 or at >= 1.2: continue
		rows.append([at/DeathSceneCatalog.SHORT_SECONDS,row[1],opts])
	rows.sort_custom(func(a: Array,c: Array) -> bool: return a[0]<c[0])
	return rows


## The sound a scene ends on, which is all that others hear of it: its name, and how long to let it be heard.
static func last_sound(id: String) -> Array:
	var family := _score(id)
	return [SOUNDS[family][4],1.2+float(LEAD.get(family,0.))]
