"""ASTRA retro report presentation, based on web/style.css. No planning logic."""
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Table, TableStyle, Paragraph
from xml.sax.saxutils import escape

C={k:colors.HexColor(v) for k,v in dict(desktop='#181818',paper='#e8e6eb',white='#f6f5f3',ink='#171719',muted='#56535e',line='#a29eac',chrome='#bbb5c5',blue='#24269b',lime='#dfff91',pink='#ffa6bc',red='#f36b70',yellow='#f8d35a',green='#79c6a1',water='#dce1f2',land='#d6d6cb').items()}
WIDTH=504

def report_styles():
    p=lambda name,**kw:ParagraphStyle(name,**kw)
    return {
        'title':p('title',fontName='Helvetica-Bold',fontSize=27,leading=30,textColor=C['ink'],backColor=C['pink'],borderPadding=(8,9,8,9),spaceAfter=17,keepWithNext=True),
        'eyebrow':p('eyebrow',fontName='Courier-Bold',fontSize=10,leading=13,textColor=C['lime'],backColor=C['blue'],borderPadding=(5,8,5,8),spaceAfter=14,keepWithNext=True),
        'h':p('h',fontName='Courier-Bold',fontSize=12,leading=16,textColor=C['blue'],spaceBefore=13,spaceAfter=5,keepWithNext=True),
        'body':p('body',fontName='Helvetica',fontSize=10,leading=14,textColor=C['ink'],spaceAfter=5),
        'small':p('small',fontName='Helvetica',fontSize=9,leading=12,textColor=C['muted'],spaceAfter=4),
        'cell':p('cell',fontName='Helvetica',fontSize=9,leading=12,textColor=C['ink']),
        'th':p('th',fontName='Courier-Bold',fontSize=8.5,leading=11,textColor=C['lime']),
        'stat':p('stat',fontName='Courier-Bold',fontSize=23,leading=27,textColor=C['blue']),
        'statlabel':p('statlabel',fontName='Courier',fontSize=8.3,leading=11,textColor=C['ink']),
        'warning':p('warning',fontName='Courier',fontSize=8.6,leading=12,textColor=C['ink'],backColor=C['yellow'],borderPadding=5,spaceBefore=5,spaceAfter=6),
    }

def report_table(rows,widths,styles):
    widths=[w*WIDTH/sum(widths) for w in widths]
    t=Table([[Paragraph(escape(str(x)),styles['th' if i==0 else 'cell']) for x in row] for i,row in enumerate(rows)],colWidths=widths,repeatRows=1,hAlign='LEFT',spaceAfter=6)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),C['blue']),('ROWBACKGROUNDS',(0,1),(-1,-1),[C['white'],C['paper']]),('VALIGN',(0,0),(-1,-1),'TOP'),('BOX',(0,0),(-1,-1),.7,C['line']),('LINEBELOW',(0,0),(-1,-1),.35,C['line']),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    return t

def style_stats(t):
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),C['lime']),('BOX',(0,0),(-1,-1),.8,C['blue']),('LINEAFTER',(0,0),(-2,-1),.5,C['line']),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,0),8),('BOTTOMPADDING',(0,1),(-1,1),8),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),8)]));return t

def desktop_page(c,d,full=False):
    w,h=d.pagesize;c.saveState()
    c.setFillColor(C['desktop']);c.rect(0,0,w,h,stroke=0,fill=1)
    # Dotted desktop chrome, outside the content window only.
    c.setFillColor(colors.HexColor('#303030'))
    for x in range(4,int(w),8):
        for y in range(4,int(h),8):
            if 38<x<w-38 and 42<y<h-61:continue
            c.circle(x,y,.48,stroke=0,fill=1)
    c.setFillColor(colors.HexColor('#080808'));c.rect(42,40,w-78,h-100,stroke=0,fill=1)
    c.setFillColor(C['white']);c.setStrokeColor(C['chrome']);c.setLineWidth(2.5);c.rect(39,43,w-78,h-100,stroke=1,fill=1)
    c.setFillColor(C['lime']);c.setFont('Helvetica-Bold',25);c.drawString(43,h-36,'astra*')
    c.setFillColor(C['white']);c.setFont('Courier',8);c.drawString(120,h-32,'AERIAL RECONNAISSANCE')
    label='FULL CAPACITY' if full else 'CURRENT FLEET'
    c.setFillColor(C['pink'] if full else C['lime']);c.setStrokeColor(C['chrome']);c.rect(w-187,h-41,145,21,stroke=1,fill=1)
    c.setFillColor(C['ink']);c.setFont('Courier-Bold',9);c.drawCentredString(w-114.5,h-34,label)
    c.setFillColor(C['chrome']);c.setFont('Courier',8);c.drawString(43,25,'ASTRA / RESEARCH PROTOTYPE / NOT FLIGHT APPROVAL')
    c.setFillColor(C['lime']);c.setFont('Courier-Bold',9);c.drawRightString(w-43,25,f'PAGE {d.page:02d}')
    c.restoreState()
