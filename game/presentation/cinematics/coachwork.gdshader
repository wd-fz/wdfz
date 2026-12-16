shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// The native school saloon uses +X for its nose and +Y for height.
// Reflections read the shell normals in metres, independent of the bay.
uniform vec4 paint : source_color = vec4(0.48,0.56,0.59,1.0);
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
uniform bool glass = false;
uniform bool highway = false;
uniform bool street = false;
varying vec3 local;
varying vec3 normal_l;
varying vec3 toward;

void vertex() {
	local = VERTEX;
	normal_l = NORMAL;
	toward = (CAMERA_POSITION_WORLD-(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz)*mat3(MODEL_MATRIX);
}

float band(float d, float width) {
	float aa = max(0.0005, fwidth(d)*0.66);
	return 1.0-smoothstep(width-aa,width+aa,abs(d));
}

void fragment() {
	vec3 n = normalize(normal_l);
	vec3 v = normalize(toward);
	vec3 r = reflect(-v,n);
	float edge = pow(1.0-max(dot(n,v),0.0),3.0);
	float sky = smoothstep(0.03,0.86,r.y);
	float grain_y = texture(grain,UV).g;
	vec3 cold = vec3(0.54,0.79,0.91);
	// A pair of long luminaires and a softer strip along the horizon.
	vec3 ceiling = local+r*(2.64-local.y)/max(0.06,r.y);
	vec2 frame = abs(mod(ceiling.xz+vec2(1.96,1.43),vec2(4.0,3.6))-vec2(2.0,1.8));
	float tubes = band(frame.y-0.083,0.031)*(1.0-smoothstep(0.71,0.79,frame.x))*sky;
	float strip = band(r.y+0.062+local.x*0.013,0.017);
	vec3 ambient = cold*(0.017+0.087*sky+0.036*edge);
	float shine = tubes*0.185+strip*0.047;
	if (highway) {
		ambient *= vec3(0.79,0.87,0.94);
		shine = 0.042*band(r.y-0.061,0.022);
	}
	ROUGHNESS = glass ? 0.36 : 0.57;
	METALLIC = glass ? 0.21 : 0.28;
	SPECULAR = glass ? 0.15 : 0.12;
	if (glass) {
		float top = smoothstep(0.986,1.44,local.y);
		float rear = step(0.21,-n.x);
		float wire = band(fract((local.y-0.951)*14.3)-0.5,0.018)*rear;
		ALBEDO = vec3(0.013,0.023,0.027);
		EMISSION = ambient*(0.091+0.193*top)+cold*(0.67*shine+0.012*top);
		EMISSION += vec3(0.132,0.069,0.036)*wire;
	} else {
		float belt = band(local.y-0.871-0.014*local.x,0.006)*smoothstep(0.72,0.85,abs(n.z));
		// Follow the three recessed door seams even where the modelling
		// tolerances put their rubber inlays just under the paint skin.
		float taper = smoothstep(0.37,0.51,local.y)*0.2+0.8-smoothstep(0.51,0.86,local.y);
		vec3 dist = abs(local.x-vec3(-1.02,-0.25,0.80)+taper*vec3(0.06,0.025,0.13));
		float side = smoothstep(0.805,0.864,abs(local.z))*smoothstep(0.36,0.397,local.y);
		float seam = band(min(dist.x,min(dist.y,dist.z)),0.004)*side*(1.0-smoothstep(0.864,0.93,local.y));
		float grip = min(abs(local.x+0.79),abs(local.x-0.29));
		float handle = (1.0-smoothstep(0.059,0.079,grip))*side;
		float recess = handle*band(local.y-0.773,0.021);
		float chrome = handle*band(local.y-0.789,0.006);
		float finish = 1.0-0.91*seam-0.78*recess;
		ALBEDO = paint.rgb*(0.41+grain_y*0.32)*finish;
		EMISSION = (ambient*(0.68+0.31*grain_y)+cold*(shine+0.056*belt))*finish+cold*chrome*0.166;
	}
	if (street) {
		// The wall and its uprights pass through the side glass as the car
		// leaves the frame. Keep the reflection fixed to the ground.
		vec3 w = (MODEL_MATRIX*vec4(local,1.)).xyz;
		vec3 ray = mat3(MODEL_MATRIX)*r;
		vec3 reflected = w+ray*(3.7/max(.32,abs(ray.x)));
		float post = band(fract(reflected.z*.347)-.5,.034);
		float broad = smoothstep(-.19,.53,ray.y)*(.97-.57*post);
		float rim = band(local.y-.932,.016)*smoothstep(.6,.86,abs(n.z));
		vec3 reflection = vec3(.72,.871,.956)*broad;
		EMISSION += glass ? reflection*.148 : reflection*.11 + vec3(.096,.114,.13)*rim;
		EMISSION += (glass ? vec3(.012,.022,.029) : paint.rgb*.13);
	}
	if (OUTPUT_IS_SRGB) {
		EMISSION = pow(max(EMISSION,vec3(0.0)),vec3(0.58))*0.72;
	}
}
