// SPDX-License-Identifier: GPL-3.0-or-later
// Independent 90 Hz reference. Textured layers at distinct depths, a pinhole
// camera and a screen-space reticle. No optical flow or prior frame is used.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include <random>
#include <vector>
// Stable C ABI subset. Link with libcairo.so.2 or replace by <cairo.h>.
extern "C" {
struct cairo_t;
struct cairo_surface_t;
cairo_surface_t *cairo_image_surface_create(int,int,int);
unsigned char *cairo_image_surface_get_data(cairo_surface_t *);
cairo_t *cairo_create(cairo_surface_t *);
void cairo_surface_flush(cairo_surface_t *);
void cairo_surface_destroy(cairo_surface_t *);
void cairo_destroy(cairo_t *);
void cairo_scale(cairo_t*,double,double);
void cairo_set_source_rgba(cairo_t*,double,double,double,double);
void cairo_move_to(cairo_t*,double,double);
void cairo_line_to(cairo_t*,double,double);
void cairo_set_line_width(cairo_t*,double);
void cairo_stroke(cairo_t*);
void cairo_rectangle(cairo_t*,double,double,double,double);
void cairo_fill(cairo_t*);
void cairo_arc(cairo_t*,double,double,double,double,double);
}
using namespace std;
using Pixel=uint32_t;
using F4=float __attribute__((vector_size(16)));
constexpr int W=1280,H=800,S=2,U=3000,V=1360;
constexpr float focus=772;
static cairo_t *c;
static mt19937 gen(231907);
static int roll(int n){return gen()%n;}
static void paint(int rgb,float a=1){cairo_set_source_rgba(c,(rgb>>16&255)/255.,(rgb>>8&255)/255.,(rgb&255)/255.,a);}
static void rect(double x,double y,double w,double h,int col,float a=1){paint(col,a);cairo_rectangle(c,x,y,w,h);cairo_fill(c);}
static void line(double x,double y,double r,double s,double width,int col,float a=1){
    paint(col,a);cairo_set_line_width(c,width);cairo_move_to(c,x,y);cairo_line_to(c,r,s);cairo_stroke(c);
}
static void dot(double x,double y,double r,int col,float a=1){paint(col,a);cairo_arc(c,x,y,r,0,6.283185307);cairo_fill(c);}
static void poly(initializer_list<double> xy,int col,float a=1){
    paint(col,a);auto p=xy.begin();cairo_move_to(c,p[0],p[1]);
    for(p+=2;p!=xy.end();p+=2)cairo_line_to(c,p[0],p[1]);
    cairo_fill(c);
}
static int mix(int a,int b,float t) {
    int r=0;
    for(int k: {0,8,16})r|=int((a>>k&255)*(1-t)+(b>>k&255)*t)<<k;
    return r;
}
static void house(int x,int y,int col){
    rect(x,y,300,840-y,col);
    for(int j=y;j<792;j+=12){
        for(int i=x;i<x+284;i+=23)rect(i+roll(5),j,20,10,roll(2)?0xffffdd:0x48254e,.035*roll(4));
    }
    for(int j=y+52;j<710;j+=137)
        for(int i=x+21;i<x+284;i+=92){
            rect(i-6,j-4,56,85,0xf5dfaa);
            rect(i-3,j,50,78,0x263344);
            for(int k=2;k<70;k+=4)line(i,j+k,i+42,j+k,1,0x818b80);
            rect(i+18,j-3,4,80,col);
            rect(i-9,j+71,62,7,0x8e573d);
            for(int k=0;k<57;k+=7)rect(i-7+k,j+51,1.3,20,0x233541);
            rect(i-10,j+50,62,3,0x212836);
            for(int k=0;k<22;k++)dot(i+roll(20),j+46+roll(12),roll(3)+1,roll(3)?0x47713b:0xc93338);
        }
    for(int j=0;j<4;j++)for(int i=x-12;i<x+310;i+=10)
        rect(i,j*6+y-22,9,6,mix(0x7d3430,0xe68b4c,.1*roll(11)));
    rect(x-12,y+2,324,9,0x613231);
    rect(x-2,y+11,300,14,0x39263a,.19);
    for(int j=x;j<x+300;j+=40)rect(j,y+5,6,16,0x4b2f2c);
}
static void awning(int cx,int h,int col){
    rect(cx-204,h+45,410,364,0x251e29);
    for(int j=0;j<54;j++)rect(cx-199+j*7.5,h+106,4,280,0x56352c,.6);
    for(int j=0;j<5;j++){
        int y=h+184+j*42;
        rect(cx-204,y,412,16,0x844628);
        rect(cx-204,y,412,3,0xf2a355);
        for(int i=0;i<27;i++){
            int ink[]={0xdc5825,0xe99d2c,0x947d4d,0xbd352f,0x98ac42,0x4e8875};
            int x=cx-196+i*15,m=ink[(i/5+j)%6];
            dot(x,y-7,7,m);dot(x+4,y-15,7,m);dot(x+2,y-19,2,0xffe1b5,.77);
        }
    }
    for(int k:{-1,1}){
        int x=cx+k*201;
        rect(x-6,h+73,12,395,0x452726);rect(x-6,h+74,3,390,0xc08651);
        line(cx+175*k,h-25,cx+213*k,h+181,1.5,0x553727);
    }
    for(int i=-18;i<18;i++){
        double x=cx+i*12.0,l=cx+i*9.15;
        int b=i%2?col:0xffe6b2;
        poly({l,double(h),l+9.2,double(h),x+12.,h+122.,x,h+122.},b);
        rect(x,h+121,12,19,mix(b,0x302339,.33));
        dot(x+6,h+140,6,mix(b,0x302339,.33));
        for(double f:{1.,3.,9.,11.})line(l+f*.76,h,x+f,h+122,.95,i%2?0xffead1:col,.85);
    }
    for(int i=0;i<120;i++)line(cx-165-i*.426,h+i,cx+165+i*.426,h+i,1,0x1f1b35,.1+.08*cos(i*.06));
    rect(cx-217,h+119,434,3,0x3c2029);
    for(int i=-2;i<3;i++){
        double x=cx+i*81.,y=h+149.+roll(21);
        line(x,h+123,x,y+14,1.4,0x2a2221);dot(x,y+24,11,0xf0af42);dot(x-2,y+20,6,0xffeb9c);
        rect(x-3,y+10,6,5,0x413125);rect(x-4,y+34,8,4,0x392323);
    }
}
static void backdrop(){
    for(int y=0;y<V;y++)rect(0,y,U,1,mix(0x4685ad,0xfff0ce,min(1.f,y/690.f)));
    for(int i=0;i<85;i++)dot(roll(U),300+roll(150),50+roll(90),0xfff5d6,.32);
    for(int x=0;x<U;x+=300)house(x,257+roll(175),mix(0xca805a,0xffce88,.125*roll(9)));
    for(int j=0;j<30;j++){
        int y=817+j*12+j*j/2,sz=22+2*j;
        for(int x=-sz;x<U;x+=sz) {
            int m=mix(0x655152,0xd3aa80,.1*roll(11));
            rect(x+j%2*sz/2,y,sz-1,11+j,m);
            line(x+j%2*sz/2,y,x+j%2*sz/2+sz-2,y,1,0xedd8ac,.6);
        }
    }
    for(int x=198;x<U;x+=462)awning(x,442+roll(28),roll(2)?0xb5382a:0x155c65);
    for(int p=0;p<4;p++)for(int x=0;x<U;x+=6){
        auto y=[&](int i){return 245.+p*42+sin(i*.006+p*.42)*(43+p*5)+i*.018;};
        line(x,y(x),x+6,y(x+6),1.+.4*p,0x272438);
        if(p==2 && x%48==0)poly({x,y(x),x+28.,y(x+28),x+14.,y(x+14)+39},roll(2)?0x258475:0xb53f31);
    }
    for(int j=0;j<42000;j++)rect(roll(U),roll(V),1+roll(4),1,roll(2)?0x2d0e06:0xffedc4,.08);
}
static void railing(){
    for(int n=0;n<6;n++){
        int x=n*520+132;
        for(int i=0;i<13;i++){
            int l=x+11*i;
            line(l,707,l-15,1115,2.2,0x191f28);
            dot(l,707,3,0xb3835a);
        }
        for(int i:{734,871}){rect(x-8,i,146,7,0x2b2627);rect(x-8,i,146,1,0xf2b56c);}
        rect(x+131,430,10,582,0x231e21);rect(x+132,430,2,580,0xc48753);
        line(x+136,460,x+68,460,6,0x282534);
        line(x+136,495,x+75,460,2,0x231f28);
        rect(x+54,471,37,44,0x271e26);rect(x+57,475,31,34,0xffdb82);
        rect(x+62,476,10,30,0xfff9cd);rect(x+71,470,3,45,0x754625);
        poly({x+48.,472,x+98.,472,x+72.,447},0x243440);
        for(int j=0;j<170;j++) {
            int l=x+roll(132),y=843+roll(98),t=roll(26)-13;
            line(l,y,l+t,y-roll(57),roll(4)+1,mix(0x164137,0xadc347,roll(10)*.1));
        }
    }
}
static void actor(){
    // A close foreground with independent motion, narrow straps and a rim light.
    poly({301,841,333,579,376,507,454,467,545,487,620,529,658,736,697,853},0x1f2835);
    poly({325,800,360,567,414,535,453,486,564,551,598,829},0x363849);
    for(int i=0;i<41;i++){
        int x=375+roll(202);
        line(x,572,x+roll(100)-64,845,roll(6)+1,roll(2)?0x111829:0x837362,.21);
    }
    poly({354,536,396,509,390,443,399,380,441,338,487,327,525,349,566,401,555,478,601,527,532,595,407,570},0x852d32);
    poly({411,501,398,436,416,383,447,351,489,335,515,352,468,386,444,449,480,500},0xbf5140);
    poly({412,501,459,469,482,450,544,394,528,455,493,487,549,482,575,530,500,569},0x552134);
    poly({380,529,428,511,482,531,566,507,521,552,451,550},0xc1503d);
    for(int i=0;i<6;i++)line(381,563+i*2,533,590+i*2,1.1,i%2?0xf9bd69:0x67332b);
    line(496,330,527,350,2.1,0xffc777);line(527,350,566,401,2,0xffc777);
    line(604,557,373,815,24,0x2a1d21);line(602,557,371,815,16,0x8b5133);
    for(int i=0;i<80;i++)line(599-i*3,554+i*3.35,598-i*3,555+i*3.35,1,0xe5ca84);
    line(406,657,301,325,7,0x1c1514);line(400,645,298,325,2,0xf9d58b);
    poly({281,287,323,323,292,320},0x292431);
}
struct Map {
    cairo_surface_t *s;
    int w,h;
    Pixel *data;
    Map(int x,int y,void (*draw)()):w(x*S),h(y*S){
        s=cairo_image_surface_create(0,w,h);c=cairo_create(s);cairo_scale(c,S,S);
        draw();cairo_destroy(c);cairo_surface_flush(s);data=(Pixel*)cairo_image_surface_get_data(s);
    }
    ~Map(){cairo_surface_destroy(s);}
    F4 read(int p) const {
        Pixel v=data[p];
        return F4{float(v>>16&255),float(v>>8&255),float(v&255),float(v>>24)};
    }
    F4 sample(float x,float y) const {
        x=x*S-.5f;y=y*S-.5f;
        int i=int(x),j=int(y);
        if(i<0||j<0||i+1>=w||j+1>=h)return F4{};
        int p=i+j*w;
        float a=x-i,b=y-j;
        return (read(p)*(1-a)+read(p+1)*a)*(1-b)+(read(p+w)*(1-a)+read(p+w+1)*a)*b;
    }
};
static F4 over(F4 a,F4 b){return a+b*(1-a[3]*(1.f/255.f));}
int main(int argc,char **argv){
    Map bg(U,V,backdrop),fence(U,V,railing),hero(W,H,actor);
    int n=argc>1?atoi(argv[1]):72;
    float speed=argc>2?atof(argv[2]):.012f;
    const bool bare=argc>3 && atoi(argv[3])==1;
    unsigned char rgba[H][W][4];
    for(int tick=0;tick<n;tick++){
        double t=tick<36?tick:tick<43?35:35-.82*(tick-42);
        double yaw=speed*(t-18);
        double co=cos(yaw),si=sin(yaw);
        float ax=bare?0:8*sin(.105*tick),ay=bare?0:2*sin(.174*tick);
        float truck=bare?0.f:19.f*sin(t*.086);
        #pragma omp parallel for schedule(static)
        for(int y=0;y<H;y++)for(int x=0;x<W;x++){
            F4 rgb{};
            for(float i:{.25f,.75f}){
                float sx=x+i-W*.5f;
                float z=focus/(focus*co-sx*si);
                float u=U*.5f+(sx*co+focus*si)*z;
                for(float j:{.25f,.75f}){
                    float v=V*.5f+(y+j-H*.5f)*z;
                    F4 world=bg.sample(u,v);
                    if(!bare)world=over(fence.sample(u+truck,v),world);
                    rgb+=world;
                }
            }
            rgb*=.25f;
            if(!bare && x>260 && x<715 && y>272)rgb=over(hero.sample(x+.5f-ax,y+.5f-ay),rgb);
            if(!bare && (x-640)*(x-640)+(y-400)*(y-400)<=3)rgb=F4{251,250,244,255};
            for(int k=0;k<3;k++)rgba[y][x][k]=uint8_t(clamp(rgb[k]+.5f,0.f,255.f));
            rgba[y][x][3]=255;
        }
        if(fwrite(rgba,1,sizeof rgba,stdout)!=sizeof rgba)return 2;
    }
}
