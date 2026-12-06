// Ambient occlusion and sun shafts, worked out from the scene's depth buffer at half resolution.
//   R: how open a point is to the light around it (1 = fully open; lower in creases, under eaves, where things meet
//      the ground), which the composite multiplies into the picture;
//   G: how much sunlight streams past the pixel on its way to the eye (shafts through gaps in whatever stands
//      before the sun), which the composite adds.
// `DEPTH_TEXTURE` is replaced by the texture type that matches the scene's sample count (see `fn_shaders::ao`).

struct AoU {
    a: vec4<f32>,   // 1 / depth size (xy), camera near plane, tan(fov_y / 2)
    b: vec4<f32>,   // aspect, occlusion radius (m), occlusion strength, distance where it has faded out (m)
    c: vec4<f32>,   // the sun on screen (uv), how squarely the camera faces it (0..1), -
    d: vec4<f32>,   // depth size (xy), -, -
};
@group(0) @binding(0) var<uniform> U: AoU;
@group(0) @binding(1) var depth_tex: DEPTH_TEXTURE;

struct VOut {
    @builtin(position) clip: vec4<f32>,
    @location(0) uv: vec2<f32>,
};

@vertex
fn vs_main(@builtin(vertex_index) vi: u32) -> VOut {
    let x = f32((vi << 1u) & 2u);
    let y = f32(vi & 2u);
    var o: VOut;
    o.uv = vec2<f32>(x, 1.0 - y);
    o.clip = vec4<f32>(x * 2.0 - 1.0, y * 2.0 - 1.0, 0.0, 1.0);
    return o;
}

// An ordered 4x4 pattern: every pixel of a 4x4 block turns its taps by a different sixteenth, so averaging any 4x4
// block of the result (which is what the composite does) is the same as taking sixteen times the taps, with no noise left.
fn dither(p: vec2<f32>) -> f32 {
    let i = (u32(p.x) & 3u) + (u32(p.y) & 3u) * 4u;
    var m = array<f32, 16>(0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
    return (m[i] + 0.5) / 16.0;
}

fn raw_depth(uv: vec2<f32>) -> f32 {
    let size = vec2<i32>(U.d.xy);
    let c = clamp(vec2<i32>(uv * U.d.xy), vec2<i32>(0), size - vec2<i32>(1));
    return textureLoad(depth_tex, c, 0);
}

// The scene is drawn reverse-Z with the far plane at infinity: depth = near / distance along the view axis.
// View space here: x right, y up, z into the screen (metres).
fn view_pos_at(uv: vec2<f32>, depth: f32) -> vec3<f32> {
    let z = U.a.z / max(depth, 0.000001);
    let ndc = vec2<f32>(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0);
    return vec3<f32>(ndc.x * U.b.x * U.a.w * z, ndc.y * U.a.w * z, z);
}

fn view_pos(uv: vec2<f32>) -> vec3<f32> {
    return view_pos_at(uv, raw_depth(uv));
}

const TAPS: i32 = 10;
const SHAFT_STEPS: i32 = 14;

@fragment
fn fs_main(v: VOut) -> @location(0) vec4<f32> {
    let noise = dither(v.clip.xy);
    let d0 = raw_depth(v.uv);

    // ---- occlusion (after McGuire et al., "Scalable Ambient Obscurance") ----
    var ao = 1.0;
    if (d0 > 0.0 && U.b.z > 0.0) {
        let p = view_pos_at(v.uv, d0);
        if (p.z < U.b.w) {
            // the surface normal from the depth buffer itself: along each axis, the neighbour nearer in depth is
            // the one on the same surface
            let t = U.a.xy;
            let pr = view_pos(v.uv + vec2<f32>(t.x, 0.0));
            let pl = view_pos(v.uv - vec2<f32>(t.x, 0.0));
            let pd = view_pos(v.uv + vec2<f32>(0.0, t.y));
            let pu = view_pos(v.uv - vec2<f32>(0.0, t.y));
            // (at the right and bottom edges of the screen there is no neighbour on that side)
            var dx = pr - p;
            if (v.uv.x + t.x >= 1.0 || abs(pl.z - p.z) < abs(pr.z - p.z)) { dx = p - pl; }
            var dy = pd - p;
            if (v.uv.y + t.y >= 1.0 || abs(pu.z - p.z) < abs(pd.z - p.z)) { dy = p - pu; }
            let c = cross(dx, dy);
            var n = c / max(length(c), 0.0000001);
            if (n.z > 0.0) { n = -n; }

            // a sphere of the wanted radius around the point, as a disc on screen (kept to a sane number of pixels)
            let px_per_m = 0.5 * U.d.y / U.a.w / p.z;
            let px = clamp(U.b.y * px_per_m, 4.0, 56.0);
            let r_uv = vec2<f32>(px) * U.a.xy;
            let r = px / px_per_m;
            let r2 = r * r;
            let bias = 0.02 + 0.004 * p.z;
            var sum = 0.0;
            for (var i = 0; i < TAPS; i = i + 1) {
                let k = (f32(i) + 0.5) / f32(TAPS);
                let ang = (k * 3.0 + noise) * 6.2831853;
                let q = view_pos(v.uv + vec2<f32>(cos(ang), sin(ang)) * (k * r_uv));
                let w = q - p;
                let vv = dot(w, w);
                let f = max(r2 - vv, 0.0);
                sum = sum + f * f * f * max((dot(w, n) - bias) / (vv + 0.01), 0.0);
            }
            let occluded = sum * 5.0 / (r2 * r2 * r2 * f32(TAPS));
            ao = clamp(1.0 - occluded * U.b.z, 0.0, 1.0);
            ao = mix(ao, 1.0, smoothstep(U.b.w * 0.6, U.b.w, p.z));
        }
    }

    // ---- sun shafts: how much open sky lies between this pixel and the sun on screen ----
    var shaft = 0.0;
    if (U.c.z > 0.0) {
        let to_sun = U.c.xy - v.uv;
        var open = 0.0;
        for (var i = 0; i < SHAFT_STEPS; i = i + 1) {
            let s = (f32(i) + noise) / f32(SHAFT_STEPS);
            let uv = v.uv + to_sun * (s * 0.9);
            // only sky that is actually on screen counts: what lies beyond the edge is unknown (indoors it is a ceiling)
            if (uv.x >= 0.0 && uv.x <= 1.0 && uv.y >= 0.0 && uv.y <= 1.0) {
                open = open + step(raw_depth(uv), 0.0) * (1.0 - 0.5 * s);
            }
        }
        let dist = length(to_sun * vec2<f32>(U.b.x, 1.0));
        shaft = open / f32(SHAFT_STEPS) * exp(-dist * 2.6) * U.c.z;
    }
    return vec4<f32>(ao, shaft, 0.0, 1.0);
}
