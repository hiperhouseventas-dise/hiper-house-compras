"""Administrative shipping queue. Uses the existing orders and logistics records."""
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from core import STATES, DELIVERY, money, local
from order_management import read_rows, preview_rows, display_status, filter_rows

PREP='POR PREPARAR / DESPACHAR'
SENT='ENVIADOS / LISTOS PARA RECOGER'
DONE='ENTREGADOS'
GROUPS={PREP:STATES[1],SENT:STATES[2],DONE:STATES[3]}

def shipping_controls(o,store,side_effect,prefix):
    s=o['status'];n=o['number']
    if s not in STATES[1:3]:return
    pickup=o['customer']['modalidad']==DELIVERY[0]
    if s==STATES[1]:
        label='MARCAR LISTO PARA RECOGER' if pickup else 'MARCAR PAGADO | ENVIADO'
        check='Confirmo que los productos están listos para recoger.' if pickup else 'Confirmo que los productos fueron entregados a la transportadora.'
        target=STATES[2]
        event='Pedido listo para recoger' if pickup else 'Pedido enviado'
        if o['paid']!=o['total']:
            st.warning('Existe una diferencia de pago por conciliar. Resuélvela desde Órdenes antes de continuar.')
            return
        if not pickup and not (o.get('logistics') or {}).get('carrier'):
            st.info('Se recomienda registrar la transportadora y la guía antes de marcar el pedido como enviado.')
    else:
        label='MARCAR ENTREGADO AL CLIENTE';check='Confirmo que el cliente recibió sus productos.';target=STATES[3];event='Pedido entregado'
    confirmed=st.checkbox(check,key=prefix+'check')
    if st.button(label,type='primary',disabled=not confirmed,key=prefix+'transition',use_container_width=True):
        try:
            store.transition(n,target,expected_updated=o['updated'])
            side_effect(event,store.get(n,admin=True))
            st.session_state['notice']=event+': '+n
            st.rerun()
        except ValueError as e:st.error(str(e))

def shipping_preview():
    rows=[o for o in preview_rows() if o['status'] in STATES[1:4]]
    for i,o in enumerate(rows):
        mode=DELIVERY[i]
        o['customer']['modalidad']=mode
        o['customer']['destino']='' if i==0 else 'Cochabamba'
        o['customer']['direccion']='Av. Ejemplo #123' if i==2 else ''
        o['logistics']={'pickup_hours':'Horario de ejemplo'} if i==0 else {'carrier':'TRANSPORTADORA DE PRUEBA','tracking_number':'00012345'}
    return rows

def shipping_admin(store,side_effect,logistics_admin):
    st.markdown('<div class="hh-title">GESTIÓN DE ENVÍOS Y ENTREGAS</div>',unsafe_allow_html=True)
    demo=st.toggle('Vista de prueba (datos ficticios, solo consulta)',key='hh_shipping_demo')
    if demo:st.warning('DEMOSTRACIÓN: no se guardan datos ni se cambian estados reales.')
    try:rows=shipping_preview() if demo else [o for o in read_rows(store) if o['status'] in STATES[1:4]]
    except SQLAlchemyError:
        st.error('No se pudo consultar los pedidos. Actualiza la página.');return
    cols=st.columns(3)
    for col,(label,state) in zip(cols,GROUPS.items()):
        col.metric(label,sum(o['status']==state for o in rows))
    group=st.radio('Estado logístico',['TODOS']+list(GROUPS),horizontal=True,key='hh_shipping_group')
    mode=st.selectbox('Modalidad de entrega',['TODAS']+DELIVERY,key='hh_shipping_mode')
    query=st.text_input('Buscar por orden, cliente, carnet o celular',key='hh_shipping_search')
    matched=filter_rows(rows,GROUPS.get(group,'TODOS'),query)
    if mode!='TODAS':matched=[o for o in matched if o['customer']['modalidad']==mode]
    if not matched:st.info('No hay pedidos que coincidan con los filtros.');return
    st.dataframe([{'Orden':o['number'],'Cliente':o['customer']['nombre'],'Modalidad':o['customer']['modalidad'],'Destino':o['customer'].get('destino') or 'Oruro','Estado':display_status(o)} for o in matched],hide_index=True,use_container_width=True)
    by={o['number']:o for o in matched}
    n=st.selectbox('Selecciona un pedido',['']+list(by),format_func=lambda x:x+' · '+by[x]['customer']['nombre'] if x else '— Selecciona una orden —',key='hh_shipping_select_demo' if demo else 'hh_shipping_select')
    if not n:return
    o=by[n] if demo else store.get(n,admin=True)
    if o['status'] not in STATES[1:4]:st.info('El estado de esta orden cambió. Actualiza la consulta.');return
    d=o['customer'];pickup=d['modalidad']==DELIVERY[0]
    st.divider();st.subheader(n);st.write(display_status(o))
    for k,label in [('nombre','Cliente'),('celular','Celular'),('modalidad','Modalidad'),('destino','Ciudad de envío'),('direccion','Dirección')]:
        if d.get(k):st.text(label+': '+d[k])
    st.subheader('PRODUCTOS DEL PEDIDO')
    for i in o['items']:st.write(str(i['qty'])+' × '+i['name']+' · '+i['code'])
    st.caption('Importe pagado: '+money(o['paid']))
    if demo:
        st.subheader('DATOS LOGÍSTICOS DE LA ORDEN')
        if pickup:
            st.text_input('Fecha estimada para el recojo',disabled=True,key='demo_pickup_date')
            st.text_input('Horario disponible para el recojo',value='Horario de ejemplo',disabled=True,key='demo_pickup_hours')
        else:
            st.text_input('Nombre de la transportadora',value='TRANSPORTADORA DE PRUEBA',disabled=True,key='demo_carrier')
            st.text_input('Número de guía',value='00012345',disabled=True,key='demo_tracking')
            st.text_input('Fecha y hora de despacho',disabled=True,key='demo_dispatched')
            st.text_input('Fecha estimada de entrega',disabled=True,key='demo_estimated')
        st.text_area('Observaciones para el cliente',disabled=True,key='demo_ship_note')
        st.button('GUARDAR DATOS LOGÍSTICOS (PRUEBA)',disabled=True)
        if o['status']==STATES[1]:st.button('MARCAR LISTO PARA RECOGER (PRUEBA)' if pickup else 'MARCAR PAGADO | ENVIADO (PRUEBA)',disabled=True)
        elif o['status']==STATES[2]:st.button('MARCAR ENTREGADO AL CLIENTE (PRUEBA)',disabled=True)
        return
    logistics_admin(o)
    shipping_controls(o,store,side_effect,'hh_ship_'+n+'_'+o['updated']+'_')
    with st.expander('HISTORIAL DE LA ORDEN'):
        for e in store.events(n):st.write(local(e['time'])+' | '+e['actor']+' | '+e['event'])
