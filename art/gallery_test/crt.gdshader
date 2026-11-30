shader_type canvas_item;
// The monitor glass: dark corners, grain, a rolling band and static when the camera switches.
// All on the game's pixel grid; the dark is an ordered dither like the art, not a gradient.
uniform float noise = 0.0;
uniform bool still = false;  // reduced effects: the static holds still instead of flickering

const vec2 RES = vec2(480.0, 270.0);
const float LEVELS = 5.0;

float rnd(vec2 p, float t) {
	return fract(sin(dot(p + t, vec2(12.9898, 78.233))) * 43758.5453);
}

float bayer(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	int m[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return float(m[y * 4 + x]) / 16.0;
}

void fragment() {
	vec2 px = floor(UV * RES);
	vec2 c = (px + 0.5) / RES - 0.5;
	float t = floor(TIME * 18.0);
	float d = smoothstep(0.5, 0.72, length(c * vec2(1.0, 0.9))) * 0.45;
	float dark = floor(d * LEVELS + bayer(px)) / LEVELS;
	float band = step(fract(px.y / RES.y + floor(TIME * 12.0) / RES.y * 1.5), 0.03) * 0.035;
	float grain = rnd(px, t) * 0.035;
	vec4 live = dark > 0.0 ? vec4(0.0, 0.0, 0.0, dark) : vec4(0.8, 1.0, 0.85, band + grain);
	float snow = rnd(floor(px / vec2(2.0, 1.0)), still ? 0.0 : t);
	COLOR = noise > 0.001 ? vec4(vec3(snow * 0.8), noise) : live;
}
