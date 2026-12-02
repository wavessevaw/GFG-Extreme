// SPDX-License-Identifier: GPL-3.0-or-later
texture BladeSource : COLOR;
sampler BladeSampler {
    Texture = BladeSource;
    MinFilter = POINT; MagFilter = POINT; MipFilter = POINT;
    AddressU = CLAMP; AddressV = CLAMP;
};
void BladeVS(uint id : SV_VertexID, out float4 pos : SV_Position, out float2 uv : TEXCOORD0) {
    uv = float2((id << 1) & 2, id & 2);
    pos = float4(uv * float2(2,-2) + float2(-1,1), 0, 1);
}
float BladeL(float2 uv, float2 offset) {
    return dot(tex2D(BladeSampler, uv + offset * float2(BUFFER_RCP_WIDTH, BUFFER_RCP_HEIGHT)).rgb,
               float3(.2126,.7152,.0722));
}
float4 BladePS(float4 pos : SV_Position, float2 uv : TEXCOORD0) : SV_Target {
    float4 c = tex2D(BladeSampler,uv);
#if BUFFER_COLOR_SPACE == 1
    float y = dot(c.rgb,float3(.2126,.7152,.0722));
    float l=BladeL(uv,float2(-1,0)), r=BladeL(uv,float2(1,0));
    float t=BladeL(uv,float2(0,-1)), b=BladeL(uv,float2(0,1));
    float ll=BladeL(uv,float2(-2,0)), rr=BladeL(uv,float2(2,0));
    float tt=BladeL(uv,float2(0,-2)), bb=BladeL(uv,float2(0,2));
    float nearBand=y-.25*(l+r+t+b);
    float wideBand=y-.25*(ll+rr+tt+bb);
    float span=max(max(max(l,r),max(t,b)),y)-min(min(min(l,r),min(t,b)),y);
    float variation=abs(l-y)+abs(r-y)+abs(t-y)+abs(b-y);
    float edge=(abs(r-l)+abs(b-t))/(variation+.008);
    float gate=(1-.70*smoothstep(.48,.98,edge))*smoothstep(.012,.065,span)
              *(1-smoothstep(.28,.65,span));
    // Redistribute curvature between the one- and two-pixel scales.
    // Attenuate isolated peaks; reserve positive correction for a ridge
    // whose curvature recurs along the perpendicular direction.
    float target=-.20+.36*(1-smoothstep(.045,.15,span));
    // A ridge survives only if its transverse curvature repeats on both sides.
    float nw=BladeL(uv,float2(-1,-1)), ne=BladeL(uv,float2(1,-1));
    float sw=BladeL(uv,float2(-1,1)), se=BladeL(uv,float2(1,1));
    float hi=max(max(max(ll,rr),max(tt,bb)),max(max(nw,ne),max(sw,se)));
    float lo=min(min(min(ll,rr),min(tt,bb)),min(min(nw,ne),min(sw,se)));
    gate*=1-smoothstep(.32,.60,max(hi,y)-min(lo,y));
    float cx=y-.5*(l+r), cy=y-.5*(t+b);
    float rx=sign(cx)*max(0.,min(abs(cx),min(sign(cx)*(t-.5*(nw+ne)),sign(cx)*(b-.5*(sw+se)))));
    float ry=sign(cy)*max(0.,min(abs(cy),min(sign(cy)*(l-.5*(nw+sw)),sign(cy)*(r-.5*(ne+se)))));
    float ridge=(rx*abs(rx)+ry*abs(ry))/(abs(rx)+abs(ry)+.002);
    float correction=clamp(gate*(target*wideBand-.70*nearBand+.55*ridge),-.18*span,.18*span);
    c.rgb+=clamp(correction,-min(c.r,min(c.g,c.b)),1-max(c.r,max(c.g,c.b)));
#endif
    return c;
}
technique KedavraBlade { pass { VertexShader=BladeVS; PixelShader=BladePS; } }
