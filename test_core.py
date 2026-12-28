import io, json, zipfile
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
import pytest, fitz
from PIL import Image
from sqlalchemy import update
from core import Store, STATES, DELIVERY, cents, stamp, now, orders, put_asset, get_asset
from documents import pdf_order, png_order
from integrations import import_ficha

@pytest.fixture
def db(tmp_path):
    s=Store('sqlite:///'+str(tmp_path/'test.db'))
    for code,price in [('018-LAV',9800),('012-TV',4200)]:s.save_product(dict(code=code,category='TEST',name='Producto '+code,model='MODELO '+code,description='Inverter',normal=price+1000,offer=price))
    return s
C=dict(nombre='CLIENTE DE PRUEBA',ci='0000000',celular='70000000',ciudad='Oruro',razon='',nit='',modalidad=DELIVERY[0],destino='Oruro',direccion='')
def test_create_and_security(db):
    n,t=db.create(C,{'018-LAV':1,'012-TV':2});o=db.get(n,t)
    assert n.endswith('-1000') and o['total']==1820000 and o['status']==STATES[0]
    with pytest.raises(PermissionError):db.get(n,'fake')
    with pytest.raises(ValueError):db.create(dict(C,ci=''),{'018-LAV':1})
    assert db.create(C,{'018-LAV':1})[0].endswith('-1001')
def test_edit_and_expiration(db):
    n,t=db.create(C,{'018-LAV':1});o=db.get(n,t);db.edit(n,C,{'018-LAV':2},1,t);x=db.get(n,t);assert x['total']==1960000 and x['expires']==o['expires'] and x['revision']==2
    with pytest.raises(ValueError):db.edit(n,C,{'018-LAV':3},1,t)
    with db.engine.begin() as c:c.execute(update(orders).values(expires=stamp(now()-timedelta(seconds=1))))
    assert db.get(n,t)['status']==STATES[4]
    with pytest.raises(ValueError):db.edit(n,C,{'018-LAV':2},2,t)
    db.extend(n,3);assert db.get(n,t)['status']==STATES[0] and len(db.events(n))==3

def test_paid_and_shipping(db):
    n,t=db.create(C,{'018-LAV':1});db.receipt(n,t,b'%PDF-fake','application/pdf',1)
    with pytest.raises(ValueError):db.edit(n,C,{'018-LAV':2},1,t)
    with pytest.raises(ValueError):db.transition(n,STATES[1],1)
    db.transition(n,STATES[1],980000);o=db.get(n,t);db.edit(n,C,{'018-LAV':2},o['revision'],admin=True)
    with pytest.raises(ValueError):db.transition(n,STATES[2])
    db.reconcile(n,1960000,'Pago adicional verificado');db.transition(n,STATES[2]);db.transition(n,STATES[3]);assert db.get(n,t)['status']==STATES[3]

def test_sold(db):
    n,t=db.create(C,{'018-LAV':1});db.save_product(dict(code='018-LAV',category='TEST',name='Producto',model='Modelo',normal=10000,offer=9000,available=False))
    with pytest.raises(ValueError):db.create(C,{'018-LAV':1})
    with pytest.raises(ValueError):db.edit(n,C,{'018-LAV':2},1,t)
    db.edit(n,C,{'018-LAV':1,'012-TV':1},1,t);assert db.get(n,t)['total']==1400000

def test_concurrent(db):
    with ThreadPoolExecutor(max_workers=6) as ex:r=list(ex.map(lambda _:db.create(C,{'018-LAV':1})[0],range(12)))
    assert len(set(r))==12 and sorted(int(n.split('-')[-1]) for n in r)==list(range(1000,1012))

def test_pdf_png(db,tmp_path):
    n,t=db.create(C,{'018-LAV':1,'012-TV':1});o=db.get(n,t);pdf=pdf_order(o,demo=True);png=png_order(pdf)
    with fitz.open(stream=pdf,filetype='pdf') as d:assert n in ''.join(p.get_text() for p in d) and '14.000,00' in ''.join(p.get_text() for p in d)
    assert Image.open(io.BytesIO(png)).width>1000
    (tmp_path/'preview.pdf').write_bytes(pdf)

def test_cancel(db):
    n,t=db.create(C,{'012-TV':1});db.transition(n,STATES[5],note='Cliente solicita');assert db.get(n,t)['status']==STATES[5]
    with pytest.raises(ValueError):db.extend(n,2)

def test_ficha_and_asset(db):
    b=io.BytesIO();im=io.BytesIO();Image.new('RGB',(20,20),'orange').save(im,'PNG')
    with zipfile.ZipFile(b,'w') as z:
        z.writestr('datos.json',json.dumps({'version':1,'datos':{'codigo':'A','nombre':'Test','modelo':'M','caracteristicas':'Inverter','normal':'18.600','oferta':'9.800'},'archivos':{'foto':'archivos/foto.bin'}}));z.writestr('archivos/foto.bin',im.getvalue())
    p=import_ficha(b.getvalue(),'LAVADORAS');assert p['offer']=='9800' and p['photo'].startswith('data:image/png;base64,');db.save_product(p);put_asset(db,'logo',im.getvalue());assert get_asset(db,'logo')==im.getvalue()

def test_received_receipt_does_not_expire_while_pending(db):
    n,t=db.create(C,{'018-LAV':1});db.receipt(n,t,b'%PDF-fake','application/pdf',1)
    with db.engine.begin() as c:c.execute(update(orders).values(expires=stamp(now()-timedelta(seconds=1))))
    o=db.get(n,t)
    assert o['status']==STATES[0] and o['receipt'] and o['paid']==0
    with pytest.raises(ValueError):db.receipt(n,t,b'%PDF-other','application/pdf',1)
    with pytest.raises(ValueError):db.edit(n,C,{'018-LAV':2},1,t)
    db.transition(n,STATES[1],980000)
    assert db.get(n,t)['status']==STATES[1]

def test_rejected_receipt_after_deadline_expires(db):
    n,t=db.create(C,{'018-LAV':1});db.receipt(n,t,b'%PDF-fake','application/pdf',1)
    with db.engine.begin() as c:c.execute(update(orders).values(expires=stamp(now()-timedelta(seconds=1))))
    db.reject_receipt(n,'No corresponde al pago')
    assert db.get(n,t)['status']==STATES[4] and not db.get(n,t)['receipt']
    with pytest.raises(ValueError):db.receipt(n,t,b'%PDF-other','application/pdf',1)
    db.extend(n,1)
    o=db.get(n,t)
    db.receipt(n,t,b'%PDF-new','application/pdf',o['revision'])
    assert db.get(n,t)['status']==STATES[0] and db.get(n,t)['receipt']

def test_receipt_cannot_be_uploaded_after_deadline(db):
    n,t=db.create(C,{'018-LAV':1})
    with db.engine.begin() as c:c.execute(update(orders).values(expires=stamp(now()-timedelta(seconds=1))))
    with pytest.raises(ValueError):db.receipt(n,t,b'%PDF-late','application/pdf',1)
    assert db.get(n,t)['status']==STATES[4]

@pytest.mark.parametrize('mode,city,address,valid',[
    (DELIVERY[0],'','',True),
    (DELIVERY[0],'La Paz','Dirección anterior',True),
    (DELIVERY[1],'','',False),
    (DELIVERY[1],'Cochabamba','',True),
    (DELIVERY[1],'Cochabamba','Av. Ejemplo',True),
    (DELIVERY[2],'','Av. Ejemplo',False),
    (DELIVERY[2],'Cochabamba',' ',False),
    (DELIVERY[2],'Cochabamba','Av. Ejemplo',True),
    ('','','',False),
])
def test_delivery_requirements(db,mode,city,address,valid):
    customer=dict(C,modalidad=mode,destino=city,direccion=address)
    if not valid:
        with pytest.raises(ValueError):db.create(customer,{'018-LAV':1})
        return
    n,t=db.create(customer,{'018-LAV':1});o=db.get(n,t)
    assert o['customer']['destino']==('' if mode==DELIVERY[0] else city)
    assert o['customer']['direccion']==('' if mode==DELIVERY[0] else address)
    with fitz.open(stream=pdf_order(o,demo=True),filetype='pdf') as doc:
        txt=''.join(page.get_text() for page in doc)
        assert ('CIUDAD DEL ENVIO:' in txt)==(mode!=DELIVERY[0])
        assert ('DIRECCION DE ENTREGA:' in txt)==(mode!=DELIVERY[0] and bool(address))

def test_edit_delivery(db):
    n,t=db.create(dict(C,modalidad=DELIVERY[2],destino='La Paz',direccion='Av. Ejemplo'),{'018-LAV':1})
    before=db.get(n,t)
    with pytest.raises(ValueError):db.edit(n,dict(C,modalidad=DELIVERY[2],destino='La Paz',direccion=''),{'018-LAV':1},1,t)
    db.edit(n,dict(C,modalidad=DELIVERY[0],destino='La Paz',direccion='Av. Ejemplo'),{'018-LAV':1},1,t)
    after=db.get(n,t)
    assert after['customer']['destino']==after['customer']['direccion']==''
    assert after['number']==before['number'] and after['expires']==before['expires']


def test_logistics_privacy_and_delivery(db):
    n,t=db.create(dict(C,modalidad=DELIVERY[1],destino='Cochabamba'),{'018-LAV':1})
    with pytest.raises(ValueError):db.save_logistics(n,{'carrier':'Prueba'})
    db.transition(n,STATES[1],980000)
    db.save_logistics(n,{'carrier':'Prueba','tracking_number':'123','estimated_date':'02/12/2026','customer_note':'Retiro en oficina','internal_note':'Solo administración'},guide=b'%PDF-test',mime='application/pdf')
    a=db.get(n,admin=True);o=db.get(n,t)
    assert a['logistics']['internal_note']=='Solo administración'
    assert 'internal_note' not in o['logistics'] and o['logistics']['tracking_number']=='123'
    assert a['guide']==b'%PDF-test'
    with pytest.raises(PermissionError):db.get(n,'invalid')
    with pytest.raises(ValueError):db.save_logistics(n,{'estimated_date':'99/99/2026'})
    with pytest.raises(ValueError):db.save_logistics(n,{},guide=b'invalid',mime='application/pdf')
    db.transition(n,STATES[2])
    assert db.get(n,t)['logistics']['dispatched_at']
    db.transition(n,STATES[3])
    assert db.get(n,t)['logistics']['delivered_at']
    assert any(e['event']=='Datos logísticos actualizados' for e in db.events(n))

def test_pickup_logistics(db):
    n,t=db.create(C,{'018-LAV':1});db.transition(n,STATES[1],980000)
    db.save_logistics(n,{'pickup_date':'02/12/2026','pickup_hours':'09:00 a 18:00','carrier':'No corresponde'})
    o=db.get(n,t)
    assert o['logistics']['pickup_hours']=='09:00 a 18:00'
    assert 'carrier' not in o['logistics'] and o['guide'] is None
    db.transition(n,STATES[2])
    assert not db.get(n,t)['logistics'].get('dispatched_at')


def test_product_png_snapshot(db):
    import base64
    from product_images import photo_data, PREFIX
    image=Image.new('RGBA',(400,700),(20,80,200,255))
    b=io.BytesIO();image.save(b,'PNG')
    photo=photo_data(b.getvalue())
    with Image.open(io.BytesIO(base64.b64decode(photo[len(PREFIX):]))) as im:
        assert im.size==(800,800) and im.mode=='RGBA'
        assert im.getpixel((0,0))[3]==0
        assert im.getpixel((400,400))[3]==255
    p=dict(code='PHOTO-TEST',category='LAVADORAS',name='Producto con foto',model='M',normal=5000,offer=4000,photo=photo)
    db.save_product(p,create_only=True)
    with pytest.raises(ValueError):db.save_product(dict(p,name='Duplicado'),create_only=True)
    n,t=db.create(C,{'PHOTO-TEST':1})
    o=db.get(n,t)
    assert o['items'][0]['category']=='LAVADORAS'
    snapshot=o['items'][0]['photo']
    with Image.open(io.BytesIO(base64.b64decode(snapshot[len(PREFIX):]))) as im:
        assert im.size==(180,180)
    db.save_product(dict(p,photo='',offer=3900))
    assert db.get(n,t)['items'][0]['photo']==snapshot
    assert db.get(n,t)['total']==400000

def test_product_invalid_image():
    from product_images import photo_data
    with pytest.raises(ValueError):photo_data(b'not an image')


def test_delete_test_order_preserves_other_orders_and_sequence(db):
    n,t=db.create(C,{'018-LAV':1})
    other,other_token=db.create(C,{'012-TV':1})
    o=db.get(n,admin=True)
    with pytest.raises(ValueError):
        db.delete_test_order(n,n,o['updated'],confirmed=False)
    with pytest.raises(ValueError):
        db.delete_test_order(n,other,o['updated'],confirmed=True)
    with pytest.raises(ValueError):
        db.delete_test_order(n,n,'stale',confirmed=True)
    db.transition(n,STATES[1],980000)
    o=db.get(n,admin=True)
    db.delete_test_order(n,n,o['updated'],confirmed=True)
    with pytest.raises(PermissionError):db.get(n,t)
    assert not db.events(n)
    assert [x['number'] for x in db.list()]==[other]
    assert db.get(other,other_token)['total']==420000
    assert len(db.catalog(True))==2
    assert db.create(C,{'018-LAV':1})[0].endswith('-1002')


def test_reservation_payment_lifecycle(db):
    from core import RESERVED, RESERVATION_EXPIRED
    n,t=db.create(C,{'018-LAV':1})
    o=db.get(n,t)
    with pytest.raises(ValueError):db.reservation_payment(n,294000,7,o['updated'],False)
    db.receipt(n,t,b'%PDF-first','application/pdf',o['revision'])
    o=db.get(n,t)
    db.reservation_payment(n,294000,7,o['updated'],True)
    a=db.get(n,t)
    assert a['status']==RESERVED and a['paid']==294000 and a['total']==980000
    assert timedelta(days=6, hours=23)<__import__('datetime').datetime.fromisoformat(a['expires'])-now()<=timedelta(days=7)
    assert a['number']==n and not a['receipt']
    assert db.reservation_receipts(n)[0]['data']==b'%PDF-first'
    with pytest.raises(ValueError):db.reservation_payment(n,10000,7,o['updated'],True)
    with pytest.raises(ValueError):db.transition(n,STATES[2])
    with pytest.raises(ValueError):db.edit(n,C,{'018-LAV':2},a['revision'],t)
    with pytest.raises(ValueError):db.reservation_payment(n,686001,7,a['updated'],True)
    db.receipt(n,t,b'%PDF-second','application/pdf',a['revision'])
    a=db.get(n,t)
    db.reservation_payment(n,100000,7,a['updated'])
    b=db.get(n,t)
    assert b['paid']==394000 and b['expires']==a['expires']
    with db.engine.begin() as c:c.execute(update(orders).where(orders.c.number==n).values(expires=stamp(now()-timedelta(seconds=1))))
    b=db.get(n,t)
    assert b['status']==RESERVATION_EXPIRED and b['paid']==394000
    with pytest.raises(ValueError):db.receipt(n,t,b'%PDF-late','application/pdf',b['revision'])
    db.extend(n,24)
    b=db.get(n,t)
    assert b['status']==RESERVED and b['paid']==394000
    db.receipt(n,t,b'%PDF-final','application/pdf',b['revision'])
    b=db.get(n,t)
    db.reservation_payment(n,586000,7,b['updated'])
    assert db.get(n,t)['status']==STATES[1] and db.get(n,t)['paid']==980000
    assert len(db.reservation_receipts(n))==3
    db.transition(n,STATES[2])
    assert db.get(n,t)['status']==STATES[2]

def test_reservation_expired_activation_and_cancel(db):
    from core import RESERVED, RESERVATION_EXPIRED
    n,t=db.create(C,{'012-TV':1})
    with db.engine.begin() as c:c.execute(update(orders).where(orders.c.number==n).values(expires=stamp(now()-timedelta(seconds=1))))
    a=db.get(n,t)
    assert a['status']==STATES[4]
    db.reservation_payment(n,126000,7,a['updated'],True)
    b=db.get(n,t)
    assert b['status']==RESERVED and b['paid']==126000
    with pytest.raises(ValueError):db.transition(n,STATES[5])
    db.transition(n,STATES[5],note='Devolución por coordinar')
    assert db.get(n,t)['paid']==126000 and db.get(n,t)['status']==STATES[5]

def test_reserved_documents_and_summary(db):
    from core import RESERVED
    from dashboard import summarize
    from order_management import filter_rows, read_rows
    n,t=db.create(C,{'012-TV':1})
    a=db.get(n,t);db.reservation_payment(n,126000,7,a['updated'],True)
    b=db.get(n,t)
    with fitz.open(stream=pdf_order(b,demo=True),filetype='pdf') as doc:
        txt=' '.join(page.get_text() for page in doc)
        assert 'EN RESERVA' in txt and 'SALDO PENDIENTE' in txt and '2.940,00' in txt and '1.260,00' in txt
        assert 'VALIDO POR 2 HORAS' not in txt
    m=summarize(db.dashboard_rows())
    assert m['reserved']==1 and m['deposits']==126000 and m['balance']==294000 and m['confirmed']==126000 and m['paid']==0
    assert len(filter_rows(read_rows(db),RESERVED,''))==1


def test_reservation_deadline_add_and_exact(db):
    from datetime import datetime
    from core import RESERVED, TZ
    n,t=db.create(C,{'012-TV':1})
    a=db.get(n,t);db.reservation_payment(n,126000,7,a['updated'],True)
    a=db.get(n,t)
    db.receipt(n,t,b'%PDF-new','application/pdf',a['revision'])
    a=db.get(n,t)
    old=datetime.fromisoformat(a['expires'])
    db.set_reservation_deadline(n,a['updated'],days=3)
    b=db.get(n,t)
    assert datetime.fromisoformat(b['expires'])==old+timedelta(days=3)
    assert b['status']==RESERVED and b['paid']==126000 and b['total']==420000
    assert b['number']==n and b['items']==a['items'] and b['customer']==a['customer']
    assert b['receipt']==a['receipt'] and b['receipt_revision']==b['revision']
    assert len(db.reservation_receipts(n))==1
    exact=(now().astimezone(TZ)+timedelta(days=2)).replace(second=0,microsecond=0)
    db.set_reservation_deadline(n,b['updated'],deadline=exact)
    c=db.get(n,t)
    assert c['expires']==stamp(exact) and c['paid']==b['paid']
    assert 'Plazo de reserva:' in db.events(n)[-1]['event']
    with pytest.raises(ValueError):db.set_reservation_deadline(n,b['updated'],days=1)
    for kwargs in ({'days':0},{'days':366},{'deadline':now()-timedelta(days=1)},{'deadline':datetime(2030,1,1)},{'days':1,'deadline':exact},{}):
        with pytest.raises(ValueError):db.set_reservation_deadline(n,c['updated'],**kwargs)
    assert db.get(n,t)['expires']==c['expires']
    with fitz.open(stream=pdf_order(c,demo=True),filetype='pdf') as doc:
        txt=' '.join(page.get_text() for page in doc)
        assert exact.strftime('%d/%m/%Y') in txt

def test_reservation_deadline_reactivation_and_state_guard(db):
    from datetime import datetime
    from core import RESERVED, RESERVATION_EXPIRED
    n,t=db.create(C,{'012-TV':1})
    a=db.get(n,t)
    with pytest.raises(ValueError):db.set_reservation_deadline(n,a['updated'],days=7)
    db.reservation_payment(n,126000,7,a['updated'],True)
    with db.engine.begin() as c:c.execute(update(orders).where(orders.c.number==n).values(expires=stamp(now()-timedelta(days=2))))
    b=db.get(n,t);assert b['status']==RESERVATION_EXPIRED
    with pytest.raises(ValueError):db.set_reservation_deadline(n,b['updated'],days=3)
    before=now()
    db.set_reservation_deadline(n,b['updated'],days=3,availability_confirmed=True)
    c=db.get(n,t)
    assert c['status']==RESERVED and c['paid']==126000
    assert before+timedelta(days=3)<=datetime.fromisoformat(c['expires'])<=now()+timedelta(days=3)
    db.reservation_payment(n,294000,7,c['updated'])
    d=db.get(n,t)
    assert d['status']==STATES[1]
    with pytest.raises(ValueError):db.set_reservation_deadline(n,d['updated'],days=1)
