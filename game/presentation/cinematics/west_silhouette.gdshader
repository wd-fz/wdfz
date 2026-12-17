shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// Project the school's window-shadow mesh onto the depth of the
// recessed panes. Room depth still changes the silhouette's parallax.
varying vec2 panel;
varying float rim;
varying vec3 local;

void vertex() {
	vec3 eye = CAMERA_POSITION_WORLD-MODEL_MATRIX[3].xyz;
	float height = .952+.087*INSTANCE_CUSTOM.x;
	float sign_x = INSTANCE_CUSTOM.y>.5 ? 1. : -1.;
	float lean = sign_x*(.089+INSTANCE_CUSTOM.z*.214)*smoothstep(1.443,1.593,VERTEX.y);
	vec2 axis = vec2(cos(lean),sin(lean));
	vec2 neck = vec2(0.,1.538);
	vec2 pose = mat2(axis,vec2(-axis.y,axis.x))*(VERTEX.xy-neck)+neck;
	float depth = .293-.58*VERTEX.z+INSTANCE_CUSTOM.w*.208;
	vec2 shift = depth*(eye.xy-vec2(0.,1.584))/max(1.,eye.z+depth);
	panel = pose*height+clamp(shift,vec2(-.114,-.073),vec2(.114,.091));
	panel.x += sign_x*(.358+INSTANCE_CUSTOM.w*.061);
	local = VERTEX;
	VERTEX = vec3(panel,.081+.044*local.z);
	rim = smoothstep(.49,.96,1.-abs(NORMAL.z));
}

void fragment() {
	if (panel.y<1.161 || panel.y>2.333 || abs(panel.x)>.865) discard;
	float collar = 1.-smoothstep(.015,.061,abs(local.y-1.49+.245*abs(local.x)));
	vec3 ink = vec3(.051,.067,.079)+vec3(.074,.085,.091)*rim+collar*vec3(.033,.041,.045);
	ALBEDO = OUTPUT_IS_SRGB ? ink : pow(ink,vec3(2.06));
}
