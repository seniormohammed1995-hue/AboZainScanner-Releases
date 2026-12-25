from datetime import date as D, timedelta
TODAY=D(2026,12,27)
NAMES=dict(N='شركة النور للأسمنت',F='مؤسسة الفجر للحديد',H='حسن للأعمال الكهربائية',W='شركة الواحة العقارية',A='جمعية الأمل السكنية')
SUP={'N','F','H'}
B1,B2='البنك الأول','البنك الثاني'
P1,P2='برج النخيل','مدرسة السلام'
AR,AP='العملاء','الموردون ومقاولو الباطن'
WAL,COL,PAY='أوراق قبض (شيكات في الخزنة)','شيكات تحت التحصيل','أوراق دفع (شيكات صادرة)'
COST,REV,FEE,CAP='تكاليف المشروعات','إيرادات المستخلصات','مصروفات بنكية','رصيد افتتاحي'
# id: dir, no, party, amount, due, bank, project, reason, events
C={}
def out(i,no,p,a,due,b,pr,why,*ev): C[i]=dict(dir='صادر',no=no,p=p,a=a,due=due,bank=b,pr=pr,why=why,ev=ev)
def inn(i,no,p,a,due,b,pr,why,*ev): C[i]=dict(dir='وارد',no=no,p=p,a=a,due=due,bank=b,pr=pr,why=why,ev=ev)
d=lambda m,x,y=2026:D(y,m,x)
out('O1','000451','N',180000,d(12,20),B1,P1,'فاتورة 118',(d(11,20),'كتابة'),(d(11,22),'تسليم'),(d(12,20),'صرف'))
out('O2','000452','F',250000,d(12,27),B1,P1,'فاتورة 77',(d(11,24),'كتابة'),(d(11,25),'تسليم'))
out('O3','000453','H',95000,d(12,30),B1,P2,'مستخلص 2',(d(12,1),'كتابة'),(d(12,1),'تسليم'))
out('O4','000454','N',220000,d(1,10,2027),B1,P1,'فاتورة 124',(d(12,6),'كتابة'),(d(12,7),'تسليم'))
out('O5','000455','F',310000,d(1,20,2027),B1,P1,'فاتورة 81',(d(12,8),'كتابة'),(d(12,9),'تسليم'))
out('O6','000456','H',60000,d(2,1,2027),B1,P2,'مستخلص 3',(d(12,24),'كتابة'),)
out('O7','000457','N',75000,d(1,15,2027),B1,P1,'فاتورة 126',(d(12,24),'كتابة'),(d(12,24),'إلغاء'))
out('O8','001102','F',140000,d(12,28),B2,P2,'فاتورة 79',(d(12,2),'كتابة'),(d(12,3),'تسليم'))
inn('I1','778120','W',400000,d(12,15),B1,P1,'مستخلص 4',(d(11,1),'استلام'),(d(12,14),'إيداع'),(d(12,16),'تحصيل'))
inn('I2','778121','W',350000,d(12,31),B1,P1,'مستخلص 5',(d(11,1),'استلام'),(d(12,24),'إيداع'))
inn('I3','330905','A',120000,d(12,10),B1,P2,'مستخلص 1',(d(11,15),'استلام'),(d(12,10),'إيداع'),(d(12,13),'ارتداد'))
inn('I4','330911','A',120030,d(1,5,2027),B1,P2,'بدل الشيك 330905',(d(12,18),'استلام'))
inn('I5','778125','W',85000,d(12,27),B1,P2,'مستخلص 5',(d(12,2),'استلام'),(d(12,20),'تظهير'))
inn('I6','330912','A',200000,d(1,25,2027),B1,P2,'مستخلص 2',(d(12,18),'استلام'))
inn('I7','778098','W',150000,d(10,5),B1,P1,'مستخلص 3',(d(9,20),'استلام'))
FEEAMT=30
J=[]
def post(dt,dr,cr,a,txt,ch='',pr='',dp='',cp=''): J.append(dict(d=dt,dr=dr,cr=cr,a=a,t=txt,ch=ch,pr=pr,dp=dp,cp=cp))
s=d(9,1)
post(s,B1,CAP,300000,'رصيد افتتاحي');post(s,B2,CAP,230000,'رصيد افتتاحي')
for p,a,dt,pr,t in(('N',180000,d(11,18),P1,'فاتورة 118'),('F',250000,d(11,20),P1,'فاتورة 77'),('H',180000,d(11,30),P2,'مستخلص 2'),('F',140000,d(12,1),P2,'فاتورة 79'),('N',220000,d(12,5),P1,'فاتورة 124'),('F',310000,d(12,7),P1,'فاتورة 81'),('H',90000,d(12,22),P2,'مستخلص 3'),('N',75000,d(12,23),P1,'فاتورة 126')):
    post(dt,COST,AP,a,t,pr=pr,cp=p)
for p,a,dt,pr,t in(('W',150000,d(9,18),P1,'مستخلص 3'),('W',400000,d(10,28),P1,'مستخلص 4'),('W',520000,d(10,30),P1,'مستخلص 5'),('A',160000,d(11,12),P2,'مستخلص 1'),('A',240000,d(12,15),P2,'مستخلص 2')):
    post(dt,AR,REV,a,t,pr=pr,dp=p)
ST={}
for i,c in C.items():
    st='';p,a=c['p'],c['a']
    for dt,e in c['ev']:
        k=dict(ch=c['no'],pr=c['pr'])
        if e=='كتابة': st='مكتوب لسه ما اتسلمش'
        if e=='تسليم': post(dt,AP,PAY,a,'تسليم شيك',dp=p,**k);st='متسلم'
        if e=='صرف': post(dt,PAY,c['bank'],a,'صرف شيك من البنك',**k);st='اتصرف'
        if e=='إلغاء': st='ملغي'
        if e=='استلام': post(dt,WAL,AR,a,'استلام شيك',cp=p,**k);st='في الخزنة'
        if e=='إيداع': post(dt,COL,WAL,a,'إيداع للتحصيل',**k);st='تحت التحصيل'
        if e=='تحصيل': post(dt,c['bank'],COL,a,'تحصيل شيك',**k);st='اتحصل'
        if e=='ارتداد':
            post(dt,AR,COL,a,'ارتداد شيك',dp=p,**k);post(dt,FEE,c['bank'],FEEAMT,'مصاريف بنك على شيك مرتد',**k);post(dt,AR,FEE,FEEAMT,'تحميل المصاريف على العميل',dp=p,**k);st='مرتد'
        if e=='تظهير': post(dt,AP,WAL,a,'تظهير شيك للمورد',dp='H',**k);st='متظهر لمورد'
    c['st']=st
J.sort(key=lambda j:j['d'])
C['I3']['st']='مرتد واتبدل'
def bal(acc,party=None):
    return sum(j['a'] for j in J if j['dr']==acc and(party is None or j['dp']==party))-sum(j['a'] for j in J if j['cr']==acc and(party is None or j['cp']==party))
ACC=[B1,B2,WAL,COL,AR,PAY,AP,COST,FEE,REV,CAP]
def bankday(x):
    while x.weekday() in(4,5): x+=timedelta(1)
    return x
OPEN_OUT=[c for c in C.values() if c['st']=='متسلم']
OPEN_IN=[c for c in C.values() if c['st'] in('في الخزنة','تحت التحصيل')]
def addbd(x,n):
    x=bankday(x)
    while n:
        x+=timedelta(1)
        if x.weekday() not in(4,5): n-=1
    return x
ENDORSED=[c for c in C.values() if c['st']=='متظهر لمورد']
def forecast3(b):
    '''(date, cheque, out, in on the cheque date, in 3 working days later, balances x3); out first on a day'''
    r=[(max(TODAY,bankday(c['due'])),0,-c['a'],0,0,c) for c in OPEN_OUT if c['bank']==b]
    for c in OPEN_IN:
        if c['bank']==b and c['due']>=TODAY:
            r+=[(bankday(c['due']),1,0,c['a'],0,c),(addbd(c['due'],3),2,0,0,c['a'],c)]
    r.sort(key=lambda e:e[:2]);x=y=z=bal(b);o=[]
    for dt,_,a,i,l,c in r:
        x+=a;y+=a+i;z+=a+l;o.append((dt,c,a,i,l,x,y,z))
    return o
def forecast(b,withpend=True):
    ev=[(max(TODAY,bankday(c['due'])),-c['a'],0,c) for c in OPEN_OUT if c['bank']==b]+[(max(TODAY,bankday(c['due'])),0,c['a'],c) for c in OPEN_IN if c['bank']==b and c['due']>=TODAY]
    ev.sort(key=lambda e:e[0]);lo=hi=bal(b);r=[]
    for dt,o,i,c in ev: lo+=o;hi+=o+i;r.append((dt,c,o,i,lo,hi))
    return r
if __name__=='__main__':
    tot=0
    for a in ACC: print(a,bal(a));tot+=bal(a)
    assert tot==0
    assert bal(WAL)==sum(c['a'] for c in C.values() if c['st']=='في الخزنة')
    assert bal(COL)==sum(c['a'] for c in C.values() if c['st']=='تحت التحصيل')
    assert -bal(PAY)==sum(c['a'] for c in OPEN_OUT)
    for p in NAMES: print(NAMES[p],bal(AP if p in SUP else AR,p))
    for f in forecast(B1): print(f[0],f[1]['no'],f[2],f[3],f[4],f[5])
