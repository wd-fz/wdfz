shader_type canvas_item;
render_mode unshaded;

uniform float level = -0.15;
uniform float flow_time = 0.0;
uniform float aspect = 1.7778;
uniform bool overlay_only = false;

float soft_min(float a, float b, float radius) {
	float h = max(radius - abs(a - b), 0.0) / radius;
	return min(a, b) - 0.25 * radius * h * h;
}

// All distances are in screen heights. Evaluate only the rivulet in this cell,
// including its smaller tributary. Adjacent cells meet along the continuous front.
float rivulet(vec2 p, float edge, float feed) {
	float lane = floor(p.x / 0.225);
	float seed = fract((lane + 3.73) * (lane + 0.415) * 0.477);
	float volume = fract(seed * 13.39 + 0.37);
	float width = 0.011 + 0.013 * volume;
	float x = p.x - (lane + 0.5) * 0.225 + (seed - 0.5) * 0.048;
	if (abs(x) > 0.087 || (p.y > 0.34 && abs(x) > 0.040)) {
		return edge;
	}
	float period = 2.35 + seed * 1.65;
	float cycle = fract(flow_time / period + fract(seed * 5.41));
	if (p.y > 0.34 && cycle < 0.63) {
		return edge;
	}
	float grow = smoothstep(0.0, 0.63, cycle);
	float release = smoothstep(0.63, 0.91, cycle);
	float swell = grow - release;
	float reach = 0.043 + 0.076 * volume;
	float tip = feed * (reach + (0.065 + 0.093 * seed) * swell);
	float bend = 0.012 * (seed - 0.5) + 0.006 * sin(1.13 * flow_time + 29.0 * seed);

	// A heavy bead stretches the film. After separation it accelerates while
	// the neck springs back. Each bead has fallen off screen before cycle wrap.
	float fall = max(cycle - 0.63, 0.0) * period;
	float travel = fall * (0.12 + 1.28 * fall);
	float bead_y = feed * (reach + (0.065 + 0.093 * seed) * grow) + travel;
	if (abs(p.y - bead_y) < 0.065 && abs(x) < 0.052) {
		float radius = width * (0.84 + 0.20 * seed) * grow * feed;
		radius *= smoothstep(0.0, 0.32, flow_time);
		vec2 drop = vec2(x - bend, p.y - bead_y);
		drop.y *= mix(0.75, 0.95, smoothstep(0.0, 0.15, fall));
		if (radius > 0.001) {
			edge = soft_min(edge, length(drop) - radius, 0.006);
		}
	}

	if (p.y < tip + 0.06 && abs(x) < 0.093) {
		float depth = clamp((p.y + 0.09) / (tip + 0.09), 0.0, 1.0);
		float axis = bend * depth + 0.014 * depth * (1.0 - depth) * sin(7.0 * seed + flow_time);
		float pinch = smoothstep(0.35, 0.64, cycle) - smoothstep(0.67, 0.94, cycle);
		float neck = mix(0.73, 0.14, pinch);
		float taper = mix(2.42, neck, smoothstep(0.05, 0.94, depth));
		float thread = length(vec2(x - axis, max(0.0, p.y - tip))) - width * taper * feed;
		edge = soft_min(edge, thread, width * 1.42);

		// A thinner stream joins the thicker one from one side as it stretches.
		float side = seed < 0.5 ? -1.0 : 1.0;
		float join_depth = clamp((p.y + 0.05) / (0.05 + tip * (0.39 + 0.40 * volume)), 0.0, 1.0);
		float spacing = mix(0.047, 0.006, join_depth * join_depth * swell);
		vec2 feeder = vec2(x - axis - side * spacing, max(0.0, p.y - tip * (0.39 + 0.40 * volume)));
		float small = length(feeder) - feed * width * mix(0.99, 0.44, join_depth);
		edge = soft_min(edge, small, 0.012);
	}
	return edge;
}

void fragment() {
	vec2 uv = UV;
	vec2 p = vec2(uv.x * max(aspect, 0.1), uv.y - level);
	// Fade in the film at entry and settle it below the screen at completion.
	float feed = smoothstep(-0.15, 0.12, level) * (1.0 - smoothstep(0.73, 1.05, level));
	float edge = p.y;
	if (p.y > -0.15 && feed > 0.0) {
		if (p.y < 0.15) {
			float ridge = 0.047 * sin(12.0 * p.x + 3.1 * level + 0.54 * sin(0.76 * flow_time));
			ridge += 0.023 * sin(32.0 * p.x - 4.7 * level + 0.72 * sin(flow_time + p.x * 6.0));
			ridge += 0.009 * sin(71.0 * p.x + 1.6 * level + 0.46 * flow_time);
			edge -= ridge * feed;
		}
		edge = rivulet(p, edge, feed);
	}
	float aa = max(SCREEN_PIXEL_SIZE.y * 1.05, 0.00055);
	float covered = 1.0 - smoothstep(-aa, aa, edge);

	vec2 wall_shift = (uv - vec2(0.54, 0.58)) * vec2(1.05, 0.85);
	float vignette = 1.0 - smoothstep(0.0484, 0.5041, dot(wall_shift, wall_shift));
	vec3 wall = vec3(0.0);
	if (!overlay_only && covered < 1.0) {
		float haze = sin(uv.x * 11.0 + sin(uv.y * 12.0)) * sin(uv.y * 6.0 - uv.x * 4.0);
		float grain = fract(52.982 * fract(dot(floor(FRAGCOORD.xy * 0.5), vec2(0.06711, 0.00584))));
		float tone = 0.062 + 0.066 * vignette + 0.007 * haze + 0.015 * (grain - 0.5);
		wall = tone * vec3(1.06, 0.94, 1.0);
	}

	vec3 liquid = (0.015 + 0.010 * vignette) * vec3(1.0, 0.82, 0.87);
	if (covered > 0.0 && edge > -0.055 && feed > 0.0) {
		float band = 1.0 - smoothstep(0.0, 0.006, abs(edge + 0.003));
		float soft_band = 1.0 - smoothstep(0.0, 0.026, abs(edge + 0.012));
		float light = 0.51 + 0.26 * sin(p.x * 19.0 + 1.2) + 0.20 * sin(p.x * 41.0 + uv.y * 16.0);
		float streak = smoothstep(0.65, 1.0, sin(p.x * 80.0 + uv.y * 12.0 - flow_time * 0.42));
		float highlight = band * mix(0.025, 0.35, light * light) + soft_band * (0.022 + 0.12 * streak * light);
		liquid += feed * (highlight * vec3(1.0, 0.82, 0.87) + band * light * vec3(0.094, 0.017, 0.026));
	}
	COLOR *= overlay_only ? vec4(liquid, covered) : vec4(mix(wall, liquid, covered), 1.0);
}
