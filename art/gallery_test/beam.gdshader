shader_type canvas_item;
// Lanterna: multiplica o que já está no ecrã para desfazer a noite, em faixas curvas.
// Por cima leva uma cor de luz fixa e um rebordo de 1 px, para o cone se ler igual no tapete e no ladrilho.
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform vec2 facing = vec2(0.0, 1.0);
uniform float beam_range = 96.0;
uniform float half_angle = 0.61;
uniform vec3 night = vec3(0.46, 0.58, 0.50);
uniform vec3 warm = vec3(1.14, 1.06, 0.84);
// O guarda que segura a lanterna fica por cima da luz dele: os píxeis do seu frame não se pintam.
uniform sampler2D own_sheet : filter_nearest;
uniform vec4 own_src = vec4(0.0);  // o frame na folha: x, y, largura, altura
uniform vec2 own_at = vec2(0.0);  // canto do sprite no mundo, em píxeis
uniform bool own_flip = false;
uniform bool own_mask = false;  // desligado quando alguma coisa o tapa: aí o que está à frente dele leva a luz
const vec3 LAMP = vec3(0.98, 0.90, 0.62);
const float TINT = 0.34;  // quanto a cor da luz pinta por cima do que ilumina

varying vec2 local_pos;
varying vec2 world_pos;

void vertex() {
	local_pos = VERTEX;
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	// Tudo em píxeis do jogo, para as faixas não ficarem lisas quando a janela amplia.
	vec2 w = floor(world_pos);
	vec2 p = local_pos - fract(world_pos);
	float t = length(p) / beam_range;
	float a = abs(atan(p.x * facing.y - p.y * facing.x, dot(p, facing))) / half_angle;
	float v = 1.0 - (pow(t, 1.5) * 0.62 + pow(a, 2.2) * 0.5);
	float bayer = mod(w.x, 2.0) + 2.0 * mod(w.y, 2.0);
	bayer = (bayer == 1.0 ? 2.0 : bayer == 2.0 ? 3.0 : bayer == 3.0 ? 1.0 : 0.0) / 3.0;
	v += (bayer - 0.5) * 0.14;
	float lv = v > 0.72 ? 1.0 : v > 0.5 ? 0.78 : v > 0.28 ? 0.56 : 0.38;
	vec3 lit = texture(screen_tex, SCREEN_UV).rgb * mix(vec3(1.0), warm / night, lv);
	lit = mix(lit, LAMP, TINT * lv);
	// rebordo nos dois lados e na ponta; junto à lanterna não, que aí o cone é estreito demais
	float side = (1.0 - a) * half_angle * length(p);
	float tip = (1.0 - t) * beam_range;
	if ((side < 1.0 || tip < 1.0) && length(p) > 6.0) {
		lit = mix(lit, LAMP, 0.8);
	}
	vec2 q = w - own_at;
	if (own_mask && q.x >= 0.0 && q.y >= 0.0 && q.x < own_src.z && q.y < own_src.w) {
		if (own_flip) {
			q.x = own_src.z - 1.0 - q.x;
		}
		if (texelFetch(own_sheet, ivec2(own_src.xy + q), 0).a > 0.5) {
			lit = texture(screen_tex, SCREEN_UV).rgb;
		}
	}
	COLOR = vec4(lit, 1.0);
}
