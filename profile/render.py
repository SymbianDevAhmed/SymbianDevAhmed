#!/usr/bin/env python3
"""Render the review-only pixel profile from the checked-in snapshot."""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import date, timedelta
import html, json, math, sys
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'cards'
OUT.mkdir(exist_ok=True)
D=json.loads((ROOT/'snapshot.json').read_text())
AV=json.loads((ROOT/'avatar-pixels.json').read_text())
THEMES={
 'dark':dict(bg='#0b1522',panel='#101f30',line='#243c53',fg='#ebf4ff',muted='#a9c1d4',blue='#58c9ff',mint='#55dfc1',amber='#ffc680',cell='#142b3e',levels=['#192a3b','#174d68','#167d98','#33b5ce','#78f2df']),
 'light':dict(bg='#f4f9fd',panel='#e6f1f8',line='#b5cddd',fg='#18324a',muted='#496781',blue='#087db3',mint='#00836e',amber='#a64d13',cell='#dceaf3',levels=['#dce8f0','#b7dce7','#68bdcc','#1588a6','#007060'])
}
GLYPHS={
 'A':['01110','11011','10001','11111','10001','10001','10001'],
 'H':['10001','10001','10001','11111','10001','10001','10001'],
 'M':['10001','11011','10101','10101','10001','10001','10001'],
 'E':['11111','10000','10000','11110','10000','10000','11111'],
 'D':['11110','10001','10001','10001','10001','10001','11110'],
 'G':['01111','10000','10000','10111','10001','10001','01111'],
 'B':['11110','10001','10001','11110','10001','10001','11110'],
 'R':['11110','10001','10001','11110','10100','10010','10001'],
 '0':['01110','10001','10011','10101','11001','10001','01110'],
 '1':['00100','01100','00100','00100','00100','00100','01110'],
 '2':['01110','10001','00001','00010','00100','01000','11111'],
 '3':['11110','00001','00001','01110','00001','00001','11110'],
 '4':['10010','10010','10010','11111','00010','00010','00010'],
 '5':['11111','10000','10000','11110','00001','00001','11110'],
 '6':['01111','10000','10000','11110','10001','10001','01110'],
 '7':['11111','00001','00010','00100','01000','01000','01000'],
 '8':['01110','10001','10001','01110','10001','10001','01110'],
 '9':['01110','10001','10001','01111','00001','00001','11110'],
}
ICONS={
 'qa':['0011100','0100010','0100010','0111110','0101010','0111110','0011100'],
 'test':['0111110','0100010','0101010','0100110','0101010','0100010','0111110'],
 'bug':['0010100','0001000','0111110','1011101','0011100','1011101','0100010'],
 'java':['0001000','0010000','0001000','0111110','0100011','0100010','0011100'],
 'git':['0001000','0001100','0010100','0111110','0100100','0011000','0001000'],
 'db':['0111110','1000001','1111111','1000001','1111111','1000001','0111110'],
 'api':['0011100','0100010','1010101','1010101','0100010','0011100','0001000'],
 'ide':['1111111','1000001','1010101','1101001','1010101','1000001','1111111'],
 'maven':['1000001','1100011','1010101','1001001','1000001','1000001','1000001'],
 'selenium':['1111111','1000001','1000011','1000101','1011001','1000001','1111111'],
 'junit':['0011100','0001000','0001000','0001000','1001000','1001000','0110000'],
 'battery':['0111110','1100011','1001001','1011101','1001001','1100011','0111110'],
 'cart':['1000000','1111110','0100010','0111110','0010000','0100100','0100100'],
 'student':['0001000','0011100','0111110','0001000','0011100','0100010','1111111'],
 'calc':['1111111','1000001','1111111','1010101','1000001','1010101','1111111'],
 'link':['0011100','0100010','0101000','0010100','0001010','0100010','0011100'],
 'python':['0011100','0010100','1111100','1000111','0011111','0010100','0011100'],
 'jira':['0001000','0011100','0110110','1100011','0110110','0011100','0001000'],
 'code':['0010100','0100010','1000001','0001000','1000001','0100010','0010100'],
}
def esc(v): return html.escape(str(v),quote=True)
def rect(x,y,w,h,f,r=2,stroke=None,extra=''):
 return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}"'+(f' stroke="{stroke}"' if stroke else '')+f' {extra}/>'
def txt(x,y,s,size=18,color=None,weight=400,anchor='start',mono=False):
 return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color or T["fg"]}" font-weight="{weight}" text-anchor="{anchor}" font-family="{"ui-monospace, Consolas, monospace" if mono else "Arial, Helvetica, sans-serif"}">{esc(s)}</text>'
def line(x1,y1,x2,y2,color=None,dash=False):
 return f'<path d="M{x1} {y1}H{x2}" stroke="{color or T["line"]}" fill="none"'+(' stroke-dasharray="3 5"' if dash else '')+' />'
def grid(pattern,x,y,n,color,off=None,pulse=False):
 parts=[]
 for i,row in enumerate(pattern):
  for k,c in [('1',color),('0',off)]:
   if not c: continue
   side=n-1.45
   d=''.join(f'M{x+j*n:.1f} {y+i*n:.1f}h{side:.1f}v{side:.1f}h-{side:.1f}z' for j,bit in enumerate(row) if bit==k)
   if d: parts.append(f'<path d="{d}" fill="{c}"'+(f' class="rise" style="animation-delay:{i*.055:.2f}s"' if pulse and k=='1' else '')+'/>')
 return ''.join(parts)
def word(s,x,y,n,c,off=None):
 return ''.join(grid(GLYPHS[k],x+i*6*n,y,n,c,off,True) for i,k in enumerate(s))
def icon(k,x,y,n,color): return grid(ICONS[k],x,y,n,color)
def tag(x,y,s,color=None,width=None):
 w=width or max(90,len(s)*8+24)
 return rect(x,y,w,28,T['panel'],5,T['line'])+txt(x+w/2,y+19,s,13,color or T['muted'],700,'middle',True)
def head(label,right=''):
 return icon('qa',24,21,2.7,T['mint'])+txt(52,39,label,24,weight=700)+(txt(736,38,right,14,T['muted'],anchor='end',mono=True) if right else '')+line(24,56,736,56)
def svg(name,label,w,h,content,*,x=0,y=0,frame_w=None,frame_h=None):
 styles='''<style>
 .rise{animation:signal 9s ease-in-out infinite;opacity:1}
 .sweep{animation:sweep 8s ease-in-out infinite;opacity:.22}
 .pulse{animation:pulse 4s ease-in-out infinite}
 @keyframes signal{0%,7%{opacity:.40} 13%,91%{opacity:1} 96%,100%{opacity:.40}}
 @keyframes sweep{0%,100%{transform:translateY(0);opacity:0} 12%{opacity:.24} 54%{transform:translateY(185px);opacity:.2} 70%,99%{transform:translateY(185px);opacity:0}}
 @keyframes pulse{0%,100%{opacity:.55} 50%{opacity:1}}
 @media(prefers-reduced-motion:reduce){.rise,.sweep,.pulse{animation:none;opacity:1}.sweep{display:none}}
 </style>'''
 s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>{styles}'+rect(.5,.5,(frame_w or w)-1,(frame_h or h)-1,T['bg'],13,T['line'])+content+'</svg>'
 (OUT/f'{name}-{theme}.svg').write_text(s,encoding='utf-8')
def portrait():
 n=5.7; groups=defaultdict(list)
 for i,p in enumerate(AV['pixels']):
  r,c=divmod(i,36); groups[p].append((r,c))
 a=rect(24,49,225,225,T['panel'],9,T['line'])
 for p,cells in groups.items():
  d=''.join(f'M{34+c*n:.1f} {59+r*n:.1f}h{n-.65:.2f}v{n-.65:.2f}h-{n-.65:.2f}z' for r,c in cells)
  a+=f'<path d="{d}" fill="{AV["colors"][p]}" class="rise" style="animation-delay:{p*.035:.2f}s"/>'
 return a+rect(34,59,205,2,T['mint'],0,extra='class="sweep"') 
def header():
 a=portrait()
 a+=word('AHMED',275,49,15.8,T['blue'],T['cell'])+word('GABER',275,165,15.8,T['mint'],T['cell'])
 # Role strip with equal-sized skill cards. Automation is explicitly a learning goal.
 a+=line(24,291,736,291)
 a+=rect(24,305,712,94,T['panel'],9,T['line'])
 a+=rect(24,318,4,68,T['mint'],2)+txt(43,361,'Software Tester',26,T['fg'],700)
 a+=f'<path d="M263 320V384" stroke="{T["line"]}"/>'
 skills=[('QA',T['mint']),('Manual Testing',T['blue']),('Test Case Design',T['blue']),('Bug Reporting',T['mint']),('Java',T['amber']),('Test Automation',T['amber'])]
 for i,(label,c) in enumerate(skills):
  x=278+(i%3)*151; y=314+(i//3)*40
  a+=rect(x,y,143,35,T['bg'],6,T['line'])+rect(x+10,y+13,8,8,c,2)
  a+=txt(x+24,y+22,label,13,T['fg'],700)
 svg('header-v7','Ahmed Gaber — Software Tester, QA, Manual Testing, Test Case Design, Bug Reporting, Java, learning Test Automation',760,384,'<g transform="translate(0,-25)">'+a+'</g>',frame_h=455)
# Each contact button is a separately linked image; no remote badge dependency.
def contact(k,label):
 # Each independently linked slice contains a portion of the shared header frame.
 keys=['linkedin','github','x','telegram','email']
 i=keys.index(k)
 boundaries=[0,167.2,309.016,450.984,592.8,760]
 sx=boundaries[i]; sw=boundaries[i+1]-sx
 bx=24+144*i; by=392; bw=136
 brand={'linkedin':'#0a66c2','github':'#303844','x':'#151719','telegram':'#087cac','email':'#b74239'}[k]
 outline={'linkedin':'#58a6ed','github':'#687485','x':'#71757b','telegram':'#56b9df','email':'#dc8479'}[k]
 accent='#ffffff'
 paths={
 'linkedin':'<path d="M4 9h3.5v13H4zm1.75-6.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM10 9h3.4v1.8c.8-1.4 2.1-2.2 4-2.2 3.2 0 4.6 1.8 4.6 5.3V22h-3.6v-7.1c0-2-.6-3.2-2.2-3.2-1.8 0-2.8 1.3-2.8 3.2V22H10z" fill="currentColor"/>',
 'github':'<path d="M12 1.4a10.7 10.7 0 0 0-3.4 20.9c.53.1.73-.23.73-.51v-2.05c-2.97.64-3.6-1.26-3.6-1.26-.49-1.24-1.19-1.57-1.19-1.57-.97-.67.07-.66.07-.66 1.08.08 1.65 1.1 1.65 1.1.95 1.64 2.5 1.16 3.1.88.1-.69.38-1.16.68-1.42-2.37-.27-4.87-1.18-4.87-5.29 0-1.17.42-2.13 1.1-2.88-.11-.27-.48-1.36.1-2.83 0 0 .9-.29 2.94 1.1a10.2 10.2 0 0 1 5.35 0c2.04-1.39 2.94-1.1 2.94-1.1.58 1.47.21 2.56.1 2.83.69.75 1.1 1.71 1.1 2.88 0 4.12-2.5 5.02-4.89 5.28.39.34.73 1 .73 2.02v2.97c0 .28.2.62.74.51A10.7 10.7 0 0 0 12 1.4Z" fill="currentColor"/>',
 'x':'<path d="M3 3h4.7l5.1 6.8L18.6 3H21l-7 8.3L22 21h-5l-5.5-7.4L5 21H2.6l7.6-9L3 3Zm3 1.7 11.9 14.6h1L7 4.7H6Z" fill="currentColor"/>',
 'telegram':'<path d="M2.1 11.3 21 3.1c.87-.37 1.65.21 1.36 1.53L19 20.2c-.25 1.1-.9 1.38-1.82.85l-5.1-3.77-2.46 2.37c-.27.27-.5.5-1 .5l.37-5.2L18.5 6.3c.42-.38-.09-.6-.65-.23l-11.7 7.4-5.03-1.58c-1.1-.35-1.12-1.04.98-1.59Z" fill="currentColor"/>',
 'email':'<rect x="2.5" y="5.2" width="19" height="13.6" rx="2" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="m3.4 6.3 8.6 6.8 8.6-6.8" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
 }
 # Clear, equal-size buttons with brand icons and high-contrast labels.
 a=rect(bx,by,bw,46,brand,8,outline)
 a+=f'<g transform="translate({bx+12},{by+11}) scale(1)">{paths[k].replace("currentColor",accent)}</g>'
 text='X / Twitter' if k=='x' else label
 a+=txt(bx+43,by+29,text,15,accent,700)
 svg(f'contact-v5-{k}',text,sw,71,a,x=sx,y=384,frame_w=760,frame_h=455)

def about():
 a=head('About me')
 rows=[('QA','Learning software testing and QA fundamentals','CURRENT'),('MANUAL','Designing test cases and executing tests','CURRENT'),('DEFECTS','Writing clear, reproducible bug reports','CURRENT'),('JAVA','Practicing Java, OOP and Maven projects','PRACTICE'),('AUTOMATION','Working toward Selenium and JUnit','NEXT')]
 a+=f'<path d="M45 78V{78+(len(rows)-1)*43}" stroke="{T["mint"]}" stroke-width="2" stroke-dasharray="3 4"/>'
 for i,(k,s,status) in enumerate(rows):
  y=80+i*43;c=T['amber'] if status=='NEXT' else T['mint']
  a+=rect(39,y-5,13,13,c,2,extra=f'class="rise" style="animation-delay:{i*.13}s"')+txt(65,y+7,k,15,T['blue'],700,mono=True)+txt(191,y+7,s,17,T['fg'],500)
  if i<4:a+=line(65,y+23,736,y+23)
 svg('about-v2','Current learning: quality assurance, manual testing, defect reporting, Java; next: automation',760,284,a)
def toolbox():
 a=head('Tools & technologies')
 items=[('java','Java'),('git','Git'),('git','GitHub'),('jira','Jira'),('api','Postman'),('ide','IntelliJ IDEA'),('ide','VS Code'),('db','SQL Server'),('db','MySQL'),('code','C++'),('code','C#'),('maven','Maven')]
 for j,(k,s) in enumerate(items):
  x=24+(j%6)*120;y=70+(j//6)*87
  a+=rect(x,y,112,80,T['panel'],7,T['line'])+icon(k,x+40,y+10,4.6,[T['amber'],T['mint'],T['blue']][j%3])+txt(x+56,y+66,s,14,T['fg'],600,'middle')
 a+=line(24,249,736,249)+txt(24,273,'Currently learning',17,T['amber'],700)
 # Each learning card spans two columns of the same tool grid.
 for i,(k,s) in enumerate([('selenium','Selenium'),('junit','JUnit'),('python','Python basics')]):
  x=24+i*240;y=285
  a+=rect(x,y,232,80,T['panel'],7,T['line'])+icon(k,x+100,y+10,4.6,T['amber'])+txt(x+116,y+66,s,14,T['fg'],600,'middle')
 svg('toolbox-v3','Java, Git, GitHub, Jira, Postman, IntelliJ, VS Code, SQL Server, MySQL, C++, C#, Maven. Currently learning Selenium, JUnit, and Python basics.',760,381,a)
def certificates():
 a=head('Certifications & training')
 certs=[
  ('Introduction to Software Testing Concepts & Techniques','ITI · Mahara-Tech','24 Aug 2021'),
  ('Functional Testing with Tester Work','Tester Work','29 Oct 2026'),
  ('Payment Testing with Tester Work','Tester Work','15 Nov 2026'),
  ('Know Your Customer (KYC) Testing','Tester Work','15 Nov 2026'),
  ('AI Initiation','Tester Work','15 Nov 2026'),
 ]
 for i,(title,issuer,completed) in enumerate(certs):
  y=64+i*48
  a+=rect(24,y,712,42,T['panel'],7,T['line'])
  a+=icon('test',38,y+10,3.4,T['mint'] if i<4 else T['blue'])
  a+=txt(70,y+17,title,16,T['fg'],700)
  a+=txt(70,y+33,issuer,12.5,T['muted'])
  if completed:a+=txt(718,y+33,completed,12.5,T['muted'],anchor='end')
 svg('certificates-v2','Course completion certificates: '+ '; '.join(t+' — '+i+((' — '+d) if d else '') for t,i,d in certs),760,312,a)

def stat_label():
 p=D['profile']
 return f"GitHub profile snapshot {D['date']}: {p['contributions']} contributions in last year, {p['repositories']} public repositories, {p['followers']} followers"
def activity_label():
 return f"GitHub contribution calendar snapshot {D['date']} — {D['profile']['contributions']} contributions in the last year"
def language_label():
 counts=Counter(r['language'] or 'Unclassified' for r in D['repoSample'])
 return 'Primary languages by repository count, owned public non-forks: '+', '.join(f'{l} {v}' for l,v in sorted(counts.most_common(),key=lambda item:item[0]=='Unclassified'))
def stats():
 a=head('GitHub at a glance')
 vals=[(str(D['profile']['contributions']),'Contributions','last 12 months',T['blue']),(str(D['profile']['repositories']),'Repositories','public repositories',T['mint']),(str(D['profile']['followers']),'Followers','profile count',T['amber'])]
 for i,(v,l,detail,c) in enumerate(vals):
  x=24+i*240
  n=min(6,194/max(1,len(v)*6))
  a+=rect(x,69,232,143,T['panel'],8,T['line'])+word(v,x+18,83,n,c,T['cell'])+txt(x+18,151,l,22,T['fg'],700)+txt(x+18,176,detail,15,T['muted'])
  a+=line(x+18,195,x+214,195,T['line'],True)
 svg('stats-live',stat_label(),760,227,a)
def activity():
 a=head('Contribution activity')
 end=date.fromisoformat(D['date']); start=date.fromisoformat(D.get('startDate',(end-timedelta(days=365)).isoformat()))
 counts=D['contributions']; actual=[]; c=start
 while c<=end:
  actual.append((c,counts.get(c.isoformat(),0)));c+=timedelta(days=1)
 assert sum(v for _,v in actual)==D['profile']['contributions']
 total=D['profile']['contributions']; active=sum(v>0 for _,v in actual)
 v=str(total); labelx=24+len(v)*17+11
 a+=txt(24,83,v,28,T['blue'],700)+txt(labelx,83,f'contributions  ·  {active} active days',17,T['muted'])
 monthpositions={}; marks=defaultdict(list)
 origin=start-timedelta(days=(start.weekday()+1)%7)
 cols=(end-origin).days//7+1; step=min(13,695/cols)
 for d,v in actual:
  index=(d-origin).days; col,row=divmod(index,7); x=41+col*step;y=115+row*13
  monthpositions.setdefault((d.year,d.month),x)
  level=0 if v==0 else 1 if v<=3 else 2 if v<=10 else 3 if v<=30 else 4
  marks[level].append((x,y))
 for level,cells in marks.items():
  for x,y in cells:a+=rect(round(x,2),y,round(step-1.5,2),11,T['levels'][level],1,extra='class="rise"' if level else '')
 for (yr,m),x in monthpositions.items():
  if x>705 or (yr,m)==(start.year,start.month):continue
  a+=txt(x,106,date(yr,m,1).strftime('%b'),11,T['muted'])
 a+=txt(24,137,'M',11,T['muted'])+txt(24,163,'W',11,T['muted'])+txt(24,189,'F',11,T['muted'])
 streak=best=0
 for _,v in actual:
  streak=streak+1 if v else 0;best=max(best,streak)
 a+=line(24,218,736,218)+txt(24,245,f'Longest streak: {best} days',17,T['fg'],700)+txt(564,245,'Less',13,T['muted'])
 for i,c in enumerate(T['levels']):a+=rect(604+i*17,232,13,13,c,2)
 a+=txt(697,245,'More',13,T['muted'])
 svg('activity-live',activity_label(),760,262,a)
def languages():
 a=head('Languages by repository')
 cnt=Counter(r['language'] or 'Unclassified' for r in D['repoSample']); items=sorted(cnt.most_common(),key=lambda item:item[0]=='Unclassified')
 palette={'Java':T['amber'],'C++':T['blue'],'C#':T['mint'],'Rust':'#d8896e','Unclassified':T['muted'],'Python':'#758adb','JavaScript':'#d8bb55','HTML':'#e08363','CSS':'#b286e3','Shell':'#85aa65','TypeScript':'#4297d6'}
 others=[T['blue'],T['mint'],T['amber'],'#9b86cc','#d8896e','#85aa65']
 for i,(lng,n) in enumerate(items):palette.setdefault(lng,others[i%len(others)])
 order=[x for lng,n in items for x in [lng]*n]
 for i,lng in enumerate(order):
  x=24+(i%5)*38;y=74+(i//5)*38
  a+=rect(x,y,33,33,palette[lng],4,extra=f'class="rise" style="animation-delay:{i*.10}s"')
 rows=max(3,math.ceil(len(items)/2))
 for i,(lng,n) in enumerate(items):
  x=270+(i//rows)*245;y=85+(i%rows)*42
  a+=rect(x,y-13,14,14,palette[lng],2)+txt(x+23,y,lng,17,T['fg'],700)+txt(x+215,y,str(n),19,palette[lng],700,'end',True)
 height=max(201,74+math.ceil(len(order)/5)*38+13,85+(rows-1)*42+29)
 svg('languages-live-v3',language_label(),760,height,a)
PROJECTS=[
 ('geardot','GearDot','Windows peripheral battery monitor','Rust • Desktop utility','battery'),
 ('ecommerce','E-Commerce System','Cart, inventory and order processing','Java • OOP • Maven','cart'),
 ('student','Student Management','Students, courses, grades and attendance','Java • OOP','student'),
 ('calculator','String Calculator','Expression parsing and arithmetic','Java • Maven','calc'),
 ('collections','Item Collection Manager','Collections and data structures','Java • Maven','db'),
 ('shopping','Shopping System','Cart, billing and object relationships','Java • OOP','cart'),
]
# A single visual project frame, split into separately clickable SVG slices.
PROJECT_FRAME_H=472
def project_heading():
 svg('projects-v2-heading','Featured projects',760,65,head('Featured projects'),frame_h=PROJECT_FRAME_H)

def project(pid,name,desc,lang,k):
 i=[p[0] for p in PROJECTS].index(pid)
 sx=380*(i%2); sy=65+114*(i//2)
 x=24 if i%2==0 else 386
 y=sy+5; w=350; h=104
 a=rect(x,y,w,h,T['panel'],9,T['line'])
 a+=rect(x+12,y+12,52,52,T['bg'],7,T['line'])
 a+=icon(k,x+22,y+22,4.6,T['mint'] if pid=='geardot' else T['amber'])
 a+=txt(x+76,y+32,name,18.5,T['fg'],700)+txt(x+76,y+54,lang,15,T['blue'],700)
 a+=f'<path d="M{x+w-27} {y+27}l12 -12m-10 0h10v10" stroke="{T['blue']}" stroke-width="2" fill="none" stroke-linecap="round"/>'
 a+=txt(x+12,y+88,desc,15.5,T['muted'])
 svg(f'projects-v2-{pid}',f'{name}: {desc}. {lang}. Open repository.',380,114,a,x=sx,y=sy,frame_w=760,frame_h=PROJECT_FRAME_H)

def explore():
 # Compact centered CTA with comfortably spaced icon, label and arrow.
 y=407; x=250
 a=rect(x+.5,y+7.5,259,39,T['panel'],8,T['blue'])
 a+=f'<path d="M{x+14} {y+18}h6l3 3h11v14h-20z" fill="none" stroke="{T["blue"]}" stroke-width="1.8" stroke-linejoin="round"/><path d="M{x+14} {y+24}h20" stroke="{T["blue"]}" stroke-width="1.5"/>'
 a+=txt(x+43,y+32,'Explore all repositories',15,T['fg'],700)
 a+=f'<path d="M{x+232} {y+27}h14m-6-6 6 6-6 6" stroke="{T["blue"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
 svg('projects-v3-explore','Explore all repositories',760,65,a,y=y,frame_h=PROJECT_FRAME_H)

def footer():
 # A compact, actionable closing card rather than decorative slogans.
 a=rect(24,21,4,46,T['mint'],2)+txt(43,38,"Let's connect",24,T['fg'],700)
 a+=txt(43,61,'Discuss QA, testing and software projects.',15,T['muted'])
 a+=rect(526,23,208,42,'#0a66c2',8,'#58a6ed')
 a+=txt(541,49,'in',22,'#ffffff',700)+txt(570,49,'Connect on LinkedIn',14,'#ffffff',700)
 a+=f'<path d="M712 46l8 -8m-7 0h7v7" stroke="#ffffff" stroke-width="1.7" fill="none" stroke-linecap="round"/>'
 svg('footer-v2',"Let's connect — discuss QA, testing and software projects on LinkedIn",760,88,a)
if __name__=='__main__':
 stats_only='--stats-only' in sys.argv
 for theme,T in THEMES.items():
  stats();activity();languages()
  if not stats_only:
   header();about();toolbox();certificates();footer();project_heading();explore()
   for k,label in [('linkedin','LinkedIn'),('github','GitHub'),('x','X'),('telegram','Telegram'),('email','Email')]:contact(k,label)
   for p in PROJECTS:project(*p)
 if stats_only:
  import re
  p=ROOT.parent/'README.md';s=p.read_text()
  for asset,label in [('stats-live',stat_label()),('activity-live',activity_label()),('languages-live-v3',language_label())]:
   s,n=re.subn(r'(<img\b[^>]*?alt=")[^"]*("[^>]*?src="profile/cards/'+asset+r'-dark\.svg")',lambda m:m[1]+esc(label)+m[2],s)
   if n!=1:raise ValueError(f'Unexpected README reference for {asset}: {n}')
  p.write_text(s)
