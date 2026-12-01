import io, html
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from reportlab.lib.utils import ImageReader
from PIL import Image as PILImage
import fitz
from core import money, local, STATES
ORANGE=colors.HexColor('#ef710c'); GRAY=colors.HexColor('#777777'); BLACK=colors.HexColor('#161616')
FOOTER=['La presente ORDEN DE COMPRA, solo tiene validez de 2 horas, no constituye una Reserva de Producto por mas tiempo','La disponibilidad del producto esta sujeta el momento de usted concretar el pago','Recomendamos concretar el pago de tu compra de manera inmediata para garantizar la disponibilidad de tus productos']

def pdf_order(o,logo=None,qr=None,demo=False):
    buf=io.BytesIO(); w,h=A4
    doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=28,rightMargin=28,topMargin=47,bottomMargin=63)
    story=[]; width=w-56
    def p(v,size=9,bold=False,color=BLACK):return Paragraph(html.escape(str(v or '—')).replace('\n','<br/>'),ParagraphStyle('x',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,leading=size*1.27,textColor=color,spaceAfter=3))
    def section(name):
        t=Table([[p(name,10,True,colors.white)]],colWidths=[width]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),ORANGE),('VALIGN',(0,0),(-1,-1),'MIDDLE')]));story.extend([Spacer(1,7),t,Spacer(1,5)])
    def image(data,maxw,maxh):
        im=PILImage.open(io.BytesIO(data)); im.thumbnail((1200,1200)); b=io.BytesIO();im.save(b,'PNG');b.seek(0);iw,ih=im.size;scale=min(maxw/iw,maxh/ih);x=Image(b,width=iw*scale,height=ih*scale);x.hAlign='LEFT';return x
    if logo:story.append(image(logo,180,65))
    else:story.append(p('HIPER HOUSE',24,True,ORANGE))
    story.extend([p('IMPORTADORA Y DISTRIBUIDORA DE EQUIPOS PARA EL HOGAR - HIPERHOUSE SRL  | Nit 300 948 027',8,False,GRAY),p('ORURO: Calle Bolivar #390 - Entre Av. Brasil y Rajka Bakovic    |    Tel. 78096999 | 62409595',8,False,GRAY),Spacer(1,8)])
    if demo:story.append(p('DEMOSTRACIÓN — SIN VALIDEZ COMERCIAL',11,True,ORANGE))
    status=o['status']; sc=colors.HexColor('#ba8b00' if status==STATES[0] else '#c82121' if status in STATES[4:] else '#148a39')
    statusp=p(status,11,True,sc)
    if status==STATES[1]:statusp=Paragraph('<font color="#148a39">PAGADO</font> | <font color="#ef710c">EN PROCESO DE ENVIO</font>',ParagraphStyle('state',fontName='Helvetica-Bold',fontSize=11,leading=14))
    story.extend([p(o['number'],19,True,ORANGE),statusp,p('Registro: '+local(o['created'])+'  |  Versión: '+str(o['revision'])),p('Vencimiento vigente: '+local(o['expires'])+' (hora Bolivia)')])
    c=o['customer']
    section('DATOS DEL CLIENTE'); story.extend([p('NOMBRES Y APELLIDOS: '+c['nombre']),p('CARNET DE IDENTIDAD: '+c['ci']+'   |   NUMERO DE CELULAR/WHATSAPP: '+c['celular']),p('CIUDAD: '+c['ciudad'])])
    section('DATOS PARA LA FACTURA');story.append(p('RAZON SOCIAL o NOMBRE: '+c['razon']+'   |   NIT: '+c['nit']))
    section('INFORMACION PARA EL ENVIO GRATUITO');story.append(p(c['modalidad'],9,True))
    if c['modalidad'].startswith('ENVIO'):
        delivery_line='CIUDAD DEL ENVIO: '+c['destino']
        if c['direccion']:delivery_line+='   |   DIRECCION DE ENTREGA: '+c['direccion']
        story.append(p(delivery_line))
    if c['modalidad'].startswith('ENVIO'):story.append(p('Tiempo de Entrega hasta '+('24 Horas' if c['modalidad'].endswith('TRANSPORTADORA') else '24 - 48 Horas')))
    section('DETALLE DE LA COMPRA')
    rows=[[p(x,9,True,colors.white) for x in ['PRODUCTO / MODELO / CÓDIGO','CANT.','P. UNITARIO','TOTAL']]]
    for i in o['items']:
        rows.append([p(i['name']+'\nModelo: '+i['model']+' | Cod. Producto: '+i['code']+'\n'+i['description'],8),p(i['qty']),p(money(i['offer'])),p(money(i['subtotal']))])
    t=Table(rows,colWidths=[width-216,48,84,84],repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),ORANGE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f4f4f4')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,1),(-1,-1),.35,colors.HexColor('#dddddd'))]));story.append(t)
    total=Table([[p('SUBTOTAL',9,True),p(money(o['total']))],[p('ENVÍO GRATUITO',9,True),p(money(0))],[p('TOTAL A PAGAR',14,True,colors.white),p(money(o['total']),16,True,colors.white)]],colWidths=[width-165,165]);total.setStyle(TableStyle([('BACKGROUND',(0,2),(-1,2),ORANGE),('VALIGN',(0,0),(-1,-1),'MIDDLE')]));story.extend([Spacer(1,8),total])
    if o['paid']:story.append(p('Pago confirmado: '+money(o['paid'])+' | Diferencia: '+money(o['total']-o['paid'])))
    if demo and status==STATES[0] and not o.get('receipt'):
        qr_demo=Table([[p('ESPACIO PARA QR BANCARIO\nNO VÁLIDO PARA PAGOS',9,True,GRAY)]],colWidths=[100],rowHeights=[100],hAlign='LEFT')
        qr_demo.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#f5f5f5')),('BOX',(0,0),(-1,-1),1,GRAY),('VALIGN',(0,0),(-1,-1),'MIDDLE')]))
        story.extend([Spacer(1,8),KeepTogether([p('INSTRUCCIONES DE PAGO',11,True),qr_demo,p('Documento de prueba: no realizar pagos. En una orden real se mostrará el QR bancario y las instrucciones para cargar el comprobante.')])])
    elif qr and status==STATES[0] and not o.get('receipt'):
        story.extend([Spacer(1,8),KeepTogether([p('INSTRUCCIONES DE PAGO',11,True),image(qr,100,100),p('Realiza el pago por el importe indicado y carga tu comprobante en el enlace privado de la orden.')])])
    elif status==STATES[0]:story.append(p('Comprobante en revisión.' if o.get('receipt') else 'QR bancario pendiente de configuración. No realizar pagos con este ejemplo.',9,True))
    def frame(cv,d):
        cv.setFillColor(BLACK);cv.rect(0,h-35,w,35,fill=1,stroke=0);cv.setFillColor(ORANGE);cv.setFont('Helvetica-Bold',18);cv.drawCentredString(w/2,h-24,'ORDEN DE COMPRA')
        cv.setFillColor(BLACK);cv.rect(0,0,w,51,fill=1,stroke=0);cv.setFillColor(colors.white);cv.setFont('Helvetica',7.6)
        for k,s in enumerate(FOOTER):cv.drawCentredString(w/2,36-k*10,s)
        cv.setFont('Helvetica',7);cv.drawRightString(w-10,5,str(d.page))
    doc.build(story,onFirstPage=frame,onLaterPages=frame);return buf.getvalue()

def png_order(pdf):
    with fitz.open(stream=pdf,filetype='pdf') as d:
        ims=[]
        for page in d:
            pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);ims.append(PILImage.frombytes('RGB',(pix.width,pix.height),pix.samples))
        image=PILImage.new('RGB',(max(i.width for i in ims),sum(i.height for i in ims)), 'white');y=0
        for i in ims:image.paste(i,(0,y));y+=i.height
        b=io.BytesIO();image.save(b,'PNG');return b.getvalue()
