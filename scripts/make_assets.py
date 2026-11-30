import math
BLUE, CREAM, ORANGE, LEMON, RED, BLACK = "#2457E6", "#FFF5DF", "#FF8733", "#FFD84D", "#E63946", "#211A18"
def cap(cx, cy, ro, ri, n=21):
    pts=[]
    for i in range(n*2):
        a=math.pi*i/n-math.pi/2; r=ro if i%2==0 else ri
        pts.append(f"{cx+r*math.cos(a):.2f},{cy+r*math.sin(a):.2f}")
    return "M"+" L".join(pts)+" Z"
def chart(cx, cy, s, col, w):
    pts=[(-0.47,0.25),(-0.19,0.06),(0.03,0.17),(0.42,-0.31)]
    d="M"+" L".join(f"{cx+a*s:.1f},{cy+b*s:.1f}" for a,b in pts)
    head=f"M{cx+0.17*s:.1f},{cy-0.33*s:.1f} L{cx+0.46*s:.1f},{cy-0.35*s:.1f} L{cx+0.44*s:.1f},{cy-0.06*s:.1f}"
    return (f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{head}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
# favicon / app mark
fav=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="Fizzonomics"><title>Fizzonomics</title>'
     f'<path d="{cap(32,32,31,27)}" fill="{ORANGE}"/><circle cx="32" cy="32" r="22.5" fill="{LEMON}"/>{chart(32,33,36,BLUE,5.5)}</svg>')
open("out/fizzonomics-mark.svg", "w", encoding="utf-8").write(fav)
fav_mono=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="Fizzonomics"><title>Fizzonomics</title>'
     f'<path d="{cap(32,32,29.5,25.5)}" fill="none" stroke="{BLACK}" stroke-width="3" stroke-linejoin="round"/>{chart(32,33,36,BLACK,5.5)}</svg>')
open("out/fizzonomics-mark-mono.svg", "w", encoding="utf-8").write(fav_mono)
# crimp-edge divider: bottle-cap teeth in a repeating 3-colour run
def crimp(width=1200, h=28, tooth=24):
    cols=[BLUE, ORANGE, LEMON]; parts=[]; n=width//tooth
    for i in range(n):
        x=i*tooth
        parts.append(f'<path d="M{x},{h} L{x+tooth/2},0 L{x+tooth},{h} Z" fill="{cols[(i//4)%3]}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {h}" preserveAspectRatio="none" aria-hidden="true">'
            + "".join(parts) + "</svg>")
open("out/divider-crimp.svg", "w", encoding="utf-8").write(crimp())
# original soda can illustration (no brand cues: no ribbon, no globe, no red-white wordmark)
can=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 380" role="img" aria-label="Illustrated Fizzonomics soda can">
<title>Fizzonomics can illustration</title>
<defs><clipPath id="body"><rect x="30" y="52" width="160" height="290" rx="26"/></clipPath></defs>
<ellipse cx="110" cy="348" rx="74" ry="12" fill="{BLACK}" opacity=".12"/>
<rect x="30" y="52" width="160" height="290" rx="26" fill="{CREAM}" stroke="{BLACK}" stroke-width="5"/>
<g clip-path="url(#body)">
  <rect x="30" y="52" width="160" height="70" fill="{BLUE}"/>
  <path d="M30 250 L190 200 L190 236 L30 286 Z" fill="{ORANGE}"/>
  <path d="M30 286 L190 236 L190 262 L30 312 Z" fill="{LEMON}"/>
  <path d="M30 312 L190 262 L190 342 L30 342 Z" fill="{BLUE}"/>
  <circle cx="62" cy="160" r="7" fill="none" stroke="{BLUE}" stroke-width="3.5"/>
  <circle cx="160" cy="150" r="5" fill="none" stroke="{ORANGE}" stroke-width="3"/>
  <circle cx="150" cy="182" r="9" fill="none" stroke="{BLUE}" stroke-width="3.5"/>
  <circle cx="74" cy="196" r="4" fill="none" stroke="{ORANGE}" stroke-width="3"/>
  <rect x="160" y="52" width="14" height="290" fill="#FFFFFF" opacity=".35"/>
</g>
<path d="{cap(110,176,40,35)}" fill="{ORANGE}"/><circle cx="110" cy="176" r="30" fill="{LEMON}"/>{chart(110,177,48,BLUE,6)}
<rect x="44" y="34" width="132" height="26" rx="10" fill="#D9D2C3" stroke="{BLACK}" stroke-width="5"/>
<rect x="92" y="24" width="36" height="14" rx="7" fill="#BFB6A4" stroke="{BLACK}" stroke-width="4"/>
<g transform="translate(150 96) rotate(12)">
  <path d="{cap(0,0,30,25,16)}" fill="#B3202B"/>
  <text x="0" y="-3" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-weight="700" font-size="10" fill="#FFFFFF">EXTRA</text>
  <text x="0" y="9" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-weight="700" font-size="10" fill="#FFFFFF">FIZZ</text>
</g>
</svg>'''
open("out/can-classic.svg", "w", encoding="utf-8").write(can)
print("assets ok")
