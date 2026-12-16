#!/usr/bin/env python3
"""Render the review-only pixel profile from the checked-in snapshot."""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import date, timedelta
import html, json, math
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
def svg(name,label,w,h,content):
 styles='''<style>
 .rise{animation:signal 9s ease-in-out infinite;opacity:1}
 .sweep{animation:sweep 8s ease-in-out infinite;opacity:.22}
 .pulse{animation:pulse 4s ease-in-out infinite}
 @keyframes signal{0%,7%{opacity:.40} 13%,91%{opacity:1} 96%,100%{opacity:.40}}
 @keyframes sweep{0%,100%{transform:translateY(0);opacity:0} 12%{opacity:.24} 54%{transform:translateY(185px);opacity:.2} 70%,99%{transform:translateY(185px);opacity:0}}
 @keyframes pulse{0%,100%{opacity:.55} 50%{opacity:1}}
 @media(prefers-reduced-motion:reduce){.rise,.sweep,.pulse{animation:none;opacity:1}.sweep{display:none}}
 </style>'''
 s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>{styles}'+rect(.5,.5,w-1,h-1,T['bg'],13,T['line'])+content+'</svg>'
 (OUT/f'{name}-{theme}.svg').write_text(s,encoding='utf-8')
def portrait():
 n=5.5; groups=defaultdict(list)
 for i,p in enumerate(AV['pixels']):
  r,c=divmod(i,36); groups[p].append((r,c))
 a=rect(24,49,218,218,T['panel'],9,T['line'])
 for p,cells in groups.items():
  d=''.join(f'M{34+c*n:.1f} {59+r*n:.1f}h{n-.65:.2f}v{n-.65:.2f}h-{n-.65:.2f}z' for r,c in cells)
  a+=f'<path d="{d}" fill="{AV["colors"][p]}" class="rise" style="animation-delay:{p*.035:.2f}s"/>'
 return a+rect(34,59,197,2,T['mint'],0,extra='class="sweep"') 
def header():
 a=portrait()+txt(24,30,'PROFILE / SYMBIANDEVAHMED',13,T['muted'],700,mono=True)+txt(736,30,'CAIRO, EGYPT',13,T['muted'],anchor='end',mono=True)
 a+=word('AHMED',275,59,10.5,T['blue'],T['cell'])+word('GABER',275,138,10.5,T['mint'],T['cell'])
 a+=line(275,220,730,220,dash=True)+txt(275,248,'Aspiring Software Tester',25,T['fg'],700)+txt(275,275,'QA  /  MANUAL TESTING  /  JAVA',16,T['blue'],700,mono=True)+txt(275,301,'Learn • Test • Build • Improve',17,T['muted'])
 a+=rect(34,275,9,9,T['mint'],1,extra='class="pulse"')+txt(50,284,'BUILDING MY QA PORTFOLIO',10,T['muted'],700,mono=True)
 svg('header','Ahmed Gaber — Aspiring Software Tester, QA, Manual Testing, Java',760,324,a)
def about():
 a=head('About me','learning / git log')
 rows=[('QA','Learning software testing and QA fundamentals','CURRENT'),('MANUAL','Designing test cases and executing tests','CURRENT'),('DEFECTS','Writing clear, reproducible bug reports','CURRENT'),('JAVA','Practicing Java, OOP and Maven projects','PRACTICE'),('AUTOMATION','Working toward Selenium and JUnit','NEXT')]
 a+=f'<path d="M45 78V{78+(len(rows)-1)*43}" stroke="{T["mint"]}" stroke-width="2" stroke-dasharray="3 4"/>'
 for i,(k,s,status) in enumerate(rows):
  y=80+i*43;c=T['amber'] if status=='NEXT' else T['mint']
  a+=rect(39,y-5,13,13,c,2,extra=f'class="rise" style="animation-delay:{i*.13}s"')+txt(65,y+7,k,15,T['blue'],700,mono=True)+txt(191,y+7,s,17,T['fg'],500)+txt(736,y+7,status,13,c,700,'end',True)
  if i<4:a+=line(65,y+23,736,y+23)
 svg('about','Current learning: quality assurance, manual testing, defect reporting, Java; next: automation',760,284,a)
def toolbox():
 a=head('Tools & technologies','learning & practice')
 items=[('java','Java'),('git','Git'),('git','GitHub'),('jira','Jira'),('api','Postman'),('ide','IntelliJ IDEA'),('ide','VS Code'),('db','SQL Server'),('db','MySQL'),('code','C++'),('code','C#'),('maven','Maven')]
 for j,(k,s) in enumerate(items):
  x=24+(j%6)*120;y=70+(j//6)*87
  a+=rect(x,y,112,80,T['panel'],7,T['line'])+icon(k,x+40,y+10,4.6,[T['amber'],T['mint'],T['blue']][j%3])+txt(x+56,y+66,s,14,T['fg'],600,'middle')
 a+=line(24,249,736,249)+txt(25,274,'LEARNING',14,T['amber'],700,mono=True)
 for i,(k,s) in enumerate([('selenium','Selenium'),('junit','JUnit'),('python','Python basics')]):
  x=183+i*181
  a+=icon(k,x,258,3.1,T['amber'])+txt(x+29,275,s,16,T['fg'],600)
 svg('toolbox','Java, Git, GitHub, Jira, Postman, IntelliJ, VS Code, SQL Server, MySQL, C++, C#, Python. Next step: Selenium, JUnit; Python also being learned.',760,297,a)
def stats():
 a=head('GitHub at a glance','16 DEC 2026')
 vals=[(str(D['profile']['contributions']),'Contributions','last 12 months',T['blue']),(str(D['profile']['repositories']),'Repositories','profile count',T['mint']),(str(D['profile']['followers']),'Followers','profile count',T['amber'])]
 for i,(v,l,detail,c) in enumerate(vals):
  x=24+i*240
  a+=rect(x,69,232,143,T['panel'],8,T['line'])+word(v,x+18,83,6,c,T['cell'])+txt(x+18,151,l,22,T['fg'],700)+txt(x+18,176,detail,15,T['muted'])
  # Small decorative pixel separator, not a progress bar.
  a+=line(x+18,195,x+214,195,T['line'],True)
 svg('stats','GitHub profile snapshot 16 December 2026: 361 contributions in last year, 54 repositories, 10 followers',760,227,a)
def activity():
 a=head('Contribution activity','last 12 months')
 start=date(2025,12,14); end=date.fromisoformat(D['date'])
 counts=D['contributions']; actual=[]; c=start
 while c<=end:
  actual.append((c,counts.get(c.isoformat(),0)));c+=timedelta(days=1)
 assert sum(v for _,v in actual)==D['profile']['contributions']
 a+=txt(24,83,'361',28,T['blue'],700)+txt(86,83,'contributions  ·  22 active days',17,T['muted'])
 monthpositions={}; marks=defaultdict(list)
 for d,v in actual:
  index=(d-start).days; col,row=divmod(index,7); x=41+col*13;y=115+row*13
  monthpositions.setdefault((d.year,d.month),x)
  level=0 if v==0 else 1 if v<=3 else 2 if v<=10 else 3 if v<=30 else 4
  marks[level].append((x,y))
 for level,cells in marks.items():
  d=''.join(f'M{x+1} {y}h9l1 1v9l-1 1h-9l-1 -1v-9z' for x,y in cells)
  a+=f'<path d="{d}" fill="{T["levels"][level]}"'+(' class="rise"' if level else '')+'/>'
 for (yr,m),x in monthpositions.items():
  if x>705 or (yr==2025 and m==12):continue
  a+=txt(x,106,date(yr,m,1).strftime('%b'),11,T['muted'])
 a+=txt(24,137,'M',11,T['muted'])+txt(24,163,'W',11,T['muted'])+txt(24,189,'F',11,T['muted'])
 streak=best=0
 for _,v in actual:
  streak=streak+1 if v else 0;best=max(best,streak)
 a+=line(24,218,736,218)+txt(24,245,f'Longest streak: {best} days',17,T['fg'],700)+txt(280,245,'Less',13,T['muted'])
 for i,c in enumerate(T['levels']):a+=rect(320+i*17,232,13,13,c,2)
 a+=txt(413,245,'More',13,T['muted'])+txt(736,245,'Snapshot • 16 Dec 2026',13,T['muted'],anchor='end')
 svg('activity','Contribution calendar snapshot; 361 contributions, 22 active days, longest streak '+str(best)+' days',760,262,a)
def languages():
 a=head('Languages by repository','15 verified public non-forks')
 cnt=Counter(r['language'] or 'Unclassified' for r in D['repoSample']); items=cnt.most_common()
 palette={'Java':T['amber'],'C++':T['blue'],'C#':T['mint'],'Rust':'#d8896e','Unclassified':T['muted']}
 # one square equals one repo; no inflated percentages
 order=[x for lng,n in items for x in [lng]*n]
 a+=txt(24,83,'One square = one repository',16,T['muted'])
 for i,lng in enumerate(order):
  x=24+(i%5)*38;y=98+(i//5)*38
  a+=rect(x,y,33,33,palette[lng],4,extra=f'class="rise" style="animation-delay:{i*.10}s"')
 for i,(lng,n) in enumerate(items):
  x=270+(i//3)*245;y=109+(i%3)*42
  a+=rect(x,y-13,14,14,palette[lng],2)+txt(x+23,y,lng,18,T['fg'],700)+txt(x+215,y,str(n),19,palette[lng],700,'end',True)
 a+=txt(24,238,'Primary languages of repositories available to this preview; not code-byte percentages.',14,T['muted'])
 svg('languages','15 accessible public non-fork repos: '+', '.join(f'{l} {n}' for l,n in items),760,256,a)
PROJECTS=[
 ('geardot','GearDot','Windows peripheral battery monitor','Rust • Desktop utility','battery'),
 ('ecommerce','E-Commerce System','Cart, inventory and order processing','Java • OOP • Maven','cart'),
 ('student','Student Management','Students, courses, grades and attendance','Java • OOP','student'),
 ('calculator','String Calculator','Expression parsing and arithmetic','Java • Maven','calc'),
 ('collections','Item Collection Manager','Collections and data structures','Java • Maven','db'),
 ('shopping','Shopping System','Cart, billing and object relationships','Java • OOP','cart'),
]
def project(pid,name,desc,lang,k):
 a=rect(13,14,61,61,T['panel'],7,T['line'])+icon(k,25,26,5.3,T['mint'] if pid=='geardot' else T['amber'])+txt(89,36,name,19,T['fg'],700)+txt(89,62,lang,15,T['blue'],700)+f'<path d="M344 31l12 -12m-10 0h10v10" stroke="{T['blue']}" stroke-width="2" fill="none" stroke-linecap="round"/>'+txt(14,101,desc,16,T['muted'])
 svg(pid,f'{name}: {desc}. {lang}. Open repository.',370,117,a)
def footer():
 a=txt(24,36,'LEARN',18,T['blue'],700,mono=True)+txt(148,36,'TEST',18,T['mint'],700,mono=True)+txt(256,36,'BUILD',18,T['amber'],700,mono=True)+txt(371,36,'IMPROVE',18,T['blue'],700,mono=True)
 for i in range(13):a+=rect(510+i*17,22,13,13,[T['blue'],T['mint'],T['amber']][i%3],2,extra=f'class="rise" style="animation-delay:{i*.13}s"')
 a+=txt(24,64,'Every bug is a lesson. Every project is progress.',18,T['muted'])
 svg('footer','Learn, test, build, improve. Every bug is a lesson. Every project is progress.',760,82,a)
for theme,T in THEMES.items():
 header();about();toolbox();stats();activity();languages();footer()
 for p in PROJECTS:project(*p)
