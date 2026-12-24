"""Made-up French/Spanish pages (invented names) -> png + truth."""
import json,random,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=random.Random(9001); F='C:/Windows/Fonts/'
fonts=[F+f for f in ('arial.ttf','times.ttf','calibri.ttf','segoeui.ttf','verdana.ttf','cour.ttf')]
def money(lang):
    v=R.randint(10000,99999999); a,c=divmod(v,100); s=f'{a:,}'.replace(',',' ' if lang=='fr' else '.')
    return f'{s},{c:02d}'
T={'fr':dict(letter=['Société Générale de Bâtiment et Travaux','Facture n° {n}','Date : {d}','Objet : règlement de la deuxième tranche des travaux','Madame, Monsieur,','Nous vous prions de bien vouloir trouver ci-joint le détail des','prestations réalisées au cours du mois de février. Le montant','total s’élève à {m} € hors taxes, soit {m} € toutes','taxes comprises, payable à réception avant le {d}.','À défaut de paiement à l’échéance, une pénalité de {p} % sera','appliquée. Où que vous soyez, notre équipe reste à votre écoute.','Le maître d’œuvre a contrôlé {k} mètres de façade et {k} fenêtres.','Garçon, naïf, été, forêt, Noël, cœur, ça, août, hôpital, maïs.','Téléphone : 01 {q} {q} {q} {q}','Veuillez agréer nos salutations distinguées.'],
 table=['Désignation','Quantité','Prix unitaire','Montant'],items=['Béton armé','Peinture extérieure','Câblage électrique','Main-d’œuvre','Fenêtre à vitrage','Dépôt et enlèvement','Étanchéité toiture','Carrelage']),
'es':dict(letter=['Construcciones y Reformas del Señorío','Factura n.º {n}','Fecha: {d}','Asunto: pago del segundo plazo de la obra','Muy señores míos:','Les adjuntamos el detalle de los trabajos realizados durante el','mes de febrero. El importe total asciende a {m} € sin','impuestos, es decir, {m} € con el IVA incluido, y deberá','abonarse antes del {d}.','En caso de retraso se aplicará un recargo del {p} %.','¿Tiene alguna duda? ¡Llámenos! Estaremos encantados de ayudarle.','El técnico revisó {k} metros de fachada y {k} ventanas.','Año, niño, pingüino, corazón, jamás, árbol, música, ñandú, lingüística.','Teléfono: 91 {q}{x} {q} {q}','Reciban un cordial saludo.'],
 table=['Descripción','Cantidad','Precio unidad','Importe'],items=['Hormigón armado','Pintura de exterior','Instalación eléctrica','Mano de obra','Ventana de aluminio','Cañería y desagüe','Impermeabilización','Baldosas'])}
def fill(s,l):
    while '{' in s:
        for k,f in dict(n=lambda:str(R.randint(1000,99999)),d=lambda:f'{R.randint(1,28):02d}/{R.randint(1,12):02d}/{R.randint(2019,2027)}',m=lambda:money(l),p=lambda:f'{R.randint(1,30)},{R.randint(0,9)}',k=lambda:str(R.randint(11,980)),q=lambda:f'{R.randint(10,99)}',x=lambda:str(R.randint(0,9))).items():
            s=s.replace('{'+k+'}',f(),1)
    return s
def page(l,kind,font,pt):
    W,H=1654,2339; im=Image.new('L',(W,H),255); d=ImageDraw.Draw(im); fo=ImageFont.truetype(font,int(pt*200/72)); lh=int(pt*200/72*1.45); y=180; truth=[]
    if kind=='letter':
        for s in T[l]['letter']+T[l]['letter'][5:12]:
            s=fill(s,l); d.text((150,y),s,20,fo); y+=lh+(lh//2 if len(s)<45 else 0); truth.append(s)
    else:
        xs=[120,720,960,1240,1534]
        for i in range(17):
            row=T[l]['table'] if i==0 else [R.choice(T[l]['items']),str(R.randint(1,450)),money(l),money(l)]
            for a,t in zip(xs,row): d.text((a+12,y+10),t,20,fo)
            d.line((xs[0],y,xs[-1],y),40,3); y+=lh+18; truth.append(' '.join(row))
        d.line((xs[0],y,xs[-1],y),40,3)
        for x in xs: d.line((x,180,x,y),40,3)
    return np.array(im),truth
def phone(a):
    h,w=a.shape; g=np.linspace(.55,1,w)[None]*np.linspace(1,.8,h)[:,None]
    a=cv2.GaussianBlur(a,(0,0),1.1); m=cv2.getRotationMatrix2D((w/2,h/2),R.uniform(-1.8,1.8),1)
    a=cv2.warpAffine(a,m,(w,h),borderValue=255); a=(a*.85+20)*g+np.random.RandomState(1).normal(0,6,a.shape)
    return cv2.imdecode(cv2.imencode('.jpg',np.clip(a,0,255).astype(np.uint8),[1,60])[1],0)
import collections,re,sys,time
sys.path.insert(0,'src')
from openscan.core import ocr
N=re.compile(r'\d[\d.,/]*\d|\d'); g=collections.defaultdict(lambda:[0]*7); print('languages',ocr.available_languages())
for l in T:
    for kind in ('letter','table'):
        for f in fonts:
            for pt in (11 if kind=='letter' else 10, 8):
                a,t=page(l,kind,f,pt)
                for deg,b in (('scan',a),('phone',phone(a))):
                    t0=time.time(); text,spots=ocr.recognize_checked(cv2.cvtColor(b,cv2.COLOR_GRAY2BGR),{'fr':'fr-FR','es':'es-ES'}[l]); r=g[deg]; r[5]+=time.time()-t0; r[6]+=1
                    want=collections.Counter(N.findall(' '.join(t))); r[0]+=sum(want.values())
                    for m in N.finditer(text):
                        marked=any(s<m.end() and e>m.start() for s,e in spots)
                        if want[m.group()]>0: want[m.group()]-=1; r[1]+=1; r[2]+=marked
                        else: r[3]+=1; r[4]+=not marked
for k,(n,ok,mk,bad,silent,dt,c) in g.items(): print(f'RESULT {k}: {c} pages, numbers right {ok}/{n}, right but marked {100*mk/ok:.1f}%, wrong {bad}, wrong and not marked {silent}, {dt/c:.2f} s a page')
