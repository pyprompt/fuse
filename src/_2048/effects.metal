#include <metal_stdlib>
using namespace metal;

float beam(float x, float width) {
    float u = x / width;
    return exp2(-u*u);
}

[[ stitchable ]] half4 forgeLight(float2 p, half4 color, float2 size,
                                 float2 origin, float time, float progress, float material) {
    if (color.a < 0.001h) return color;
    float2 uv = p / max(size, float2(1.0));
    float2 q = uv - 0.5;
    float3 base = float3(color.rgb) / float(color.a);
    float luminance = dot(base, float3(.28,.61,.11));
    float pulse = abs(sin(progress*3.14159265));
    float3 ice = float3(.65,.86,1.0);
    float3 fire = float3(.46,.29,1.0);
    float2 rim = min(uv, 1.0-uv);
    float edge = min(rim.x,rim.y);
    float3 light;
    if (material < 0.5) {
        // Match the rounded glass rim, leaving the cells matte.
        float2 corner = max(abs(q)-.419, float2(0.));
        float inset = .081-length(corner);
        float3 tint = mix(ice,fire,uv.x);
        light = tint * (.16+.46*pulse) * beam(inset,.013);
        light += tint * pulse * .14 * beam(inset,.075);
    } else {
        // Sweep a slim highlight across the wordmark.
        float logo = step(1.5,material);
        float stripe = q.x + .36*q.y - (progress-.5)*1.8;
        float shine = logo*.32*beam(stripe,.09);
        float polished = smoothstep(.16,.50,luminance);
        float bevel = beam(edge-.028,.018) * (1.0-logo);
        light = ice * (shine*polished + bevel*.29);
        float wave = beam(length(q)-.42*pulse,.09);
        light += pulse * (fire*(.8*bevel+.46*wave+.18)+.18*ice) * polished;
    }
    return half4(half3(saturate(base+light))*color.a, color.a);
}

// One local pass per collision. Each angular sector supplies a spark, so
// the pixel cost doesn't grow with the number of trails in the burst.
[[ stitchable ]] half4 impact(float2 p, half4 color, float2 size, float2 origin,
                              float time, float progress, float seed, float power) {
    float t = saturate((time-.075)/.53);
    float2 q = p / max(size,float2(1.0)) - .5;
    float r = length(q);
    if (r > .5 || t <= 0.0 || t >= 1.0) return half4(0.0h);
    float flight = t*(2.0-t);
    float fade = smoothstep(0.0,.07,t)*(1.0-smoothstep(.35,1.0,t));
    float hue = fract(seed*.237);
    float3 tint = mix(float3(.08,.72,1.0),float3(1.0,.32,.035),step(.5,hue));
    tint = mix(tint,float3(.77,.24,1.0),power);
    float front = r-.10-.33*flight;
    float shock = beam(front,.006)+.38*beam(front,.034)+.42*beam(front+.038,.003);
    float flare = beam(q.y,.005)*beam(q.x,.32)+beam(q.x,.006)*beam(q.y,.13);
    flare = (flare + beam(r,.135))*beam(t-.09,.14);
    float sector = atan2(q.y,q.x+.00001)*4.456338 + seed + .26*t;
    float id = floor(sector);
    float h = fract(sin(id*17.1+seed)*1643.1);
    float crossDist = (fract(sector)-.25-.5*h)*r*.2244;
    float along = r-.105-flight*(.16+.225*h);
    float tail = beam(along, .009+.036*(1.0-t));
    float spark = tail*(beam(crossDist,.0038)+.24*beam(crossDist,.012));
    float intensity = (shock+flare+spark*1.65)*fade*(1.0+.3*power);
    float3 rgb = mix(tint,float3(1.0),smoothstep(.38,1.45,intensity));
    float alpha = saturate(intensity)*(1.0-smoothstep(.46,.5,r));
    return half4(half3(rgb*alpha),half(alpha))*color.a;
}


float stars(float2 p, float t) {
    float2 cell = floor(p);
    float2 h = fract(sin(float2(dot(cell,float2(71.3,17.9)),dot(cell,float2(43.1,83.5))))*1534.7);
    float2 d = fract(p)-.14-.72*h;
    float r2 = dot(d,d);
    float glow = .6+.4*sin(6.28*h.x+t*(.5+h.y));
    float star = exp2(-r2*2400.)+.21*exp2(-r2*135.);
    if (h.y>.94) star += beam(d.x,.009)*beam(d.y,.1)+beam(d.y,.009)*beam(d.x,.09);
    return star*glow;
}

[[ stitchable ]] half4 aurora(float2 p, half4 color, float2 size, float2 origin, float time, float progress) {
    float2 uv = p/max(size,float2(1.));
    float x = uv.x, y = uv.y;
    float3 mint = float3(.07,.82,.86), violet = float3(.55,.21,1.);
    float3 sky = float3(.035,.035,.115);
    float pulse = abs(sin(progress*3.14159));
    sky += (.13+.14*pulse)*(mint*beam(x,.25)+violet*beam(x-1.,.26))*beam(y-.5,.28);
    sky += float3(.26,.31,.4)*stars(p/17.+12.,0.);
    return half4(half3(sky),1.h);
}

[[ stitchable ]] half4 ribbon(float2 p, half4 color, float2 size, float2 origin, float time, float progress, float bottom) {
    float2 uv = p/max(size,float2(1.));
    if (bottom > .5) uv = 1.-uv;
    float t = time*.42 + bottom*2.;
    float d = uv.y-.39-.23*sin(5.*uv.x+t)-.12*cos(9.*uv.x-t);
    float3 tint = mix(float3(.55,.21,1.),float3(.07,.82,.86),smoothstep(.1,.9,uv.x));
    float glow = .25*beam(d,.48)+.28*beam(d,.13)+.22*beam(d,.014);
    float star = stars(p/35.+float2(0.,time*.075),time);
    float fade = 1.-smoothstep(.8,1.,uv.y);
    return half4(half3(saturate(tint*glow+star*.75)*fade),half(saturate(glow+star)*fade));
}
