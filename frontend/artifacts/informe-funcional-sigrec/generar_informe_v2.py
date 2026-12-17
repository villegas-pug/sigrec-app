# -*- coding: utf-8 -*-
"""Genera la versión 2 (rediseño visual) del Informe funcional SIGREC 2026.

Conserva hechos y cifras del informe original (generar_informe.py), pero:
- resume el cuerpo en viñetas, tarjetas, hitos y pasos;
- anota las capturas con marcadores numerados y comentarios;
- concentra las salvedades de auditoría en cuadros «Alcance y límites» y en los anexos.

Uso: python generar_informe_v2.py
Requiere: reportlab y Pillow. No modifica el PDF original ni las capturas.
"""
import re
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Circle
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle, Image as RLImage, PageBreak, KeepTogether, Flowable, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'Informe_funcional_SIGREC_2026_v2.pdf'
TMP = Path(tempfile.gettempdir()) / 'sigrec_informe_v2'
TMP.mkdir(parents=True, exist_ok=True)

FONTS = Path('C:/Windows/Fonts')
pdfmetrics.registerFont(TTFont('Arial', str(FONTS / 'arial.ttf')))
pdfmetrics.registerFont(TTFont('Arial-Bold', str(FONTS / 'arialbd.ttf')))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial', boldItalic='Arial-Bold')

# ───────────────────────── Paleta y sistema visual ─────────────────────────
H = colors.HexColor
NAVY, BLUE, RED, RED2 = H('#17375e'), H('#24466b'), H('#a91d2c'), H('#c82233')
INK, MUTED = H('#26334a'), H('#536172')
GREEN, GREEN_BG = H('#23805e'), H('#e7f2ee')
BLUE_BG, GRAY_BG = H('#edf2f8'), H('#f2f5f8')
AMBER, AMBER_BG = H('#b7791f'), H('#fdf3e0')
SLATE, SLATE_BG = H('#4a5d73'), H('#f2f5f8')
LINE = H('#cbd5df')

# tipo de cuadro → (color, fondo, icono)
KINDS = {
    'benefit': (GREEN, GREEN_BG, 'check'),   # beneficio para el lector
    'key': (BLUE, BLUE_BG, 'star'),          # hallazgo clave
    'warn': (AMBER, AMBER_BG, 'warn'),       # atención, límite o pendiente
    'how': (SLATE, SLATE_BG, 'arrow'),       # cómo se usa
}
STATUS = {  # estado de cada función
    'OBSERVADA': GREEN,
    'PARCIAL': AMBER,
    'SOLO DOCUMENTADA': SLATE,
}

W = 17.4 * cm
styles = {}


def add_style(name, **kw):
    base = dict(fontName='Arial', fontSize=9.8, leading=14.2, textColor=INK, spaceAfter=6)
    base.update(kw)
    styles[name] = ParagraphStyle(name=name, **base)


add_style('Body')
add_style('Lead', fontSize=11, leading=16, textColor=NAVY, spaceAfter=10)
add_style('Bullet', leftIndent=13, bulletIndent=2, spaceAfter=3.5, bulletFontName='Arial-Bold', bulletColor=RED)
add_style('Small', fontSize=8.2, leading=11.2, textColor=MUTED, spaceAfter=6)
add_style('Caption', fontSize=8, leading=10.5, textColor=MUTED, alignment=TA_CENTER, spaceBefore=4, spaceAfter=6)
add_style('Cell', fontSize=8.4, leading=11.2, spaceAfter=0)
add_style('CellB', fontName='Arial-Bold', fontSize=8.4, leading=11.2, spaceAfter=0, textColor=NAVY)
add_style('CellW', fontName='Arial-Bold', fontSize=8.4, leading=11.2, spaceAfter=0, textColor=colors.white)
add_style('CellWC', fontName='Arial-Bold', fontSize=8.2, leading=10.5, spaceAfter=0, textColor=colors.white, alignment=TA_CENTER)
add_style('H1W', fontName='Arial-Bold', fontSize=17, leading=21, textColor=colors.white, spaceAfter=0)
add_style('H2', fontName='Arial-Bold', fontSize=12.5, leading=16, textColor=NAVY, spaceAfter=0)
add_style('H3', fontName='Arial-Bold', fontSize=10.4, leading=14, textColor=RED, spaceBefore=8, spaceAfter=4, keepWithNext=1)
add_style('FnTitle', fontName='Arial-Bold', fontSize=13.5, leading=17, textColor=NAVY, spaceAfter=1)
add_style('FnPurpose', fontSize=8.8, leading=11.8, textColor=MUTED, spaceAfter=0)
add_style('FnNum', fontName='Arial-Bold', fontSize=15, leading=20, textColor=colors.white, alignment=TA_CENTER, spaceAfter=0)
add_style('KpiVal', fontName='Arial-Bold', fontSize=22, leading=25, textColor=NAVY, spaceAfter=1)
add_style('KpiLab', fontName='Arial-Bold', fontSize=8.6, leading=11, textColor=INK, spaceAfter=1)
add_style('KpiNote', fontSize=7.6, leading=10, textColor=MUTED, spaceAfter=0)
add_style('Tl', fontSize=7.6, leading=10, textColor=INK, spaceAfter=0)
add_style('Toc0', fontName='Arial-Bold', fontSize=10.2, leading=16.5, textColor=NAVY, spaceAfter=0)
add_style('Toc1', fontSize=9.2, leading=14, textColor=INK, leftIndent=14, spaceAfter=0)


def md(s):
    """Escapa XML y convierte **negrita** en <b>."""
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', escape(s))


def P(s, style='Body'):
    return Paragraph(md(s), styles[style])


def bullets(items, style='Bullet'):
    return [Paragraph(md(t), styles[style], bulletText='•') for t in items]


# ───────────────────────── Iconos vectoriales ─────────────────────────
def icon(kind, color, size=18):
    d = Drawing(size, size)
    r = size / 2.0
    if kind == 'warn':
        d.add(Polygon([r, size - 1, 1, 2, size - 1, 2], fillColor=color, strokeColor=color))
        d.add(String(r, 4.2, '!', fontName='Arial-Bold', fontSize=11, fillColor=colors.white, textAnchor='middle'))
        return d
    d.add(Circle(r, r, r - 0.5, fillColor=color, strokeColor=color))
    w = colors.white
    if kind == 'check':
        d.add(Line(5, 9, 8, 6, strokeColor=w, strokeWidth=1.9))
        d.add(Line(8, 6, 13.5, 12.5, strokeColor=w, strokeWidth=1.9))
    elif kind == 'star':
        import math
        pts = []
        for i in range(10):
            ang = math.pi / 2 + i * math.pi / 5
            rad = 6.2 if i % 2 == 0 else 2.7
            pts += [r + rad * math.cos(ang), r - 0.3 + rad * math.sin(ang)]
        d.add(Polygon(pts, fillColor=w, strokeColor=w))
    elif kind == 'arrow':
        d.add(Line(4.5, r, 11.5, r, strokeColor=w, strokeWidth=1.9))
        d.add(Polygon([13.8, r, 10, r + 3.2, 10, r - 3.2], fillColor=w, strokeColor=w))
    elif kind == 'info':
        d.add(String(r, 4.2, 'i', fontName='Arial-Bold', fontSize=11, fillColor=w, textAnchor='middle'))
    return d


def marker(n, size=17):
    d = Drawing(size, size)
    d.add(Circle(size / 2.0, size / 2.0, size / 2.0 - 0.4, fillColor=RED2, strokeColor=colors.white))
    d.add(String(size / 2.0, size / 2.0 - 3.3, str(n), fontName='Arial-Bold', fontSize=9.5,
                 fillColor=colors.white, textAnchor='middle'))
    return d


# ───────────────────────── Componentes de página ─────────────────────────
class TocMark(Flowable):
    """Marca invisible que alimenta el índice y el encabezado corriente."""
    def __init__(self, level, text):
        super().__init__()
        self.level, self.text = level, text
        self.keepWithNext = 1

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        pass


story = []


def h1(text, toc=True):
    if toc:
        story.append(TocMark(0, text))
    t = Table([[Paragraph(md(text), styles['H1W'])]], colWidths=[W])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), NAVY), ('LINEBEFORE', (0, 0), (0, 0), 7, RED2),
                           ('LEFTPADDING', (0, 0), (-1, -1), 14), ('TOPPADDING', (0, 0), (-1, -1), 9),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 10)]))
    t.keepWithNext = 1
    story.append(t)
    story.append(Spacer(1, 10))


def h2(text):
    t = Table([[Paragraph(md(text), styles['H2'])]], colWidths=[W])
    t.setStyle(TableStyle([('LINEBEFORE', (0, 0), (0, 0), 3.5, RED2), ('LINEBELOW', (0, 0), (-1, -1), 0.5, LINE),
                           ('LEFTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 3),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    t.keepWithNext = 1
    story.append(Spacer(1, 8))
    story.append(t)
    story.append(Spacer(1, 7))


def h3(text):
    story.append(CondPageBreak(8 * cm))  # evita subtítulos huérfanos al pie de página
    story.append(Paragraph(md(text), styles['H3']))


def callout(kind, title, body=None, width=W):
    color, bg, ic = KINDS[kind]
    ts = ParagraphStyle(name='ct' + kind, parent=styles['CellB'], fontSize=9, leading=12, textColor=color, spaceAfter=2)
    cell = []
    if title:
        cell.append(Paragraph(md(title), ts))
    if isinstance(body, (list, tuple)):
        cell += [Paragraph(md(b), styles['Cell'], bulletText='•') for b in body]
    elif body:
        cell.append(Paragraph(md(body), styles['Cell']))
    t = Table([[icon(ic, color), cell]], colWidths=[1.05 * cm, width - 1.05 * cm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), bg), ('LINEBEFORE', (0, 0), (0, 0), 3, color),
                           ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (0, 0), 8),
                           ('LEFTPADDING', (1, 0), (1, 0), 2), ('TOPPADDING', (0, 0), (-1, -1), 7),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (-1, 0), (-1, -1), 8)]))
    return t


def put(*flows, gap=7):
    for f in flows:
        story.append(f)
        story.append(Spacer(1, gap))


def kpis(items):
    """items: (valor, etiqueta, nota, color)."""
    cells, widths, style = [], [], [('VALIGN', (0, 0), (-1, -1), 'TOP')]
    for i, (v, lab, note, col) in enumerate(items):
        if i:
            cells.append('')
            widths.append(0.4 * cm)
        c = len(cells)
        cells.append([Paragraph(md(v), styles['KpiVal']), Paragraph(md(lab), styles['KpiLab']),
                      Paragraph(md(note), styles['KpiNote'])])
        widths.append((W - 0.4 * cm * (len(items) - 1)) / len(items))
        style += [('BACKGROUND', (c, 0), (c, 0), GRAY_BG), ('LINEABOVE', (c, 0), (c, 0), 3, col),
                  ('LEFTPADDING', (c, 0), (c, 0), 8), ('RIGHTPADDING', (c, 0), (c, 0), 6),
                  ('TOPPADDING', (c, 0), (c, 0), 8), ('BOTTOMPADDING', (c, 0), (c, 0), 8)]
    t = Table([cells], colWidths=widths)
    t.setStyle(TableStyle(style))
    return t


def cards(items, colors_=None):
    """Tarjetas en columnas: items = (titulo, [viñetas]) o (titulo, 'texto')."""
    n = len(items)
    gap = 0.3 * cm
    cw = (W - gap * (n - 1)) / n
    head, body, widths, style = [], [], [], []
    for i, (title, content) in enumerate(items):
        if i:
            head.append('')
            body.append('')
            widths.append(gap)
        c = len(head)
        col = (colors_ or [NAVY, BLUE, RED])[i % 3]
        head.append(Paragraph(md(title), styles['CellW']))
        body.append(bullets(content, 'Cell') if isinstance(content, (list, tuple)) else Paragraph(md(content), styles['Cell']))
        widths.append(cw)
        style += [('BACKGROUND', (c, 0), (c, 0), col), ('BACKGROUND', (c, 1), (c, 1), GRAY_BG),
                  ('LEFTPADDING', (c, 0), (c, 1), 8), ('RIGHTPADDING', (c, 0), (c, 1), 7),
                  ('TOPPADDING', (c, 0), (c, 0), 6), ('BOTTOMPADDING', (c, 0), (c, 0), 6),
                  ('TOPPADDING', (c, 1), (c, 1), 7), ('BOTTOMPADDING', (c, 1), (c, 1), 8)]
    # las viñetas de tarjeta usan sangría propia
    t = Table([head, body], colWidths=widths)
    t.setStyle(TableStyle(style + [('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    return t


def steps(items, color=NAVY):
    """Pasos con flecha: items = (titulo, texto)."""
    n = len(items)
    arrow_w = 0.7 * cm
    cw = (W - arrow_w * (n - 1)) / n
    row, widths, style = [], [], [('VALIGN', (0, 0), (-1, -1), 'TOP')]
    for i, (title, text) in enumerate(items):
        if i:
            d = Drawing(arrow_w, 14)
            d.add(Line(3, 7, 15, 7, strokeColor=RED2, strokeWidth=1.8))
            d.add(Polygon([18, 7, 13, 10.5, 13, 3.5], fillColor=RED2, strokeColor=RED2))
            row.append(d)
            widths.append(arrow_w)
            style.append(('VALIGN', (len(row) - 1, 0), (len(row) - 1, 0), 'MIDDLE'))
        c = len(row)
        row.append([Paragraph('<font color="#c82233">%d</font>  %s' % (i + 1, md(title)), styles['CellB']),
                    Paragraph(md(text), styles['Cell'])])
        widths.append(cw)
        style += [('BACKGROUND', (c, 0), (c, 0), BLUE_BG), ('LINEABOVE', (c, 0), (c, 0), 3, color),
                  ('LEFTPADDING', (c, 0), (c, 0), 8), ('RIGHTPADDING', (c, 0), (c, 0), 7),
                  ('TOPPADDING', (c, 0), (c, 0), 7), ('BOTTOMPADDING', (c, 0), (c, 0), 8)]
    t = Table([row], colWidths=widths)
    t.setStyle(TableStyle(style))
    return t


def table(headers, rows, widths, first_bold=False, header_color=BLUE):
    body = [[Paragraph(md(x), styles['CellW']) for x in headers]]
    for r in rows:
        body.append([Paragraph(md(x), styles['CellB'] if (first_bold and i == 0) else styles['Cell'])
                     for i, x in enumerate(r)])
    t = Table(body, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), header_color), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, GRAY_BG]),
                           ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE), ('LEFTPADDING', (0, 0), (-1, -1), 7),
                           ('RIGHTPADDING', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 5),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    return t


def status_table(headers, rows, widths, status_col=1):
    """Tabla con una columna de estado coloreado. Cada fila: (col0, ESTADO, col2...)."""
    body = [[Paragraph(md(x), styles['CellW']) for x in headers]]
    style = [('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
             ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE), ('LEFTPADDING', (0, 0), (-1, -1), 7),
             ('RIGHTPADDING', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 5),
             ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]
    for ri, r in enumerate(rows, 1):
        line = []
        for ci, x in enumerate(r):
            if ci == status_col:
                line.append(Paragraph(md(x[0]), styles['CellWC']))
                style += [('BACKGROUND', (ci, ri), (ci, ri), x[1]), ('LEFTPADDING', (ci, ri), (ci, ri), 3),
                          ('RIGHTPADDING', (ci, ri), (ci, ri), 3)]
            else:
                line.append(Paragraph(md(x), styles['CellB'] if ci == 0 else styles['Cell']))
        body.append(line)
        if ri % 2 == 0:
            style.append(('BACKGROUND', (0, ri), (status_col - 1, ri), GRAY_BG))
            style.append(('BACKGROUND', (status_col + 1, ri), (-1, ri), GRAY_BG))
    t = Table(body, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle(style))
    return t


# ───────────────────────── Capturas anotadas ─────────────────────────
FIG = [0]
ARIAL_BOLD = str(FONTS / 'arialbd.ttf')


def annotate(name, marks, crop=None):
    """Dibuja recuadros y números sobre la captura (copia en carpeta temporal)."""
    im = PILImage.open(ROOT / 'capturas' / name).convert('RGB')
    ov = PILImage.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    font = ImageFont.truetype(ARIAL_BOLD, 19)
    cx0, cy0 = (crop[0], crop[1]) if crop else (0, 0)
    red = (200, 34, 51, 255)
    for i, (x0, y0, x1, y1) in enumerate(marks, 1):
        d.rectangle((x0, y0, x1, y1), outline=red, width=3, fill=(200, 34, 51, 22))
    for i, (x0, y0, x1, y1) in enumerate(marks, 1):
        r = 14
        cx, cy = max(x0, cx0 + r + 3), max(y0, cy0 + r + 3)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=red, outline=(255, 255, 255, 255), width=2)
        d.text((cx, cy), str(i), font=font, fill=(255, 255, 255, 255), anchor='mm')
    im = PILImage.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    if crop:
        im = im.crop(crop)
    out = TMP / ('fig%02d_%s_a.jpg' % (FIG[0], Path(name).stem))  # nombre único por figura
    im.save(out, quality=92)
    return out, im.size


SCALE = 0.0165  # cm por píxel de captura: mantiene el texto legible sin ocupar la página entera


def figure(name, marks, caption, legend, crop=None, w=16.4 * cm, maxh=None, scale=SCALE):
    FIG[0] += 1
    path, (iw, ih) = annotate(name, marks, crop)
    wd = min(w, iw * scale * cm)
    ht = wd * ih / float(iw)
    img = RLImage(str(path), width=wd, height=ht)
    box = Table([[img]], colWidths=[wd + 4])
    box.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 0.6, LINE), ('LEFTPADDING', (0, 0), (-1, -1), 2),
                             ('RIGHTPADDING', (0, 0), (-1, -1), 2), ('TOPPADDING', (0, 0), (-1, -1), 2),
                             ('BOTTOMPADDING', (0, 0), (-1, -1), 2), ('BACKGROUND', (0, 0), (-1, -1), colors.white)]))
    cap = Paragraph('<b>Figura %d.</b> %s' % (FIG[0], md(caption)), styles['Caption'])
    # leyenda numerada en dos columnas
    rows = []
    half = (len(legend) + 1) // 2
    for i in range(half):
        row = []
        for j in (i, i + half):
            if j < len(legend):
                row += [marker(j + 1), Paragraph(md(legend[j]), styles['Cell'])]
            else:
                row += ['', '']
        rows.append(row)
    leg = Table(rows, colWidths=[0.75 * cm, 7.85 * cm, 0.75 * cm, 7.85 * cm])
    leg.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 3),
                             ('BOTTOMPADDING', (0, 0), (-1, -1), 3), ('LEFTPADDING', (0, 0), (-1, -1), 2),
                             ('BACKGROUND', (0, 0), (-1, -1), GRAY_BG), ('LINEBELOW', (0, 0), (-1, -2), 0.25, colors.white)]))
    block = KeepTogether([Table([[box]], colWidths=[W], style=[('ALIGN', (0, 0), (-1, -1), 'CENTER')]), cap, leg,
                          Spacer(1, 9)])
    story.append(block)


def placeholder(text):
    t = Table([[Paragraph(md(text), ParagraphStyle(name='ph', parent=styles['Cell'], alignment=TA_CENTER,
                                                  textColor=MUTED))]], colWidths=[W], rowHeights=[2.4 * cm])
    t.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 1, H('#9aa8b8'), 1, [4, 3]), ('BACKGROUND', (0, 0), (-1, -1), H('#f8fafc')),
                           ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (-1, -1), 20),
                           ('RIGHTPADDING', (0, 0), (-1, -1), 20)]))
    story.append(t)
    story.append(Spacer(1, 9))


def fn_header(num, title, purpose, status):
    col = STATUS[status]
    t = Table([[Paragraph(num, styles['FnNum']),
                [Paragraph(md(title), styles['FnTitle']), Paragraph(md(purpose), styles['FnPurpose'])],
                Paragraph(status, styles['CellWC'])]], colWidths=[1.9 * cm, 11.7 * cm, 3.8 * cm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), NAVY), ('BACKGROUND', (1, 0), (1, 0), BLUE_BG),
                           ('BACKGROUND', (2, 0), (2, 0), col), ('VALIGN', (0, 0), (0, 0), 'MIDDLE'),
                           ('VALIGN', (1, 0), (1, 0), 'MIDDLE'), ('VALIGN', (2, 0), (2, 0), 'MIDDLE'),
                           ('LEFTPADDING', (1, 0), (1, 0), 11), ('TOPPADDING', (0, 0), (-1, -1), 9),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 9), ('LINEBELOW', (0, 0), (-1, -1), 2.2, RED2)]))
    t.keepWithNext = 1
    story.append(CondPageBreak(9 * cm))  # evita cabeceras huérfanas al pie de página
    story.append(TocMark(1, num + ' ' + title))
    story.append(Spacer(1, 6))
    story.append(t)
    story.append(Spacer(1, 8))


def br():
    story.append(PageBreak())


# ───────────────────────── Portada, cabecera y pie ─────────────────────────
PW, PH = A4
SECTIONS = {}


def draw_cover(c):
    c.setFillColor(NAVY)
    c.rect(0, PH - 13.5 * cm, PW, 13.5 * cm, stroke=0, fill=1)
    c.setFillColor(RED2)
    c.rect(0, PH - 13.5 * cm - 0.28 * cm, PW, 0.28 * cm, stroke=0, fill=1)
    c.setFillColor(H('#9fb6d3'))
    c.setFont('Arial-Bold', 10)
    c.drawString(2.2 * cm, PH - 2.6 * cm, 'INABIF   |   USPNNA')
    c.setFillColor(colors.white)
    c.setFont('Arial-Bold', 28)
    y = PH - 5.4 * cm
    for line in ('Informe funcional de', 'actividades, implementación', 'y resultados de SIGREC'):
        c.drawString(2.2 * cm, y, line)
        y -= 1.25 * cm
    c.setFillColor(H('#dbe6f3'))
    c.setFont('Arial', 13)
    c.drawString(2.2 * cm, y - 0.5 * cm, 'Sistema Integrado de Gestión de Recursos de Centros')
    c.setFillColor(H('#9fb6d3'))
    c.setFont('Arial', 10.5)
    c.drawString(2.2 * cm, PH - 12.3 * cm, 'Periodo informado: 27 de octubre al 17 de diciembre de 2026')
    # tarjetas de cifras
    data = [('66', 'centros'), ('1.662', 'ambientes'), ('28.899', 'bienes activos'), ('10', 'pantallas')]
    x0, cw, gap, y0 = 2.2 * cm, 3.9 * cm, 0.35 * cm, PH - 18.2 * cm
    for i, (v, lab) in enumerate(data):
        x = x0 + i * (cw + gap)
        c.setFillColor(GRAY_BG)
        c.rect(x, y0, cw, 3.2 * cm, stroke=0, fill=1)
        c.setFillColor([RED2, BLUE, GREEN, AMBER][i])
        c.rect(x, y0 + 3.2 * cm - 0.14 * cm, cw, 0.14 * cm, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.setFont('Arial-Bold', 25)
        c.drawString(x + 0.45 * cm, y0 + 1.55 * cm, v)
        c.setFillColor(MUTED)
        c.setFont('Arial', 10)
        c.drawString(x + 0.45 * cm, y0 + 0.8 * cm, lab)
    c.setFillColor(MUTED)
    c.setFont('Arial', 8)
    c.drawString(2.2 * cm, y0 - 0.55 * cm, 'Cifras visibles en Inicio el 17/12/2026 (entorno consultado).')
    # etiqueta de estado
    c.setFillColor(AMBER_BG)
    c.rect(2.2 * cm, y0 - 2.5 * cm, 9.8 * cm, 0.95 * cm, stroke=0, fill=1)
    c.setFillColor(AMBER)
    c.rect(2.2 * cm, y0 - 2.5 * cm, 0.14 * cm, 0.95 * cm, stroke=0, fill=1)
    c.setFont('Arial-Bold', 9.5)
    c.drawString(2.7 * cm, y0 - 2.12 * cm, 'VERSIÓN PRELIMINAR PARA REVISIÓN: evidencia y cobertura pendientes')
    c.setFillColor(MUTED)
    c.setFont('Arial', 8.4)
    c.drawString(2.2 * cm, 4.2 * cm, 'Corte de observación: 17 de diciembre de 2026. Las cifras y capturas describen el entorno')
    c.drawString(2.2 * cm, 3.75 * cm, 'consultado y no sustituyen una conciliación con los sistemas de origen.')
    c.drawString(2.2 * cm, 3.1 * cm, 'Responsable del servicio: una persona, pendiente de identificación formal en la documentación proporcionada.')


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        current = ''
        for st in self._saved:
            self.__dict__.update(st)
            page = self._pageNumber
            current = SECTIONS.get(page, current)
            if page > 1:
                self.decorate(page, total, current)
            super().showPage()
        super().save()

    def decorate(self, page, total, section):
        self.setFillColor(RED2)
        self.rect(0, PH - 0.35 * cm, PW, 0.35 * cm, stroke=0, fill=1)
        self.setFillColor(NAVY)
        self.rect(0, PH - 0.35 * cm, 5 * cm, 0.35 * cm, stroke=0, fill=1)
        self.setFont('Arial-Bold', 8)
        self.setFillColor(BLUE)
        self.drawString(1.8 * cm, PH - 1.2 * cm, section.upper())
        self.setFont('Arial', 8)
        self.setFillColor(MUTED)
        self.drawRightString(PW - 1.8 * cm, PH - 1.2 * cm, 'INABIF  |  USPNNA')
        self.setStrokeColor(LINE)
        self.setLineWidth(0.5)
        self.line(1.8 * cm, PH - 1.45 * cm, PW - 1.8 * cm, PH - 1.45 * cm)
        self.setStrokeColor(RED2)
        self.setLineWidth(0.8)
        self.line(1.8 * cm, 1.55 * cm, PW - 1.8 * cm, 1.55 * cm)
        self.setFont('Arial', 8)
        self.setFillColor(MUTED)
        self.drawString(1.8 * cm, 1.08 * cm, 'SIGREC | Informe funcional | Corte: 17/12/2026')
        self.drawRightString(PW - 1.8 * cm, 1.08 * cm, 'Página %d de %d' % (page, total))


class InformeDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, pagesize=A4, title='Informe funcional de SIGREC (v2)', author='USPNNA - INABIF', **kw)
        frame = Frame(1.8 * cm, 2.0 * cm, W, PH - 2.0 * cm - 2.0 * cm, id='f', leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id='p', frames=[frame], onPage=self._on_page)])

    def _on_page(self, c, doc):
        if doc.page == 1:
            draw_cover(c)

    def beforeDocument(self):
        SECTIONS.clear()

    def afterFlowable(self, f):
        if isinstance(f, TocMark):
            self.notify('TOCEntry', (f.level, f.text, self.page))
            if f.level == 0:
                SECTIONS.setdefault(self.page, f.text)


# ═══════════════════════════ CONTENIDO ═══════════════════════════
FIG_MENU = [(0, 5, 295, 240), (300, 5, 1060, 52), (880, 82, 1060, 106), (515, 252, 855, 276)]

# Portada: se dibuja en la plantilla; la primera página del flujo queda en blanco bajo ella
story.append(Spacer(1, 1))
br()

# ---- Contenido y guía de lectura
story.append(Paragraph('Contenido', ParagraphStyle(name='ctit', parent=styles['H2'], fontSize=18, leading=22, spaceAfter=8)))
toc = TableOfContents()
toc.levelStyles = [styles['Toc0'], styles['Toc1']]
toc.dotsMinLevel = 0
story.append(toc)
story.append(Spacer(1, 12))
h2('Cómo leer este informe')
legend_rows = [
    [icon('check', GREEN), P('**Beneficio.** Qué gana la persona que usa la función.', 'Cell'),
     icon('star', BLUE), P('**Hallazgo clave.** Dato o idea que conviene retener.', 'Cell')],
    [icon('warn', AMBER), P('**Atención o límite.** Lo que la función no hace o no se pudo comprobar.', 'Cell'),
     icon('arrow', SLATE), P('**Cómo se usa.** Pasos o secuencia de trabajo.', 'Cell')],
]
lt = Table(legend_rows, colWidths=[0.9 * cm, 7.8 * cm, 0.9 * cm, 7.8 * cm])
lt.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 5),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 5), ('BACKGROUND', (0, 0), (-1, -1), GRAY_BG),
                        ('LINEBELOW', (0, 0), (-1, 0), 0.4, colors.white)]))
story.append(lt)
story.append(Spacer(1, 8))
st_rows = [[Paragraph(s, styles['CellWC']), P(d, 'Cell')] for s, d in (
    ('OBSERVADA', 'Se vio funcionando en la consulta del 17/12/2026.'),
    ('PARCIAL', 'Se vio la pantalla, pero sin datos disponibles o sin guardar cambios.'),
    ('SOLO DOCUMENTADA', 'No apareció en el perfil observado; se describe según la documentación del proyecto.'))]
stt = Table(st_rows, colWidths=[3.6 * cm, W - 3.6 * cm])
stt.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), GREEN), ('BACKGROUND', (0, 1), (0, 1), AMBER),
                         ('BACKGROUND', (0, 2), (0, 2), SLATE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                         ('LINEBELOW', (0, 0), (-1, -2), 1.5, colors.white), ('TOPPADDING', (0, 0), (-1, -1), 5),
                         ('BOTTOMPADDING', (0, 0), (-1, -1), 5), ('LEFTPADDING', (1, 0), (1, -1), 10)]))
story.append(stt)
br()

# ---- 1. Resumen ejecutivo
h1('1. Resumen ejecutivo')
put(P('SIGREC reúne en un solo lugar la información de los centros de atención de la USPNNA: **dónde están sus recursos, en qué condición se encuentran y qué situaciones requieren atención.**', 'Lead'), gap=4)
put(kpis([
    ('66', 'Centros', 'Indicador de Inicio, ámbito «Todos los CAR».', RED2),
    ('1.662', 'Ambientes', 'En 67 módulos, misma consulta de Inicio.', BLUE),
    ('28.899', 'Bienes activos', 'Denominador de Inicio; no equivale al total migrado comprobado.', GREEN),
    ('10', 'Pantallas', 'Del catálogo del proyecto; el perfil observado no mostró 2 en el menú.', AMBER),
]), gap=10)
h3('Hallazgos clave')
put(callout('key', 'De prototipo a aplicación integrada',
            'Pasó de un prototipo con datos de demostración a una aplicación integrada con la intranet y una fuente de datos institucional.'),
    callout('key', 'Una jerarquía clara',
            '**Centro › Módulo › Ambiente › Bien**: permite ir de la vista general a un bien concreto sin perder el contexto.'),
    callout('key', 'Funciones observadas en la instancia',
            'Inicio, Gestión de centros, Incidencias, Servicios, Movilidad y Manual se vieron en funcionamiento el 17/12/2026.'), gap=5)
h3('Qué gana el lector')
put(callout('benefit', 'Beneficios concretos', [
    'Localiza un recurso y su ubicación en pocos pasos.',
    'Reúne necesidades, incidencias y servicios en el contexto de cada centro.',
    'Prioriza la atención con los indicadores de Inicio.',
    'Encuentra ayuda y manual dentro de la propia aplicación.']), gap=10)
put(callout('warn', 'Alcance y límites de las cifras',
            'Las cifras son del entorno de desarrollo consultado el 17/12/2026. **No constituyen un conteo auditado de la migración desde SIGA** ni una medida de cobertura institucional. Los formularios se consultaron sin guardar cambios. Detalle en el Anexo A.'), gap=6)
story.append(P('El informe combina observación directa, documentación funcional y antecedentes de validación.', 'Small'))
br()

# ---- 2. Contexto
h1('2. Contexto, objetivo y alcance')
put(cards([
    ('El problema', ['Datos dispersos: inmueble, ambientes, equipos, incidencias, necesidades, servicios y movilidad.',
                     'Cuesta seguir el contexto completo de una necesidad y relacionarla con el recurso afectado.']),
    ('La solución', ['Presentar la información de forma organizada.', 'Consultar y actualizar desde el contexto de cada centro.',
                     'Pasar del centro al ambiente y al bien conservando referencias.']),
    ('Quiénes la usan', ['Responsables de la unidad.', 'Personal de los centros.', 'Otros usuarios habilitados por la intranet.',
                         'El menú depende del perfil institucional.']),
]), gap=10)
put(callout('key', 'Perfil observado el 17/12/2026',
            'El menú mostró **Inicio, Gestión de centros, Incidencias, Servicios, Movilidad y Manual**. Necesidades e Inventario figuran en el catálogo del proyecto, pero no aparecieron en ese perfil.'),
    callout('warn', 'Lo que SIGREC no hace',
            ['Una necesidad registrada **no es una compra aprobada**.',
             'Anotar un pago de servicio **no ejecuta una transferencia** ni confirma el restablecimiento del suministro.']), gap=8)
h2('Alcance y límites de la revisión')
story += bullets([
    'El periodo de servicio empieza el **27/10/2026**, según lo indicado para este informe.',
    'Hay reuniones desde el 30/10 e historial de cambios hasta el 24/11; existen especificaciones y evidencias posteriores.',
    'No se proporcionó orden de servicio, fecha de cierre contractual ni identificación formal del responsable.',
    'Se revisó una instancia ya iniciada y se abrieron formularios **sin presentar ni guardar** información.',
    'No se ejecutaron pruebas, compilaciones ni servidores, ni se hicieron consultas directas a la base de datos.'])
br()

# ---- 3. Actividades
h1('3. Actividades y evolución del trabajo')
hitos = [('30 oct', 'Prototipo inicial y reuniones de levantamiento con responsables.'),
         ('1–4 nov', 'Formularios y edición de centros, bienes, servicios y vehículos; incidentes, bajas y reposiciones; navegación contextual, fotografías y dictado.'),
         ('9–11 nov', 'Inventario de planificación, controles preventivos, jerarquía de módulos, infraestructura y manual integrado.'),
         ('19–24 nov', 'Diseño de datos, integración con la aplicación, acceso por intranet, indicadores, unidades orgánicas y filtros.'),
         ('16 dic', 'Documentos sobre tiempos de carga y matriz histórica de validación en desarrollo.'),
         ('17 dic', 'Observación de la instancia y capturas para este informe, sin modificar información.')]
n = len(hitos)
cw = W / n
head = [Paragraph(d, styles['CellWC']) for d, _ in hitos]
body = [Paragraph(md(t), styles['Tl']) for _, t in hitos]
tl = Table([head, body], colWidths=[cw] * n)
tl_style = [('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, 0), 6), ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('BACKGROUND', (0, 1), (-1, 1), GRAY_BG), ('TOPPADDING', (0, 1), (-1, 1), 7), ('BOTTOMPADDING', (0, 1), (-1, 1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 5)]
for i in range(n):
    tl_style += [('BACKGROUND', (i, 0), (i, 0), [NAVY, BLUE, BLUE, BLUE, SLATE, RED2][i]),
                 ('LINEAFTER', (i, 0), (i, -1), 1.5, colors.white)]
tl.setStyle(TableStyle(tl_style))
put(tl, gap=8)
put(callout('warn', 'Cómo leer la cronología',
            'Describe lo que consta en los materiales disponibles. No fija fechas para actividades sin evidencia, no implica que todas las funciones se verificaron de nuevo en la versión desplegada y **no permite atribuir cada cambio a una persona** sin contrastarlo con los documentos del servicio.'), gap=10)
put(cards([
    ('Levantamiento y validación', ['Reuniones y cuestionario para revisar campos, catálogos y criterios con las direcciones de centros.',
                                    'Temas: infraestructura, reposiciones, servicios, vehículos y controles preventivos.',
                                    'Las preguntas **no son decisiones aprobadas**.']),
    ('Diseño de la información', ['Modelo que relaciona centro, módulo, ambiente y bien.',
                                  'Catálogos, mantenimiento, servicios y movilidad.',
                                  'Da contexto a cada ficha y enlaza los hechos con los recursos.']),
    ('Integración y mejoras', ['Acceso desde la intranet y consulta de datos por pantalla.',
                               'Mejoras para agilizar Inicio, Gestión de centros e Incidencias con más volumen de datos.',
                               'Las mediciones son de desarrollo, **no una garantía de producción**.']),
]), gap=6)
br()

# ---- 4. Organización y navegación
h1('4. Organización y navegación')
put(P('La aplicación se abre desde la **intranet institucional**. El menú y las pantallas disponibles dependen del perfil asignado.', 'Lead'), gap=2)
h3('Pantalla de inicio: lo primero que se ve')
figure('02-inicio.jpg', FIG_MENU, 'Vista de Inicio observada el 17/12/2026 (parte superior).',
       ['**Menú lateral**: pantallas disponibles según el perfil.',
        '**Cabecera**: identidad del usuario, búsqueda y avisos.',
        '**Ayuda de la pantalla**: lleva al manual.',
        '**Ámbito de la consulta**: Todos los CAR, año de revisión 2027.'], crop=(0, 0, 1089, 300))
h3('Filtros de cabecera')
figure('10-centro-ficha.jpg', [(16, 163, 1088, 203), (16, 211, 465, 251), (476, 211, 926, 251), (938, 211, 1088, 251)],
       'Filtros que aparecen en las pantallas que los requieren.',
       ['**Tipo de entidad y entidad**: fijas (Pública · INABIF).', '**Línea de intervención**: unidad orgánica de la consulta.',
        '**Centro de Acogida Residencial**: buscador por centro.', '**Año**: acota la consulta por periodo.'],
       crop=(0, 150, 1104, 262))
h3('Cómo recorrer la información')
put(steps([('Elegir el punto de partida', 'Un indicador de Inicio o el explorador de centros.'),
           ('Abrir una ficha', 'Centro, módulo, ambiente o bien, con su contexto visible.'),
           ('Seguir a lo relacionado', 'Incidencias, fotografías, antecedentes y otras pantallas.')]), gap=8)
put(callout('warn', 'Lectura de los indicadores',
            'Una cifra de **cero** no demuestra por sí sola que una necesidad o un riesgo no exista: depende de los datos disponibles, del ámbito y de las reglas de la pantalla. Las situaciones sin información deben completarse o evaluarse antes de sacar conclusiones.'), gap=4)
br()

# ---- 5. Desarrollo funcional
h1('5. Desarrollo funcional')

# 5.1 Inicio
fn_header('5.1', 'Inicio y situación por centro', 'Vista de conjunto de centros, bienes, necesidades, controles y movilidad.', 'OBSERVADA')
put(callout('benefit', 'Beneficio', 'Permite identificar asuntos que requieren revisión y acceder a su contexto.'), gap=5)
story += bullets(['Cuando la pantalla ofrece un enlace, se pasa del indicador al detalle que lo sustenta.',
                  '«Atención requerida» agrupa avisos por momento y admite filtros.',
                  '«Situación por centro» reúne infraestructura, novedades, bienes, controles, vehículos y servicios.'])
story.append(Spacer(1, 4))
figure('02-inicio.jpg', [(332, 310, 677, 458), (694, 310, 1037, 458), (332, 475, 677, 622), (694, 475, 1037, 622),
                         (332, 638, 677, 786), (694, 638, 1037, 786)],
       'Indicadores de Inicio en la consulta del 17/12/2026.',
       ['**66 centros**, con 67 módulos y 1.662 ambientes registrados.',
        '**Necesidades pendientes 2027**: 0 (1 atendida).',
        '**Importe estimado conocido**: S/ 0; todas las necesidades tienen precio.',
        '**Controles vencidos**: 0 (0 por vencer, 0 extintores faltantes).',
        '**Bienes en mal estado**: 6.459 de 28.899.',
        '**Bienes verificados físicamente**: 1 de 28.899 (0 % de los registros activos).'],
       crop=(295, 285, 1075, 800), maxh=11.2 * cm)
put(callout('warn', 'Cómo interpretarlo',
            'Un cero no equivale a «sin riesgo», y la ausencia de avisos no sustituye la revisión de información aún no registrada.'), gap=4)

# 5.2 Gestión de centros
fn_header('5.2', 'Gestión de centros: explorador y fichas', 'Explorador de toda la jerarquía, con ficha y acciones en cada nivel.', 'OBSERVADA')
put(callout('benefit', 'Beneficio', 'Reúne ubicación y antecedentes para localizar recursos con mayor claridad.'), gap=5)
story += bullets(['El panel izquierdo despliega centros, módulos, ambientes y bienes; el derecho muestra la ficha del elemento elegido.',
                  'El filtro de situación permite consultar bienes **activos y dados de baja**.',
                  'Registrar un módulo o ambiente exige completar el formulario y confirmar; en esta revisión solo se documentó la consulta.'])
h3('Ficha del centro')
figure('10-centro-ficha.jpg', [(16, 163, 1088, 251), (17, 268, 376, 856), (405, 280, 690, 320), (405, 329, 953, 362),
                               (389, 375, 1087, 408), (405, 421, 1056, 705)],
       'Ficha del centro CAR HOGAR SAN ANTONIO y explorador de recursos.',
       ['**Filtros de cabecera** de la consulta.', '**Explorador**: centros con su condición de inmueble.',
        '**Cabecera de la ficha**: nombre, código 116 y condición «Propio».',
        '**Acciones**: actualizar ficha, registrar módulo o incidente.',
        '**Pestañas**: ficha, incidencias, fotografías, seguridad y mantenimiento, módulos y ambientes.',
        '**Datos del inmueble**: dirección, condición, estado general y campos por completar.'], scale=0.0145)
put(callout('key', 'Caso observado',
            'Centro 116: inmueble propio y estado general «no constatable». El sistema indica que **aún no se evaluó ningún elemento de infraestructura**: la ficha existe, pero su evaluación no está completa.'),
    callout('warn', 'Campos sin informar',
            'Los campos «No informada» o «Información pendiente» conservan esa condición y no deben leerse como inexistencia de riesgo.'), gap=6)

h3('Módulos y ambientes')
story += bullets(['El **módulo** agrupa espacios del centro (nombre, tipo, ubicación, condición).',
                  'Los **ambientes** son los espacios donde se ubican bienes o se identifican situaciones de infraestructura.'])
figure('11-centro-modulos.jpg', [(837, 378, 1030, 408), (406, 438, 1056, 560), (958, 505, 1046, 531), (428, 572, 1056, 850)],
       'Relación del centro con el MÓDULO 1 y sus ambientes.',
       ['**Pestaña** «Módulos (1) · Ambientes (30)».', '**Módulo de uso común** compartido por todas las casas del centro.',
        '**+ Ambiente**: acción para agregar un ambiente al módulo.',
        '**Ambientes** con su código y la cantidad de bienes registrados.'],
       crop=(388, 265, 1090, 860), maxh=11.6 * cm)
put(callout('warn', 'Cómo leer los contadores',
            'Indican registros relacionados con cada ambiente y dependen del filtro y de la carga de información de la consulta.'), gap=6)
h3('Ficha del ambiente y sus recursos')
figure('16-ambiente-ficha.jpg', [(405, 280, 955, 320), (405, 329, 860, 362), (389, 375, 1087, 408), (405, 421, 1056, 500),
                                 (405, 718, 1056, 820)],
       'Ficha del ambiente DIRECCIÓN: ubicación, condición y datos de infraestructura.',
       ['**Ruta**: centro › módulo › ambiente, con condición «Bueno».', '**Acciones**: registrar bien o incidente.',
        '**Pestañas** con contadores (21 bienes, 0 componentes).', '**Ubicación, condición y último pintado** (por informar).',
        '**Estado de la infraestructura**: «aún no se evaluó ningún elemento».'],
       crop=(388, 265, 1090, 830), maxh=11.4 * cm)
figure('17-ambiente-recursos.jpg', [(650, 373, 891, 408), (406, 438, 1056, 480), (456, 493, 1056, 715), (898, 500, 1046, 715)],
       'Pestaña Recursos: bienes asociados al ambiente, cada uno con acceso a su ficha.',
       ['**Pestaña Recursos**: 21 bienes · 0 componentes.', '**Encabezado**: se despliega cada bien para ver sus componentes.',
        '**Bienes** con nombre y rótulo; se abre su ficha individual.', '**Condición y estado** de cada bien (Regular, Bueno, Activo).'],
       crop=(388, 265, 1090, 722))
h3('Bienes y componentes')
story += bullets(['La ficha puede mostrar rótulo, código patrimonial, descripción, condición, ubicación, adquisición, valor de referencia y antecedentes.',
                  'Un **componente** es un bien asociado a otro: permite revisar recursos vinculados sin perder su individualidad.'])
figure('13-bien-ficha.jpg', [(405, 352, 860, 417), (405, 426, 842, 450), (405, 458, 926, 492), (389, 507, 790, 533),
                             (405, 553, 925, 568), (406, 602, 1055, 718)],
       'Ficha de la fotocopiadora en DIRECCIÓN, con ubicación, rótulo y código patrimonial.',
       ['**Nombre y ruta de ubicación** del bien.', '**Etiquetas**: tipo (Equipo), condición, estado y verificación.',
        '**Acciones**: actualizar, registrar incidente, más acciones.', '**Pestañas**: ficha, componentes, fotografías y antecedentes.',
        '**Aviso**: para reponer un bien, primero se registra la baja.', '**Rótulo, código patrimonial y vida útil.**'],
       crop=(388, 265, 1090, 740), maxh=10.2 * cm)
put(callout('key', 'Caso observado: fotocopiadora',
            'Rótulo **2024-104343**, código patrimonial **742227260127**, condición regular, activa y con verificación pendiente. La vida útil está «pendiente de definir» y el precio referencial no está informado: **esas ausencias no equivalen a un costo de reposición de cero**.'),
    callout('warn', 'Una acción disponible no es una acción ejecutada',
            'El resultado depende de los datos ingresados, las reglas y la confirmación del usuario.'), gap=6)
h3('Verificación, traslado, baja y reposición')
figure('14-bien-acciones.jpg', [(823, 458, 927, 492), (823, 492, 1057, 520), (823, 523, 1057, 551), (823, 556, 1057, 584),
                                (823, 588, 1057, 616)],
       'Acciones ofrecidas para el bien desde «Más acciones».',
       ['**Más acciones**: menú de operaciones del bien.', '**Informar verificación**: revisión física del bien.',
        '**Trasladar a otro ambiente**: refleja un cambio de ubicación.', '**Dar de baja**: refleja el retiro del bien.',
        '**Anular registro**: deja sin efecto un registro.'],
       crop=(388, 340, 1090, 700), maxh=8.6 * cm)
figure('15-verificacion-formulario.jpg', [(248, 354, 856, 404), (252, 435, 445, 505), (248, 526, 856, 566), (667, 591, 856, 635),
                                          (558, 598, 655, 625)],
       'Formulario de verificación física, abierto sin guardar datos.',
       ['**Fecha** de la verificación (no puede ser posterior a hoy).', '**Resultado**: coincide con lo informado o hay diferencias.',
        '**Observación** opcional.', '**Informar verificación**: confirma el registro.', '**Cancelar**: cierra sin guardar.'],
       crop=(222, 245, 882, 660), maxh=8.6 * cm)
story += bullets(['La verificación documenta una revisión física; **la imagen muestra el formulario abierto, no una verificación guardada.**',
                  'La baja y la reposición siguen el retiro de un bien y su eventual sustitución (ver 5.3).',
                  'Los componentes asociados requieren atención individual según las reglas disponibles.'])
h3('Infraestructura, fotografías y mantenimiento')
story += bullets(['Las fichas agrupan información de infraestructura y controles preventivos.',
                  'Las fotografías complementan la descripción del recurso o de su estado.',
                  'Los antecedentes ayudan a reconstruir las intervenciones informadas.'])
put(callout('warn', 'Registro no es actuación', 'Que el mantenimiento o la fumigación figuren en la interfaz no acredita que se haya realizado una actuación física.'), gap=4)

# 5.3 Incidencias
fn_header('5.3', 'Incidencias, bajas y reposiciones', 'Consulta de los hechos de todos los centros, con su recurso afectado.', 'OBSERVADA')
put(callout('benefit', 'Beneficio', 'Facilita seguir los hechos y los recursos afectados.'), gap=5)
story += bullets(['Filtra por recurso, ambiente, tipo de hecho, necesidad y situación.',
                  'Desde la lista se abre el detalle: ubicación, recursos afectados y antecedentes.'])
figure('03-incidencias.jpg', [(312, 198, 965, 218), (312, 248, 1058, 395), (312, 411, 1058, 765), (412, 530, 482, 735),
                              (890, 530, 1050, 735)],
       'Consulta de hechos. Algunos registros visibles son datos de prueba del entorno de desarrollo.',
       ['**Nota**: las operaciones se realizan desde las fichas de Gestión de centros.', '**Filtros**: ambiente, recurso, hecho, necesidad e inactivos.',
        '**Lista de hechos**: fecha, centro, ubicación y recurso (3 hechos).', '**Tipo de hecho**: Reposición, Baja o Daño.',
        '**Necesidad**: «Atendida» o «Sin necesidad reportada».'],
       crop=(296, 190, 1075, 775), maxh=11.0 * cm)
h3('Cómo se encadenan los hechos')
put(steps([('Incidente', 'Identifica una afectación del recurso.'), ('Baja', 'Refleja el retiro de un bien.'),
           ('Reposición', 'Registra el bien nuevo; exige baja previa.')]), gap=8)
put(callout('warn', 'Tres decisiones distintas',
            'No todo incidente implica una baja ni una reposición. Los registros de prueba visibles (por ejemplo, «baja de prueba») **no son hechos operativos reales**.'), gap=4)

# 5.4 Necesidades
fn_header('5.4', 'Necesidades y presupuesto', 'Consulta de necesidades de bienes e infraestructura, con precios de referencia.', 'SOLO DOCUMENTADA')
put(callout('benefit', 'Beneficio', 'Ayuda a preparar información para la planificación.'), gap=5)
story += bullets(['Clasifica y valora las necesidades y da acceso a un catálogo de precios de referencia.',
                  'Permite reconocer qué casos requieren mayor evaluación.',
                  'El simulador explora un monto disponible, pero **no aprueba adquisiciones ni compromete presupuesto**.'])
put(callout('warn', 'Sin precio no es gratuito', 'Cuando falta el precio de referencia, la necesidad se trata como **no valorada**, no como gratuita.'), gap=6)
placeholder('**Captura no disponible.** Esta pantalla no figuró en el menú del perfil consultado. La descripción se basa en la matriz funcional del proyecto y en una validación histórica con un perfil simulado.')

# 5.5 Inventario
fn_header('5.5', 'Inventario para planificación', 'Consulta de bienes por ámbito, tipo, condición y situación.', 'SOLO DOCUMENTADA')
put(callout('benefit', 'Beneficio', 'Facilita consultar y revisar el estado de los bienes.'), gap=5)
story += bullets(['Permite revisar fichas y apoyar recorridos de verificación física.',
                  'Las vistas de equipos y de bienes en mal estado ayudan a identificar grupos que necesitan atención.',
                  'La verificación puede incluir lectura de rótulos o ingreso manual cuando esté disponible.'])
put(callout('warn', 'Funcionamiento no comprobado',
            'La pantalla completa no estaba en el menú del perfil consultado. El formulario individual de verificación se muestra en la sección 5.2.'), gap=6)
placeholder('**Captura no disponible.** Se necesita un perfil autorizado para obtener una captura actual de Inventario.')

# 5.6 Servicios
fn_header('5.6', 'Servicios básicos y pagos', 'Períodos y estados de pago de los servicios de cada centro.', 'PARCIAL')
put(callout('benefit', 'Beneficio', 'Reúne los periodos y estados comunicados por centro.'), gap=5)
story += bullets(['Agrupa los servicios por centro con estados: pagado, pendiente, sin información y por venir.',
                  'La ficha puede reunir proveedor, datos de suministro, contrato, periodicidad y observaciones.'])
figure('04-servicios.jpg', [(885, 263, 1058, 297), (312, 312, 830, 330), (312, 408, 1058, 565), (312, 582, 1058, 686)],
       'Calendario de servicios sin centro seleccionado.',
       ['**Registrar servicio**: abre el formulario de alta.', '**Aviso**: seleccione un centro para ver servicios y calendario.',
        '**Períodos de pago 2026**: estados Pagado, Pendiente, Sin información y Por venir.', '**Atención pendiente**: problemas informados.'],
       crop=(296, 60, 1075, 700), maxh=10.8 * cm)
put(callout('warn', 'Interpretación',
            ['«Sin información» **no es lo mismo que «pendiente»**.', 'Informar un pago es una **anotación de control**, no una transacción bancaria.',
             'Informar una interrupción o su restablecimiento registra el estado comunicado.']), gap=4)

# 5.7 Vehículos
fn_header('5.7', 'Vehículos', 'Parque registrado por centro, su estado operativo y su mantenimiento.', 'PARCIAL')
put(callout('benefit', 'Beneficio', 'Concentra datos del parque vehicular y su atención.'), gap=5)
story += bullets(['Muestra estado operativo, combustible, chofer relacionado, mantenimiento y rendimiento de referencia.',
                  'Un resumen distingue vehículos operativos de los que requieren atención.'])
figure('05-vehiculos.jpg', [(876, 263, 1056, 296), (332, 332, 1034, 642), (324, 692, 1042, 730), (312, 760, 1056, 820)],
       'Vista de vehículos en el ámbito consultado, sin vehículos vigentes visibles.',
       ['**Registrar vehículo**: abre el formulario.', '**Resumen**: operativos, que requieren atención y presupuesto estimado.',
        '**Estado operativo**: filtro de la lista.', '**Movilidad por centro**: 0 vehículos en el ámbito.'],
       crop=(296, 250, 1075, 830), maxh=9.6 * cm)
figure('06-vehiculo-formulario.jpg', [(281, 295, 537, 335), (553, 295, 809, 335), (281, 371, 537, 411), (281, 447, 537, 487),
                                      (642, 634, 809, 678)],
       'Formulario de vehículo abierto para revisión y cancelado sin registrar información.',
       ['**Centro** al que pertenece el vehículo.', '**Tipo** (por ejemplo, camioneta o minivan).', '**Placa** (obligatoria).',
        '**Combustible** (obligatorio) y rendimiento de referencia opcional.', '**Registrar vehículo**: confirma el alta.'],
       crop=(255, 205, 835, 700), maxh=8.8 * cm)
put(callout('warn', 'Qué significan los ceros',
            'Cero vehículos vigentes describe el entorno observado, **no la existencia física del parque institucional**. Abrir el formulario no crea un vehículo (se canceló sin guardar). El rendimiento es una referencia.'), gap=4)

# 5.8 Itinerarios
fn_header('5.8', 'Itinerarios', 'Recorridos de vehículos: lo planificado frente a lo ejecutado.', 'PARCIAL')
put(callout('benefit', 'Beneficio', 'Relaciona la planificación de recorridos con su ejecución.'), gap=5)
story += bullets(['Selección de vehículo, destino, fecha, puntos en mapa y distancia, con opciones manuales según disponibilidad.',
                  'Permite vincular el recorrido con la información de combustible.'])
figure('07-itinerarios.jpg', [(591, 263, 866, 297), (873, 263, 1058, 297), (312, 313, 1058, 398)],
       'Pantalla de itinerarios: el registro aparece deshabilitado porque no hay vehículos en el ámbito.',
       ['**Accesos** a Vehículos y a Combustible.', '**Registrar itinerario**: deshabilitado sin vehículos.',
        '**Movilidad**: «sin vehículos en el ámbito del perfil».'],
       crop=(296, 60, 1075, 420), maxh=6.0 * cm)
put(callout('warn', 'Sin demostración actual',
            'Al no haber vehículos no se dispone de una demostración actual del mapa ni de un recorrido completado. Una validación histórica del prototipo informó un recorrido de ejemplo; **ese antecedente no prueba la operación actual**.'), gap=6)

# 5.9 Combustible
fn_header('5.9', 'Combustible', 'Cargas y consumos por vehículo, relacionados con los itinerarios.', 'PARCIAL')
put(callout('benefit', 'Beneficio', 'Ayuda a relacionar movimientos de combustible y recorridos.'), gap=5)
story += bullets(['Una **carga** y un **consumo** son hechos diferentes.',
                  'Comparar con el rendimiento de referencia requiere datos suficientes y no es una medición oficial por sí sola.'])
figure('08-combustible.jpg', [(716, 263, 848, 297), (856, 263, 1058, 297), (312, 313, 1058, 398)],
       'Pantalla de combustible sin vehículos disponibles en el ámbito observado.',
       ['**Itinerarios**: acceso a la pantalla relacionada.', '**Informar combustible**: registro de cargas.',
        '**Movilidad**: sin vehículos en el ámbito.'],
       crop=(296, 60, 1075, 420), maxh=6.0 * cm)
put(callout('warn', 'Campos descritos según la documentación',
            'No se pudo abrir el registro porque no había vehículos; los campos y acciones proceden de la documentación funcional, no de un registro completado en esta revisión.'), gap=4)

# 5.10 Manual
fn_header('5.10', 'Manual de usuario', 'Ayuda en video integrada en la propia aplicación.', 'OBSERVADA')
put(callout('benefit', 'Beneficio', 'Ofrece orientación desde la propia aplicación, sin abandonar el contexto de trabajo.'), gap=5)
figure('09-manual.jpg', [(312, 217, 647, 850), (320, 272, 624, 312), (671, 285, 1058, 503), (671, 519, 1058, 552),
                         (686, 570, 970, 640)],
       'Manual integrado con 14 capítulos de la versión disponible en la instancia.',
       ['**Índice de capítulos** con su duración.', '**Buscador** de funciones.', '**Reproductor** del video del capítulo.',
        '**Anterior / Siguiente** para recorrer los capítulos.', '**Copiar enlace, descargar capítulo e ir a la pantalla.**'],
       crop=(296, 140, 1075, 860), maxh=10.6 * cm)
put(callout('warn', 'Actualización pendiente',
            'La instancia muestra **14 capítulos de la versión anterior**. La documentación posterior plantea reorganizar el manual en diez videos por pantalla; esa actualización figura pendiente y no debe presentarse como disponible.'), gap=4)
br()

# ---- 6. Datos incorporados y caso de un centro
h1('6. Datos incorporados y caso de un centro')
h2('6.1 Información observada y procedencia')
cmp_t = Table([[Paragraph('Observación anterior (documentación de optimización)', styles['CellW']),
                Paragraph('Consulta actual de Inicio (17/12/2026)', styles['CellW'])],
               [[Paragraph('**Más de 66** centros'.replace('**', ''), styles['CellB']), Paragraph('1.661 ambientes', styles['CellB']),
                 Paragraph('28.898 bienes', styles['CellB'])],
                [Paragraph('66 centros', styles['CellB']), Paragraph('67 módulos · 1.662 ambientes', styles['CellB']),
                 Paragraph('28.899 bienes activos', styles['CellB'])]]],
              colWidths=[W / 2.0, W / 2.0])
cmp_t.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), SLATE), ('BACKGROUND', (1, 0), (1, 0), BLUE),
                           ('BACKGROUND', (0, 1), (-1, 1), GRAY_BG), ('LINEAFTER', (0, 0), (0, -1), 2, colors.white),
                           ('LEFTPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 6),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 7), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
put(cmp_t, gap=6)
put(callout('warn', 'Las diferencias no se pueden explicar con las fuentes disponibles',
            'Pueden obedecer a fechas, filtros, cambios o criterios de conteo distintos.'),
    callout('warn', 'La migración desde SIGA no está certificada',
            'El sistema permite verificar que existen fichas, relaciones, rótulos y códigos patrimoniales, pero esta revisión **no contó con el archivo o consulta de origen SIGA, bitácora de importación ni acta de conciliación**. No es posible certificar cuántos registros proceden de SIGA, sus transformaciones, coincidencias ni diferencias.'), gap=6)
put(callout('how', 'Para completar la conciliación (recomendado, no ejecutado)', [
    'Comparar, con la misma fecha de corte, los identificadores de origen y destino.',
    'Revisar duplicados y registros sin relación.',
    'Contrastar cantidades por centro y ambiente.',
    'Documentar las diferencias justificadas.']), gap=6)

h2('6.2 Caso: CAR HOGAR SAN ANTONIO')
story.append(P('Relaciones y cifras verificadas en la aplicación el 17/12/2026. Sirven para orientar el cotejo con la fuente institucional.', 'Body'))
# diagrama Centro → Módulo → Ambiente → Bien
d = Drawing(493, 118)
nodes = [(0, 'CENTRO', 'San Antonio', '116', '1 módulo · 30 ambientes', NAVY),
         (125, 'MÓDULO', 'Módulo 1', '116-M1', 'Uso común', BLUE),
         (250, 'AMBIENTE', 'Dirección', '116-M1-001', '21 bienes', H('#2b6b8f')),
         (375, 'BIEN', 'Fotocopiadora', '2024-104343', 'Condición regular', GREEN)]
for x, lvl, name, code, extra, col in nodes:
    d.add(Rect(x, 14, 114, 96, rx=5, ry=5, fillColor=colors.white, strokeColor=col, strokeWidth=1.2))
    d.add(Rect(x, 88, 114, 22, rx=5, ry=5, fillColor=col, strokeColor=col))
    d.add(Rect(x, 88, 114, 8, fillColor=col, strokeColor=col))
    d.add(String(x + 8, 94, lvl, fontName='Arial-Bold', fontSize=8.5, fillColor=colors.white))
    d.add(String(x + 8, 70, name, fontName='Arial-Bold', fontSize=9.5, fillColor=NAVY))
    d.add(String(x + 8, 54, code, fontName='Arial', fontSize=8.4, fillColor=INK))
    d.add(String(x + 8, 36, extra, fontName='Arial', fontSize=7.6, fillColor=MUTED))
for x in (114, 239, 364):
    d.add(Line(x + 1, 60, x + 9, 60, strokeColor=RED2, strokeWidth=1.8))
    d.add(Polygon([x + 12, 60, x + 7, 63.5, x + 7, 56.5], fillColor=RED2, strokeColor=RED2))
story.append(d)
story.append(P('Relación observada en SIGREC. La procedencia desde SIGA no se verificó.', 'Small'))
story.append(KeepTogether([table(['Nivel', 'Identificación observada', 'Relación o cantidad'], [
    ['Centro', 'CAR HOGAR SAN ANTONIO · 116', '1 módulo y 30 ambientes en su ficha.'],
    ['Módulo', 'MÓDULO 1 · 116-M1', 'Módulo de uso común con 30 ambientes.'],
    ['Ambiente', 'DIRECCIÓN · 116-M1-001', '21 registros de bienes y 0 componentes.'],
    ['Ambiente', 'ADMINISTRACIÓN · 116-M1-002', '34 registros de bienes.'],
    ['Ambiente', 'COMEDOR · 116-M1-004', '16 registros de bienes.'],
    ['Bien', 'FOTOCOPIADORA EN GENERAL · 2024-104343', 'Código patrimonial 742227260127; condición regular.'],
    ['Bien', 'IMPRESORA LASER · 2024-104351', 'Ejemplo visible dentro de DIRECCIÓN.'],
    ['Bien', 'ESCRITORIO DE MADERA · 2024-104350', 'Ejemplo visible dentro de DIRECCIÓN.']],
    [2.5 * cm, 7.4 * cm, 7.5 * cm], first_bold=True), Spacer(1, 8)]))
put(callout('warn', 'No sumar sin comparar criterios',
            'Inicio muestra **723 bienes activos** para este centro. El conteo de registros por ambiente y el indicador de bienes activos no deben sumarse ni compararse sin confirmar que usan el mismo criterio.'),
    callout('how', 'Cómo contrastar este caso con SIGA',
            'Buscar el centro y el código patrimonial **742227260127**, verificar denominación y ubicación en la fuente y registrar diferencias de codificación o traslado. Sin esa consulta no se afirma que los identificadores coincidan con los del sistema de origen.'), gap=6)
figure('12-centro-bienes.jpg', [(416, 502, 1056, 560), (438, 583, 1056, 640), (450, 650, 1056, 850)],
       'Exploración del módulo, sus ambientes y bienes asociados (CAR HOGAR SAN ANTONIO).',
       ['**Módulo 1 · 116-M1**: 30 ambientes.', '**Ambiente DIRECCIÓN · 116-M1-001**: 21 bienes, 0 componentes.',
        '**Bienes del ambiente**: fotocopiadora, horno microondas, silla, etc.'],
       crop=(388, 265, 1090, 860), maxh=11.6 * cm)

h2('6.3 Incorporación desde SIGA: qué documentan los guiones')
put(callout('warn', 'Documentado, no certificado',
            'Se localizaron los guiones de incorporación de centros, módulos, ambientes, tipos de bienes y bienes. Describen la preparación y las reglas de carga; su existencia **no demuestra que se ejecutaron ni que los resultados se conciliaron**.'), gap=8)
etapas = [('1', 'Centros', 'Unidades orgánicas y registro de centros SIGREC.'),
          ('2', 'Módulos', 'Un MÓDULO 1 de uso común por centro activo.'),
          ('3', 'Ambientes', 'Ubicaciones físicas de SIGA, mediante un mapeo de centros.'),
          ('4', 'Tipos de bienes', 'Catálogo de tipos para clasificar los bienes.'),
          ('5', 'Bienes', 'Patrimonio activo de SIGA en su ambiente.')]
ew = (W - 0.3 * cm * 4) / 5
row_h, row_b, es = [], [], [('VALIGN', (0, 0), (-1, -1), 'TOP')]
widths = []
for i, (num, t, desc) in enumerate(etapas):
    if i:
        row_h.append('')
        row_b.append('')
        widths.append(0.3 * cm)
    c = len(row_h)
    row_h.append(Paragraph('%s  %s' % (num, t), styles['CellW']))
    row_b.append(Paragraph(md(desc), styles['Cell']))
    widths.append(ew)
    es += [('BACKGROUND', (c, 0), (c, 0), [NAVY, BLUE, BLUE, SLATE, GREEN][i]), ('BACKGROUND', (c, 1), (c, 1), GRAY_BG),
           ('LEFTPADDING', (c, 0), (c, 1), 7), ('RIGHTPADDING', (c, 0), (c, 1), 6), ('TOPPADDING', (c, 0), (c, 0), 6),
           ('BOTTOMPADDING', (c, 0), (c, 0), 6), ('TOPPADDING', (c, 1), (c, 1), 7), ('BOTTOMPADDING', (c, 1), (c, 1), 9)]
et = Table([row_h, row_b], colWidths=widths)
et.setStyle(TableStyle(es))
put(et, gap=8)
h3('Alcance previsto y excepciones')
story += bullets(['El guion de ambientes documenta **58 correspondencias** entre centros de SIGREC y ubicaciones de SIGA, y **ocho centros sin correspondencia** en ese momento; algunos emparejamientos quedaron para revisión.',
                  'El guion de bienes prevé los bienes activos asociados a ambientes comprendidos en el mapeo, y excluye los ubicados solo a nivel de centro, sin ubicación o en ubicaciones no relacionadas.',
                  'La estimación de unos **28.898 bienes** es el volumen esperado en desarrollo; no acredita cuántos se incorporaron.',
                  'Las cifras corresponden al mapeo documentado, no a una conciliación posterior.'])
put(callout('key', '¿Por qué 67 módulos para 66 centros?',
            'La carga inicial prevé un módulo por centro activo. La matriz histórica de pruebas registra además un **módulo sintético de prueba** vigente en el centro 118: es una posible explicación, pero el desglose no se ha conciliado y no puede afirmarse como causa definitiva. La aplicación permite registrar módulos adicionales.'),
    callout('key', 'San Antonio: del origen al destino',
            'Ubicación de origen **485** y ambiente de Dirección con código 001; el mapeo relaciona el identificador interno **537** con la ubicación 485. En la aplicación se ve como centro 116, módulo 116-M1 y ambiente 116-M1-001. Identificador interno y código visible son referencias distintas; aún falta cotejar el registro de SIGA y la ejecución efectiva.'), gap=6)
put(P('El detalle de transformaciones y de controles previstos está en el Anexo A.4.', 'Small'), gap=2)

h2('6.4 Guía de lectura de los procesos')
procesos = [
    ('Ubicar un bien', ['Elegir el centro', 'Abrir el módulo', 'Seleccionar el ambiente', 'Buscar el rótulo'], 'Conocer su ubicación y acceder a su ficha y antecedentes.'),
    ('Revisar infraestructura', ['Abrir la ficha del centro o ambiente', 'Consultar elementos y condición'], 'Reconocer lo evaluado y los datos aún pendientes.'),
    ('Verificar un bien', ['Abrir la ficha', 'Elegir «Informar verificación»', 'Consignar coincidencia o diferencias'], 'Dejar constancia de la revisión cuando se confirme el registro.'),
    ('Atender una incidencia', ['Consultar el hecho', 'Abrir el recurso afectado', 'Informar las acciones que correspondan'], 'Conservar el contexto de la afectación y su seguimiento.'),
    ('Preparar necesidades', ['Filtrar bienes o necesidades', 'Revisar los precios disponibles'], 'Consolidar información para planificar, sin aprobar una compra.'),
    ('Controlar servicios', ['Seleccionar un centro', 'Revisar la ficha y los periodos de cada servicio'], 'Distinguir pagos informados, pendientes y periodos sin información.'),
    ('Gestionar movilidad', ['Revisar vehículos', 'Planificar itinerarios', 'Informar combustible con sustento'], 'Relacionar vehículo, recorrido y consumo cuando existan datos.')]
rows = []
for name, pasos, res in procesos:
    rows.append([Paragraph(name, styles['CellW']),
                 [Paragraph('<font color="#c82233"><b>%d</b></font>  %s' % (i + 1, md(p)), styles['Cell']) for i, p in enumerate(pasos)],
                 [Paragraph(md(res), styles['Cell'])]])
pt = Table([[Paragraph('Proceso', styles['CellW']), Paragraph('Secuencia de uso', styles['CellW']),
             Paragraph('Resultado que ayuda a obtener', styles['CellW'])]] + rows, colWidths=[3.4 * cm, 7.6 * cm, 6.4 * cm], repeatRows=1)
ps = [('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LINEBELOW', (0, 0), (-1, -1), 1.5, colors.white),
      ('LEFTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]
for i in range(1, len(rows) + 1):
    ps += [('BACKGROUND', (0, i), (0, i), NAVY), ('BACKGROUND', (1, i), (2, i), GRAY_BG if i % 2 else BLUE_BG)]
pt.setStyle(TableStyle(ps))
put(pt, gap=8)
put(callout('warn', 'Secuencias descritas, no ejecutadas',
            'Describen las capacidades documentadas. En esta revisión la operación de guardado no se ejecutó y algunos formularios no estuvieron accesibles por el perfil o por la ausencia de vehículos vigentes.'), gap=4)
br()

# ---- 7. Resultados, beneficios y estado
h1('7. Resultados, beneficios y estado')
lg = Table([[Paragraph('Lo logrado', styles['CellW']), '', Paragraph('Pendiente o no acreditado', styles['CellW'])],
            [bullets(['Aplicación navegable con resumen, fichas jerárquicas, incidencias, servicios, movilidad y manual.',
                      'El caso estudiado permite seguir la relación centro, módulo, ambiente y bien con sus identificadores y estado.',
                      'Integración con la intranet y una fuente de datos institucional: documentada y observada en una sesión activa con información de centros.',
                      'Documentación de las pantallas de Necesidades e Inventario.'], 'Cell'), '',
             bullets(['No se acredita que todos los permisos, reglas o escenarios de persistencia estén verificados.',
                      'No hay mediciones institucionales que permitan atribuir ahorros, reducciones de tiempo o mejoras de cobertura.',
                      'No hay medición independiente de producción: no se atribuyen porcentajes de mejora.'], 'Cell')]],
           colWidths=[W / 2.0 - 0.15 * cm, 0.3 * cm, W / 2.0 - 0.15 * cm])
lg.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), GREEN), ('BACKGROUND', (0, 1), (0, 1), GREEN_BG),
                        ('BACKGROUND', (2, 0), (2, 0), AMBER), ('BACKGROUND', (2, 1), (2, 1), AMBER_BG),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, 0), 6), ('BOTTOMPADDING', (0, 0), (-1, 0), 6), ('TOPPADDING', (0, 1), (-1, 1), 8),
                        ('BOTTOMPADDING', (0, 1), (-1, 1), 8)]))
put(lg, gap=8)
h2('Beneficios previstos para la gestión')
put(cards([
    ('Localizar y comprender', 'La organización jerárquica facilita ubicar un recurso y entender su contexto.'),
    ('Dar continuidad', 'Las fichas y antecedentes favorecen la continuidad de la información.'),
    ('Priorizar', 'Las consultas consolidadas pueden apoyar la identificación de prioridades.'),
], colors_=[GREEN, GREEN, GREEN]), gap=4)
put(callout('benefit', 'Decidir con mejor base',
            'La valoración de necesidades y los controles de servicios pueden respaldar la preparación de decisiones, siempre que los datos estén completos y actualizados. **Expresan la utilidad esperada de las funciones**, no resultados medidos.'), gap=8)
h2('Estado de cada función')
G, A, S = ('OBSERVADA', GREEN), ('PARCIAL', AMBER), ('SOLO DOCUMENTADA', SLATE)
put(status_table(['Función', 'Estado', 'Qué se pudo comprobar'], [
    ['5.1 Inicio', G, 'Indicadores y resumen por centro visibles.'],
    ['5.2 Gestión de centros', G, 'Explorador, fichas y formularios abiertos sin guardar.'],
    ['5.3 Incidencias', G, 'Consulta con datos de prueba del entorno de desarrollo.'],
    ['5.4 Necesidades', S, 'No apareció en el menú del perfil observado.'],
    ['5.5 Inventario', S, 'No apareció en el menú del perfil observado.'],
    ['5.6 Servicios', A, 'Pantalla vista sin centro seleccionado.'],
    ['5.7 Vehículos', A, 'Sin vehículos vigentes; formulario abierto y cancelado.'],
    ['5.8 Itinerarios', A, 'Registro deshabilitado: sin vehículos.'],
    ['5.9 Combustible', A, 'Registro no accesible: sin vehículos.'],
    ['5.10 Manual', G, '14 capítulos de la versión anterior.']],
    [4.2 * cm, 3.6 * cm, 9.6 * cm]), gap=6)
br()

# ---- Anexo A
h1('Anexo A. Alcance, evidencias y pendientes')
h2('A.1 Estado de la evidencia')
P_ = ('PENDIENTE', AMBER)
O_ = ('PARCIAL', SLATE)
put(status_table(['Aspecto', 'Estado', 'Acción pendiente'], [
    ['Periodo y autoría', P_, 'Inicio indicado 27/10/2026; corte 17/12/2026. Falta documento contractual y nombre confirmado de la persona responsable.'],
    ['SIGA', P_, 'La fuente de origen y una conciliación no estuvieron disponibles. Confirmar origen, cantidades, fecha, transformaciones, controles y diferencias.'],
    ['Necesidades e Inventario', P_, 'No aparecieron en el menú del perfil observado. Revisar con un perfil autorizado y obtener capturas actuales.'],
    ['Movilidad', P_, 'No había vehículos vigentes visibles; recorridos y combustible no pudieron demostrarse con datos actuales.'],
    ['Operaciones', O_, 'Se abrieron formularios sin guardar. La persistencia y el resultado de cada acción no se validaron.'],
    ['Manual', O_, 'Se observaron 14 capítulos existentes; la cobertura de diez videos figura pendiente en la documentación.'],
    ['Datos de prueba', O_, 'La matriz histórica identifica registros sintéticos en desarrollo; no son hechos institucionales reales.']],
    [3.7 * cm, 2.6 * cm, 11.1 * cm]), gap=8)
h2('A.2 Matriz resumida de trazabilidad')
put(table(['Actividad o capacidad', 'Sustento disponible', 'Alcance de la evidencia'], [
    ['Levantamiento funcional', 'Reuniones y cuestionario de 30/10/2026.', 'Preguntas y necesidades documentadas; no todas son decisiones aprobadas.'],
    ['Fichas e inventario', 'Historial del proyecto, matriz funcional y figuras de la sección 5.2.', 'La consulta y los formularios mostrados son actuales; no se guardaron cambios.'],
    ['Incidencias y servicios', 'Figuras de 5.3 y 5.6 y matriz histórica.', 'La lista incluye datos de prueba; la validación histórica corresponde a su entorno.'],
    ['Movilidad y manual', 'Figuras de 5.7 a 5.10 y documentación funcional.', 'Se muestran estados vacíos y un formulario sin guardar; manual visible de 14 capítulos.'],
    ['Datos y jerarquía', 'Inicio, ficha del centro y caso de la sección 6.2.', 'Confirman datos visibles en SIGREC; no acreditan conciliación con SIGA.'],
    ['Mejoras de carga', 'Documentos de optimización de diciembre.', 'Mediciones reportadas en desarrollo, sin verificación independiente actual.']],
    [4.3 * cm, 5.2 * cm, 7.9 * cm], first_bold=True), gap=8)
h2('A.3 Antecedentes de validación')
story += bullets(['**Informe del 11/11:** recorridos en un prototipo con datos ficticios.',
                  '**Matriz del 16/12:** pruebas históricas en desarrollo con registros sintéticos y algunas pantallas mediante perfil simulado; señala casos no cubiertos y registros de prueba que permanecían en el entorno.',
                  '**Especificaciones de diciembre:** mejoras y tiempos observados en desarrollo; sin medición independiente y comparable de producción.',
                  'Se citan como resultados de sus condiciones, **no como pruebas realizadas en esta revisión**.'])
put(Spacer(1, 4))
h2('A.4 Incorporación desde SIGA: criterios de transformación')
put(table(['Información de SIGA', 'Tratamiento previsto en SIGREC', 'Alcance y cuidado'], [
    ['Código de activo', 'Código patrimonial del bien.', 'Referencia para el contraste individual con el origen.'],
    ['Código de barras', 'Rótulo; si falta, se prevé usar el código de activo.', 'El rótulo y el código patrimonial pueden ser diferentes.'],
    ['Descripción y características', 'Nombre y descripción del bien.', 'El guion prevé limitar el texto y reportar posibles recortes.'],
    ['Fecha de ingreso o compra', 'Fecha de adquisición con precisión de mes.', 'Si no existe fecha, se mantiene sin informar.'],
    ['Estado de conservación', 'Condición equivalente según una tabla de correspondencia.', 'Valores no contemplados quedan sin condición, en lugar de inferirla.'],
    ['Clasificación patrimonial', 'Tipo de bien y categoría referencial.', 'La distinción mobiliario/equipo es una heurística sujeta a revisión.'],
    ['Marca, modelo, serie y valores', 'No previstos en el guion examinado.', 'No deben presentarse como información migrada por ese procedimiento.']],
    [4.2 * cm, 6.0 * cm, 7.2 * cm], first_bold=True), gap=8)
h3('Controles previstos y evidencia pendiente')
story += bullets(['Los guiones incluyen consultas previas para identificar ambientes ausentes, tipos sin catalogar, rótulos duplicados, conflictos de identificadores y campos fuera de tamaño.',
                  'También prevén informar valores de conservación no reconocidos, descripciones recortadas y fechas ausentes, y evitar volver a insertar ciertos registros existentes.',
                  'Son controles previstos: **no se encontraron sus resultados de ejecución ni un acta de aceptación.**'])
put(callout('how', 'Para acreditar la migración completa',
            ['Conservar el resultado de esas verificaciones.', 'Contrastar registros de origen y destino por centro y ambiente.',
             'Documentar exclusiones y diferencias.', 'Verificar San Antonio con su ubicación 485, ambiente 001 y el código patrimonial del bien.',
             'Estas consultas **no se ejecutaron** en este informe.']), gap=8)
h2('A.5 Fuentes consultadas y límites')
story += bullets(['Aplicación SIGREC en la intranet, observada el 17/12/2026; historial del proyecto disponible; matriz de cobertura funcional del manual; especificaciones del prototipo, integración y optimización; índice de reuniones y cuestionario funcional; informe histórico de validación del 11/11/2026 y matriz histórica del 16/12/2026.',
                  'Fuentes adicionales para la incorporación desde SIGA: guiones institucionales 003 de centros, 004 de módulos y ambientes, 005 de tipos de bien y 006 de bienes (sigeif_ssi_inabif_plsql/plsql_scripts/sigrec/dml). Su lectura describe reglas y controles previstos; no certifica su ejecución.'])
put(callout('warn', 'Límites de la revisión',
            'No se accedió a SIGA ni a una bitácora de migración y no se efectuaron consultas directas a Oracle. Las capturas muestran la sesión y el entorno de desarrollo disponibles al momento de la observación.'), gap=4)
story.append(Spacer(1, 14))

# ---- Anexo B Glosario
h1('Anexo B. Glosario')
terms = [('Centro', 'Establecimiento o unidad registrada que agrupa sus recursos.'),
         ('Módulo', 'Agrupación de ambientes dentro de un centro.'),
         ('Ambiente', 'Espacio del módulo donde pueden ubicarse bienes.'),
         ('Bien', 'Recurso identificado que puede tener ubicación, condición e historial.'),
         ('Componente', 'Bien asociado a otro bien.'),
         ('Necesidad', 'Requerimiento identificado para revisión o planificación; no es una compra aprobada.'),
         ('Verificación', 'Información registrada sobre el resultado de una revisión física.'),
         ('Rótulo', 'Identificador visible de un bien en SIGREC; no necesariamente coincide con su código patrimonial.')]
grow = []
for i in range(0, len(terms), 2):
    a, b = terms[i], terms[i + 1]
    grow.append([Paragraph(a[0], styles['CellW']), Paragraph(md(a[1]), styles['Cell']),
                 Paragraph(b[0], styles['CellW']), Paragraph(md(b[1]), styles['Cell'])])
gt = Table(grow, colWidths=[2.6 * cm, 6.0 * cm, 2.6 * cm, 6.2 * cm])
gs = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
      ('LEFTPADDING', (0, 0), (-1, -1), 8), ('LINEBELOW', (0, 0), (-1, -1), 1.5, colors.white)]
for r in range(len(grow)):
    gs += [('BACKGROUND', (0, r), (0, r), NAVY), ('BACKGROUND', (2, r), (2, r), NAVY),
           ('BACKGROUND', (1, r), (1, r), GRAY_BG), ('BACKGROUND', (3, r), (3, r), GRAY_BG),
           ('LINEAFTER', (1, r), (1, r), 3, colors.white)]
gt.setStyle(TableStyle(gs))
story.append(gt)

# ═══════════════════════════ CONSTRUCCIÓN ═══════════════════════════
doc = InformeDoc(str(OUTPUT))
doc.multiBuild(story, canvasmaker=NumberedCanvas)
print(OUTPUT)
