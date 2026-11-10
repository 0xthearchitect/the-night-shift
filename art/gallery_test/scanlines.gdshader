shader_type canvas_item;
uniform float rows = 272.0;
void fragment() {
	COLOR = vec4(0.0, 0.0, 0.0, mod(floor(UV.y * rows), 2.0) < 1.0 ? 0.07 : 0.0);
}
