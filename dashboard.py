"""Administrative summary. Periods are based on order creation, not payment date."""
import html
from datetime import datetime, timedelta
import streamlit as st
from core import STATES, RESERVED, RESERVATION_EXPIRED, RESERVATIONS, TZ, money, now, local, orders, effective
from sqlalchemy import select

def summarize(rows):
    waiting=[o for o in rows if o['status']==STATES[0]]
    paid=[o for o in rows if o['status'] in STATES[1:4]]
    reserves=[o for o in rows if o['status'] in RESERVATIONS]
    reserve_review=[o for o in reserves if o.get('receipt')]
    return dict(
        reserved=sum(o['status']==RESERVED for o in reserves),reservation_expired=sum(o['status']==RESERVATION_EXPIRED for o in reserves),
        deposits=sum(o['paid'] for o in reserves),balance=sum(o['total']-o['paid'] for o in reserves),
        total=len(rows),confirmed=sum(o['paid'] for o in paid)+sum(o['paid'] for o in reserves),
        paid=len(paid),waiting=sum(not o['receipt'] for o in waiting),
        review=sum(bool(o['receipt']) for o in waiting)+len(reserve_review),
        ordinary_review=sum(bool(o['receipt']) for o in waiting),
        review_amount=sum(o['total'] for o in waiting if o['receipt'])+sum(o['total']-o['paid'] for o in reserve_review),
        preparing=sum(o['status']==STATES[1] for o in rows),
        shipped=sum(o['status']==STATES[2] for o in rows),
        delivered=sum(o['status']==STATES[3] for o in rows),
        expired=sum(o['status']==STATES[4] for o in rows),
        cancelled=sum(o['status']==STATES[5] for o in rows),
        reconciliation=sum(o['paid']!=o['total'] for o in paid),
    )

def period_rows(rows,period,today=None):
    today=today or now().astimezone(TZ).date()
    if period=='TODAS LAS FECHAS':return rows
    start=today if period=='HOY' else today-timedelta(days=6) if period=='ÚLTIMOS 7 DÍAS' else today.replace(day=1)
    return [o for o in rows if start<=datetime.fromisoformat(o['created']).astimezone(TZ).date()<=today]

def card(label,value,color,note=''):
    return ('<div class="hh-dash-card" style="border-left-color:'+color+'">'
            '<div class="hh-dash-label">'+html.escape(label)+'</div>'
            '<div class="hh-dash-value" style="color:'+color+'">'+html.escape(str(value))+'</div>'
            '<div class="hh-dash-note">'+html.escape(note)+'</div></div>')

def read_dashboard_rows(store):
    # Older cached Store instances may not have dashboard_rows after a hot reload.
    method=getattr(store,'dashboard_rows',None)
    if callable(method):
        return method()
    q=select(orders.c.number,orders.c.created,orders.c.expires,orders.c.status,orders.c.total,orders.c.paid,orders.c.receipt.is_not(None).label('receipt')).order_by(orders.c.created.desc())
    with store.engine.connect() as c:
        rows=[]
        for r in c.execute(q).mappings():
            d=dict(r);d['status']=effective(d);rows.append(d)
        return rows

def dashboard(store,go_orders):
    rows=read_dashboard_rows(store)
    all_stats=summarize(rows)
    st.markdown('''<style>
    .hh-dash-head{background:linear-gradient(110deg,#151515,#363636);border-radius:12px;padding:15px;text-align:center;color:#ff8a00;font-family:Inter,Arial,sans-serif;font-size:1.4rem;font-weight:900}
    .hh-dash-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
    .hh-dash-card{background:#fff;color:#222;border:1px solid #e6e6e6;border-left:5px solid #ed710c;border-radius:10px;padding:11px 10px;min-height:96px;box-sizing:border-box;box-shadow:0 2px 5px #0001}
    .hh-dash-label{font-family:Inter,Arial,sans-serif;font-weight:850;font-size:.79rem;line-height:1.2}
    .hh-dash-value{font-family:Inter,Arial,sans-serif;font-weight:900;font-size:clamp(1.1rem,3.1vw,1.75rem);line-height:1.25;margin:5px 0;overflow-wrap:anywhere}
    .hh-dash-note{font-size:.73rem;color:#737373;line-height:1.3}
    .hh-dash-bar{display:flex;align-items:center;gap:9px;margin:7px 0;color:#333;font-size:.84rem}
    .hh-dash-bar-label{flex:0 0 42%;overflow-wrap:anywhere}
    .hh-dash-bar-track{flex:1;min-width:0;background:#e9e9e9;border-radius:5px;height:10px;overflow:hidden}
    .hh-dash-bar-fill{height:100%;border-radius:5px}
    .hh-dash-bar b{min-width:2rem;text-align:right}
    @media(max-width:420px){.hh-dash-card{padding:9px 7px}.hh-dash-label{font-size:.72rem}.hh-dash-note{font-size:.68rem}}
    </style><div class="hh-dash-head">RESUMEN GENERAL</div>''',unsafe_allow_html=True)
    st.caption('Datos de órdenes registradas · Hora de Bolivia: '+now().astimezone(TZ).strftime('%d/%m/%Y %H:%M'))
    period=st.radio('Periodo de registro de las órdenes',['HOY','ÚLTIMOS 7 DÍAS','ESTE MES','TODAS LAS FECHAS'],index=2,horizontal=True,key='hh_dashboard_period')
    subset=period_rows(rows,period)
    m=summarize(subset)
    tiles=[('ÓRDENES REGISTRADAS',m['total'],'#ed710c','Incluye todos los estados'),
           ('IMPORTE CONFIRMADO',money(m['confirmed']),'#178338','Pagos totales y anticipos no anulados'),
           ('ÓRDENES PAGADAS',m['paid'],'#178338','Incluye enviadas y entregadas'),
           ('ÓRDENES ENTREGADAS',m['delivered'],'#178338','Entrega confirmada'),
           ('ÓRDENES VENCIDAS',m['expired'],'#bf2525','Sin comprobante vigente'),
           ('ÓRDENES ANULADAS',m['cancelled'],'#bf2525','Fuera del importe confirmado'),
           ('ÓRDENES EN RESERVA',m['reserved'],'#ed710c','Reservas vigentes'),
           ('ANTICIPOS RECIBIDOS',money(m['deposits']),'#178338','Reservas vigentes y vencidas'),
           ('SALDOS POR COBRAR',money(m['balance']),'#bf2525','Reservas vigentes y vencidas'),
           ('RESERVAS VENCIDAS',m['reservation_expired'],'#bf2525','Revisar anticipo y plazo')]
    st.markdown('<div class="hh-dash-grid">'+''.join(card(*x) for x in tiles)+'</div>',unsafe_allow_html=True)
    st.caption('El periodo corresponde a la fecha de creación de cada orden. El importe confirmado es el saldo registrado como pagado, no un extracto bancario ni ingresos por fecha de cobro.')
    st.subheader('ATENCIÓN PENDIENTE')
    st.caption('Todas las fechas: no se ocultan tareas pendientes al cambiar el periodo.')
    tasks=[('COMPROBANTES POR VERIFICAR',all_stats['review'],'#ed710c',money(all_stats['review_amount'])+' por verificar'),
           ('PENDIENTES DE PAGO',all_stats['waiting'],'#a87900','Sin comprobante recibido'),
           ('POR PREPARAR / DESPACHAR',all_stats['preparing'],'#ed710c','Incluye recojo en tienda'),
           ('ENVIADOS / LISTOS PARA RECOGER',all_stats['shipped'],'#178338','Pendientes de entrega'),
           ('DIFERENCIAS POR CONCILIAR',all_stats['reconciliation'],'#bf2525','Revisar importe pagado'),
           ('RESERVAS VENCIDAS',all_stats['reservation_expired'],'#bf2525','Coordinar reactivación o tratamiento del anticipo')]
    st.markdown('<div class="hh-dash-grid">'+''.join(card(*x) for x in tasks)+'</div>',unsafe_allow_html=True)
    if all_stats['review']:st.warning('Hay comprobantes que requieren tu verificación.')
    col1,col2=st.columns(2)
    with col1:st.button('VER PAGOS POR REVISAR',use_container_width=True,on_click=go_orders,args=('PAGO EN VERIFICACIÓN',))
    with col2:st.button('VER PEDIDOS POR PREPARAR',use_container_width=True,on_click=go_orders,args=(STATES[1],))
    st.subheader('DISTRIBUCIÓN DE ÓRDENES')
    bars=[('Pendientes de pago',m['waiting'],'#c9a125'),('Pago en verificación',m['ordinary_review'],'#ed710c'),('En reserva',m['reserved'],'#ed710c'),('Reserva vencida',m['reservation_expired'],'#c62c2c'),('En preparación',m['preparing'],'#ed710c'),('Enviadas / listas',m['shipped'],'#29a34b'),('Entregadas',m['delivered'],'#178338'),('Vencidas',m['expired'],'#c62c2c'),('Anuladas',m['cancelled'],'#9e9e9e')]
    st.markdown(''.join('<div class="hh-dash-bar"><span class="hh-dash-bar-label">'+label+'</span><div class="hh-dash-bar-track"><div class="hh-dash-bar-fill" style="width:'+str(100*count/max(1,m['total']))+'%;background:'+color+'"></div></div><b>'+str(count)+'</b></div>' for label,count,color in bars),unsafe_allow_html=True)
    st.subheader('ÚLTIMAS ÓRDENES DEL PERIODO')
    if not subset:
        st.info('Todavía no hay órdenes registradas en el periodo seleccionado.')
    else:
        recent=[]
        for o in subset[:10]:
            status='PAGO EN VERIFICACIÓN' if o['status']==STATES[0] and o['receipt'] else o['status']
            recent.append({'ORDEN':o['number'],'REGISTRO':local(o['created']),'ESTADO':status,'TOTAL':money(o['total'])})
        st.dataframe(recent,hide_index=True,use_container_width=True)
    st.button('IR A GESTIÓN DE ÓRDENES',use_container_width=True,on_click=go_orders,args=('TODOS',))
