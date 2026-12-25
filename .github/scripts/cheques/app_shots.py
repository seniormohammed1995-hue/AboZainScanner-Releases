"""Real app screens + Excel from the sample data. python app_shots.py <repo> <out> [ar|en]"""
import os, sys, tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen'); os.environ['QT_SCALE_FACTOR']='1.5'
repo,out,lang=sys.argv[1:4]; os.makedirs(out,exist_ok=True); sys.path[:0]=[repo,os.path.dirname(os.path.abspath(__file__))]
sys.path.insert(0,os.path.join(repo,'tests'))
import conftest, data as S
from openscan import i18n; i18n.set_language_for_this_run(lang)
from openscan.qt.QtWidgets import QApplication
from openscan.qt.QtGui import QFontDatabase,QFont
app=QApplication([])
for n in ('Regular','Bold'): i=QFontDatabase.addApplicationFont(f'{repo}/openscan/fonts/Cairo-{n}.ttf')
from openscan.gui import theme, cheques_ui as U
theme.set_theme(sys.argv[4] if len(sys.argv)>4 else 'light')
app.setLayoutDirection(i18n.layout_direction())
WIN=os.name=='nt'
app.setStyleSheet(theme._base_stylesheet(theme.current()) if WIN else theme.stylesheet().replace('"Segoe UI"','"Cairo"') if hasattr(theme,'stylesheet') else theme._base_stylesheet(theme.current()).replace('"Segoe UI"','"Cairo"'))
from openscan.core import cheque_book as B, cheque_export as X
b=B.ChequeBook(tempfile.mkdtemp()+'/reg',S.TODAY)
EN=dict(N='Al Nour Cement',F='Al Fajr Steel',H='Hassan Electrical',W='Al Waha Real Estate',A='Al Amal Housing')
en=lang=='en'; nm=EN if en else S.NAMES
bk={S.B1:b.add_bank('Bank 1' if en else S.B1),S.B2:b.add_bank('Bank 2' if en else S.B2)}
b.add_book(bk[S.B1],'000451','000475');b.add_book(bk[S.B2],'001101','001125')
b.set_balance(bk[S.B1],S.D(2026,12,26),51997000);b.set_balance(bk[S.B2],S.D(2026,12,26),23000000)
b.set_setting('backup_folder',tempfile.mkdtemp())
K={'تسليم':'hand','صرف':'clear','إلغاء':'cancel','إيداع':'deposit','تحصيل':'collect','ارتداد':'bounce','تظهير':'endorse'}
ids={}
PR={S.P1:'Palm Tower',S.P2:'School'}
import re
for k,c in S.C.items():
    d='out' if c['dir']=='صادر' else 'in'
    why=re.sub('فاتورة','Invoice',re.sub('مستخلص','Extract',re.sub('بدل الشيك','Replaces',c['why']))) if en else c['why']
    ids[k]=b.add(d,bk[c['bank']],c['no'],nm[c['p']],c['a']*100,c['due'],c['ev'][0][0],ids['I3'] if k=='I4' else None,crossed=k in('O4','O5'),purpose=why,project=PR[c['pr']] if en else c['pr'])
    for dt,e in c['ev'][1:]:
        b.move(ids[k],K[e],dt,fee=3000 if e=='ارتداد' else 0,note=('Insufficient funds' if en else 'رصيد غير كاف') if e=='ارتداد' else (nm['H'] if e=='تظهير' else ''))
w=U.ChequesWindow(None,b);w.show()
sfx='-en' if en else '';sfx+='-dark' if theme.current()['name']=='dark' else ''
def shot(x,n): app.processEvents();app.processEvents();x.grab().save(f'{out}/{n}{sfx}.png')
shot(w,'today');w.tabs.setCurrentIndex(1);shot(w,'register');w.tabs.setCurrentIndex(2);shot(w,'months');w.tabs.setCurrentIndex(3);shot(w,'banks')
pr=U.QPrinter();pr.setOutputFormat(U.QPrinter.PdfFormat);pr.setOutputFileName(f'{out}/list{sfx}.pdf');U.list_document(b,w.shown,w._list_title(),w.count.text()).print_(pr)
p=U.ChequePage(w,b,ids['I3']);p.show();shot(p,'cheque')
f=U.ChequeForm(w,b,'out');f.party.setText(nm['N']);f.amount.setText('200,000');f.due.setDate(U.QDate(2027,1,5));f.show();shot(f,'new');f.due.pick.click();shot(f.due.findChild(U.QDialog),'calendar')
if not en and not sfx: X.export_all(b,f'{out}/cheques-sample.xlsx')
b.close()
