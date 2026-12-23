shader_type spatial;

// Paper coordinates in metres, independent of the camera and screen size.
uniform vec3 tip;
uniform vec3 grip;
uniform vec3 wrist;
uniform vec3 stock : source_color = vec3(.902, .877, .804);
uniform vec3 print_color : source_color = vec3(.16, .18, .214);
varying vec2 page;

void vertex() {
	page = VERTEX.xz;
}

float rule(vec2 p, float length_from, float length_to, float at, float width, float pixel) {
	float d = abs(p.y - at);
	float cover = clamp(.5 + (.5 * width - d) / pixel, 0., min(1., width / pixel));
	return cover * step(length_from, p.x) * step(p.x, length_to);
}

// Soft projection of the pen cone and the hand in the window light.
// The penumbra opens as the nib lifts between strokes.
float shadow(vec2 p, vec3 a, vec3 b, vec2 widths) {
	vec2 ray = vec2(.38, .23);
	vec2 delta = b.xz - a.xz + ray * (b.y - a.y);
	vec2 v = p - a.xz - ray * a.y;
	float t = clamp(dot(v, delta) / max(dot(delta, delta), .0000001), 0., 1.);
	float h = max(mix(a.y, b.y, t), 0.);
	float radius = mix(widths.x, widths.y, t) + .44 * h;
	float dist = length(v - t * delta);
	return (1. - smoothstep(0., radius, dist)) / (1. + 33. * h);
}

void fragment() {
	vec2 p = page;
	float pixel = max(.00002, fwidth(p.y));
	float lines = rule(p, -.073, .073, -.055, .00059, pixel)
		+ rule(p, -.073, .073, -.053, .00024, pixel)
		+ rule(p, -.073, .073, .033, .00054, pixel);
	// The right end of the name line is missing on the exam form.
	lines += rule(p, -.046, .022, .02, .00038, pixel)
		+ rule(p, .03, .034, .02, .00038, pixel);
	float row = clamp(round((p.y - .047) / .0103), 0., 5.);
	lines += .47 * rule(p, -.07, .07, .047 + row * .0103, .00023, pixel);
	vec2 cell = floor(p * vec2(2440., 4380.));
	float grain = fract(52.982 * fract(dot(cell, vec2(.06711, .00584)))) - .5;
	float shade = .49 * shadow(p, tip, grip, vec2(.0018, .006))
		+ .61 * shadow(p, grip, wrist, vec2(.029, .057));
	vec3 albedo = mix(stock, print_color, .8 * min(lines, 1.));
	// Two faded rules on the binding margin and a short registration
	// stroke leave the open section of the signature line untouched.
	float left = abs(p.x + .073);
	float left_ink = 1. - smoothstep(.00019, .00019 + pixel, min(left, abs(p.x + .0708)));
	float perforation = 1. - smoothstep(.00012, .00012 + pixel, abs(p.x + .065));
	perforation *= step(.48, fract(p.y * 220.)) * (1. - step(.75, pixel * 220.));
	float mark = rule(p, -.071, -.058, -.042, .00091, pixel);
	albedo = mix(albedo, vec3(.409, .139, .091), .58 * clamp(left_ink + mark + perforation, 0., 1.));
	ALBEDO = albedo * (1. + .039 * grain - shade);
	ROUGHNESS = .91;
}
