"""Order management: filtered list, safe export, and read-only preview."""
import html, io, json, re, unicodedata
from datetime import datetime, timedelta
import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from core import effective, STATES, RESERVED, RESERVATION_EXPIRED, RESERVATIONS, DELIVERY, TZ, now, stamp, local, money

REVIEW='PAGO EN VERIFICACIÓN'
FILTERS=['TODOS',REVIEW]+STATES+list(RESERVATIONS)
COLORS={STATES[0]:('#8a6900','#fff4cb'),REVIEW:('#b95400','#fff0dc'),STATES[1]:('#b95400','#fff0dc'),STATES[2]:('#18783b','#e6f5e9'),STATES[3]:('#18783b','#e6f5e9'),STATES[4]:('#bb2222','#fde8e8'),STATES[5]:('#bb2222','#fde8e8'),RESERVED:('#b95400','#fff0dc'),RESERVATION_EXPIRED:('#bb2222','#fde8e8')}

def display_status(o):
    if o['status']==STATES[0] and o.get('receipt'):return REVIEW
    if o['status'] in RESERVATIONS and o.get('receipt'):return o['status']+' | '+REVIEW
    if o.get('customer',{}).get('modalidad')==DELIVERY[0]:
        if o['status']==STATES[1]:return 'PAGADO | EN PREPARACIÓN PARA RECOJO'
        if o['status']==STATES[2]:return 'PAGADO | LISTO PARA RECOGER'
    return o['status']

def read_rows(store):
    # Only fetch text and numbers for the list; load documents for the selected order.
    # Static SQL avoids mixing cached SQLAlchemy metadata with reloaded modules.
    q=text("""SELECT number, created, expires, updated, status, revision,
                     customer, items, total, paid,
                     (receipt IS NOT NULL) AS receipt
              FROM orders
              ORDER BY created DESC""")
    with store.engine.connect() as c:
        result=[]
        for row in c.execute(q).mappings():
            o=dict(row);o['status']=effective(o)
            o['customer']=json.loads(o['customer']);o['items']=json.loads(o['items'])
            result.append(o)
        return result

def normalized(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(s).casefold()) if not unicodedata.combining(c))

def filter_rows(rows,state,query,start=None,end=None):
    tokens=normalized(query).split()
    result=[]
    for o in rows:
        s=o['status']
        if state==REVIEW and not (s in (STATES[0],*RESERVATIONS) and o.get('receipt')):continue
        if state==STATES[0] and (s!=STATES[0] or o.get('receipt')):continue
        if state not in ('TODOS',REVIEW,STATES[0]) and s!=state:continue
        day=datetime.fromisoformat(o['created']).astimezone(TZ).date()
        if (start and day<start) or (end and day>end):continue
        d=o['customer']
        hay=normalized(' '.join(str(x) for x in [o['number'],d.get('nombre',''),d.get('ci',''),d.get('celular','')]))
        # Also match phone or ID typed without spaces or punctuation.
        compact=re.sub(r'[^a-z0-9]','',hay)
        if not all(t in hay or (re.sub(r'[^a-z0-9]','',t) and re.sub(r'[^a-z0-9]','',t) in compact) for t in tokens):continue
        result.append(o)
    return result

def safe(v):
    return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v

def export_orders(rows):
    wb=Workbook();ws=wb.active;ws.title='Órdenes'
    details=wb.create_sheet('Productos por orden')
    ws.append(['Orden','Registro','Vencimiento','Estado','Versión','Cliente','CI','Celular','Ciudad','Razón social','NIT','Modalidad','Destino','Dirección','Total Bs','Pagado Bs','Comprobante recibido','Saldo pendiente Bs'])
    details.append(['Orden','Código','Modelo','Producto','Cantidad','Precio unitario Bs','Subtotal Bs'])
    for o in rows:
        d=o['customer']
        ws.append([safe(v) for v in [o['number'],local(o['created']),local(o['expires']),display_status(o),o['revision'],*[d.get(k,'') for k in ['nombre','ci','celular','ciudad','razon','nit','modalidad','destino','direccion']],o['total']/100,o['paid']/100,'SÍ' if o.get('receipt') else 'NO',max(0,o['total']-o['paid'])/100]])
        for i in o['items']:
            details.append([safe(v) for v in [o['number'],i['code'],i['model'],i['name'],i['qty'],i['offer']/100,i['subtotal']/100]])
    for sheet,amount_cols in [(ws,(15,16,18)),(details,(6,7))]:
        sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
        for cell in sheet[1]:
            cell.font=Font(color='FFFFFF',bold=True);cell.fill=PatternFill('solid',fgColor='202020')
        for col in sheet.columns:
            sheet.column_dimensions[get_column_letter(col[0].column)].width=min(52,max(15,max(len(str(c.value or '')) for c in col)+2))
        for row in sheet.iter_rows(min_row=2):
            for idx in amount_cols:row[idx-1].number_format='#,##0.00'
    b=io.BytesIO();wb.save(b);return b.getvalue()

def preview_rows():
    t=now()
    rows=[]
    for i,(status,receipt) in enumerate([(STATES[0],True),(STATES[0],False),(STATES[1],True),(STATES[2],True),(STATES[3],True),(STATES[4],False),(STATES[5],False)]):
        amount=(4250+i*500)*100
        rows.append(dict(number='OC-DEMO-'+str(i+1).zfill(4),created=stamp(t-timedelta(minutes=i*12)),expires=stamp(t+timedelta(hours=2)),status=status,receipt=receipt,revision=1,total=amount,paid=amount if status in STATES[1:4] else 0,customer=dict(nombre='CLIENTE DE PRUEBA '+str(i+1),ci='DEMO-'+str(i+1),celular='70000000',ciudad='Oruro',modalidad=DELIVERY[1],destino='Cochabamba'),items=[dict(code='DEMO-TV',model='MODELO DE PRUEBA',name='PRODUCTO DE EJEMPLO',qty=1,offer=amount,subtotal=amount)]))
    return rows

def table_html(rows):
    h=html.escape
    parts=[]
    for o in rows:
        d=o['customer'];label=display_status(o)
        color,bg=COLORS.get(REVIEW if label==REVIEW else o['status'],('#333','#eee'))
        parts.append('<tr><td><b>'+h(o['number'])+'</b><small>'+h(local(o['created']))+'</small></td><td>'+h(d.get('nombre',''))+'<small>'+h(d.get('ci',''))+' · '+h(d.get('celular',''))+'</small></td><td><span class="hh-orders-badge" style="color:'+color+';background:'+bg+'">'+h(label)+'</span></td><td class="hh-orders-amount">'+h(money(o['total']))+'</td><td class="hh-orders-amount">'+h(money(o['paid']))+'</td></tr>')
    return '<div class="hh-orders-scroll"><table class="hh-orders-table"><thead><tr><th>N° DE ORDEN / REGISTRO</th><th>CLIENTE / CI / CELULAR</th><th>ESTADO</th><th>TOTAL</th><th>PAGADO</th></tr></thead><tbody>'+''.join(parts)+'</tbody></table></div>'

def orders_list(store):
    st.markdown('''<style>
    .hh-orders-header{background:#171717;color:#ff8a00;border-radius:10px;padding:12px;text-align:center;font:900 1.25rem Inter,Arial,sans-serif}
    .hh-orders-scroll{overflow-x:auto;border:1px solid #ddd;border-radius:10px;background:#fff}
    .hh-orders-table{width:100%;min-width:660px;border-collapse:collapse;color:#222;font-family:Inter,Arial,sans-serif;font-size:.79rem}
    .hh-orders-table th{background:#222;color:#fff;padding:10px 8px;text-align:left;font-size:.72rem;white-space:nowrap}
    .hh-orders-table td{border-bottom:1px solid #eee;padding:10px 8px;vertical-align:top}
    .hh-orders-table tr:nth-child(even) td{background:#fafafa}
    .hh-orders-table td small{display:block;color:#888;font-size:.69rem;margin-top:3px}
    .hh-orders-badge{display:inline-block;font-size:.72rem;font-weight:800;border-radius:5px;padding:5px 7px;line-height:1.25}
    .hh-orders-amount{font-weight:800;white-space:nowrap;text-align:right}
    </style><div class="hh-orders-header">GESTIÓN DE ÓRDENES DE COMPRA</div>''',unsafe_allow_html=True)
    demo=st.toggle('Vista de prueba (datos ficticios, solo consulta)',key='hh_orders_demo')
    if demo:st.warning('DEMOSTRACIÓN: estas órdenes no existen en la base de datos. No se guardan ni exportan.')
    try:
        rows=preview_rows() if demo else read_rows(store)
    except SQLAlchemyError:
        st.error('No se pudo consultar las órdenes. No se ha modificado ningún registro. Actualiza la página o utiliza la vista de prueba.')
        return None
    st.caption('Consulta por fecha de registro en hora de Bolivia. Estado actualizado al cargar la página.')
    filt=st.selectbox('Filtrar estado',FILTERS,key='hh_orders_filter')
    query=st.text_input('Buscar por N° de orden, nombre, carnet o celular',key='hh_orders_search',placeholder='Escribe para buscar')
    date_mode=st.radio('Periodo',['TODAS LAS FECHAS','HOY','ÚLTIMOS 7 DÍAS','ESTE MES','RANGO PERSONALIZADO'],horizontal=True,key='hh_orders_period')
    today=now().astimezone(TZ).date();start=end=None
    if date_mode=='RANGO PERSONALIZADO':
        col1,col2=st.columns(2)
        with col1:start=st.date_input('Desde',value=today.replace(day=1),key='hh_orders_from')
        with col2:end=st.date_input('Hasta',value=today,key='hh_orders_to')
        if start>end:st.error('La fecha inicial no puede ser posterior a la final.');return None
    elif date_mode!='TODAS LAS FECHAS':
        start=today if date_mode=='HOY' else today-timedelta(days=6) if date_mode=='ÚLTIMOS 7 DÍAS' else today.replace(day=1);end=today
    matched=filter_rows(rows,filt,query,start,end)
    c1,c2=st.columns(2)
    c1.metric('Órdenes encontradas',len(matched))
    c2.metric('Importe confirmado',money(sum(o['paid'] for o in matched if o['status'] in (*STATES[1:4],*RESERVATIONS))))
    if not demo:st.download_button('EXPORTAR ÓRDENES FILTRADAS A EXCEL',export_orders(matched),'ordenes_hiper_house.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
    if not matched:st.info('No hay órdenes que coincidan con los filtros.');return None
    page_count=(len(matched)+24)//25
    page=st.number_input('Página',min_value=1,max_value=page_count,value=1,step=1,key='hh_orders_page_'+str(page_count)) if page_count>1 else 1
    visible=matched[(page-1)*25:page*25]
    st.markdown(table_html(visible),unsafe_allow_html=True)
    st.caption(f'Mostrando {(page-1)*25+1}–{(page-1)*25+len(visible)} de {len(matched)} órdenes.')
    by={o['number']:o for o in matched}
    chosen=st.selectbox('Selecciona una orden para consultar su detalle',['']+list(by),format_func=lambda n:'— Selecciona una orden —' if not n else n+' · '+by[n]['customer']['nombre'],key='hh_orders_selection_demo' if demo else 'hh_orders_selection_real')
    if not chosen:return None
    if demo:
        o=by[chosen];st.subheader(o['number']);st.write(display_status(o))
        st.write('Cliente: '+o['customer']['nombre']);st.write('Total: '+money(o['total']))
        st.caption('Vista de prueba: las acciones de pago, edición y envío están deshabilitadas.')
        return None
    return chosen
