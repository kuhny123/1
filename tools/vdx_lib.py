#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Visio 2010 VDX writer + PNG preview (inches, origin bottom-left)."""

from __future__ import annotations

import math
import os
import xml.sax.saxutils as sax
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

NS = "http://schemas.microsoft.com/visio/2003/core"


def esc(text: str) -> str:
    return sax.escape(text or "", {"'": "&apos;", '"': "&quot;"})


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    if not text:
        return [""]
    lines: List[str] = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        cur = ""
        for w in words:
            pieces = [w]
            if font.getlength(w) > max_w:
                pieces = []
                buf = ""
                for ch in w:
                    if font.getlength(buf + ch) <= max_w or not buf:
                        buf += ch
                    else:
                        pieces.append(buf)
                        buf = ch
                if buf:
                    pieces.append(buf)
            for piece in pieces:
                trial = (cur + " " + piece).strip()
                if font.getlength(trial) <= max_w or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = piece
        lines.append(cur)
    return lines or [""]


@dataclass
class Shape:
    kind: str
    x: float
    y: float
    w: float
    h: float
    text: str = ""
    fill: str = "#FFFFFF"
    line: str = "#000000"
    lw: float = 1.5
    text_color: str = "#000000"
    font_pt: float = 10
    bold: bool = False
    dashed: bool = False
    rounding: float = 0.0
    end_arrow: bool = False
    begin_arrow: bool = False
    align: str = "center"
    valign: str = "middle"
    extra: dict = field(default_factory=dict)


class Drawing:
    def __init__(self, title: str, width: float = 16.5, height: float = 11.7):
        self.title = title
        self.width = width
        self.height = height
        self.shapes: List[Shape] = []

    def add(self, **kw) -> Shape:
        s = Shape(**kw)
        self.shapes.append(s)
        return s

    def rect(self, x, y, w, h, text="", fill="#FFF2CC", line="#7D6608", **kw):
        return self.add(kind="rect", x=x, y=y, w=w, h=h, text=text, fill=fill, line=line, **kw)

    def rrect(self, x, y, w, h, text="", fill="#D5F5E3", line="#196F3D", rounding=0.12, **kw):
        return self.add(
            kind="rrect", x=x, y=y, w=w, h=h, text=text, fill=fill, line=line, rounding=rounding, **kw
        )

    def ellipse(self, x, y, w, h, text="", fill="#D6EAF8", line="#1A5276", **kw):
        return self.add(kind="ellipse", x=x, y=y, w=w, h=h, text=text, fill=fill, line=line, **kw)

    def diamond(self, x, y, w, h, text="", fill="#FDEBD0", line="#B9770E", **kw):
        return self.add(kind="diamond", x=x, y=y, w=w, h=h, text=text, fill=fill, line=line, **kw)

    def hex(self, x, y, w, h, text="", fill="#F5B7B1", line="#922B21", **kw):
        return self.add(kind="hex", x=x, y=y, w=w, h=h, text=text, fill=fill, line=line, **kw)

    def textbox(self, x, y, w, h, text, font_pt=11, bold=False, fill="", line="", align="center", **kw):
        return self.add(
            kind="text",
            x=x,
            y=y,
            w=w,
            h=h,
            text=text,
            fill=fill or "#FFFFFF",
            line=line or "#FFFFFF",
            font_pt=font_pt,
            bold=bold,
            align=align,
            lw=0 if not line else 1,
            **kw,
        )

    def arrow(self, x1, y1, x2, y2, text="", line="#1C2833", dashed=False, **kw):
        return self.add(
            kind="line",
            x=min(x1, x2),
            y=min(y1, y2),
            w=abs(x2 - x1) or 0.01,
            h=abs(y2 - y1) or 0.01,
            text=text,
            line=line,
            fill="#FFFFFF",
            end_arrow=True,
            dashed=dashed,
            extra={"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            **kw,
        )

    def line(self, x1, y1, x2, y2, line="#1C2833", dashed=False, end_arrow=False, **kw):
        return self.add(
            kind="line",
            x=min(x1, x2),
            y=min(y1, y2),
            w=abs(x2 - x1) or 0.01,
            h=abs(y2 - y1) or 0.01,
            line=line,
            fill="#FFFFFF",
            end_arrow=end_arrow,
            dashed=dashed,
            extra={"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            **kw,
        )

    def actor(self, x, y, name, h=1.35):
        self.add(kind="actor", x=x, y=y, w=0.7, h=h, text=name, fill="#FFFFFF", line="#1C2833", font_pt=9, bold=True)

    def datastore(self, x, y, w, h, text):
        return self.add(kind="store", x=x, y=y, w=w, h=h, text=text, fill="#E8F8F5", line="#0E6655", font_pt=9)

    def entity_table(self, x, y, w, h, title, attrs: Sequence[str], header="#1F618D"):
        self.add(kind="table", x=x, y=y, w=w, h=h, text=title, fill=header, line="#1B2631", extra={"attrs": list(attrs), "header": header}, font_pt=9, bold=True, text_color="#FFFFFF")


# ---------- PNG ----------

def _font(pt: float, bold: bool = False):
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, max(8, int(pt * 1.33)))


def save_png(d: Drawing, path: str, dpi: int = 90) -> None:
    W, H = int(d.width * dpi), int(d.height * dpi)
    img = Image.new("RGB", (W, H), "#F7F9FB")
    draw = ImageDraw.Draw(img)

    def px(x, y=None):
        if y is None:
            return x * dpi
        return x * dpi, H - y * dpi

    def draw_wrapped(cx, cy, wpx, hpx, text, pt, bold, fill, align="center", valign="middle"):
        if not text:
            return
        font = _font(pt, bold)
        lines = wrap_text(text, font, max(8, int(wpx - 8)))
        lh = int(pt * 1.45)
        th = lh * len(lines)
        if valign == "middle":
            y0 = cy - th / 2
        elif valign == "top":
            y0 = cy - hpx / 2 + 6
        else:
            y0 = cy + hpx / 2 - th - 4
        for i, line in enumerate(lines):
            tw = font.getlength(line)
            if align == "left":
                x = cx - wpx / 2 + 8
            elif align == "right":
                x = cx + wpx / 2 - tw - 8
            else:
                x = cx - tw / 2
            draw.text((x, y0 + i * lh), line, font=font, fill=fill)

    # page border
    draw.rectangle([2, 2, W - 3, H - 3], outline="#B0BEC5", width=1)

    for s in d.shapes:
        if s.kind == "line":
            x1, y1 = px(s.extra["x1"], s.extra["y1"])
            x2, y2 = px(s.extra["x2"], s.extra["y2"])
            width = max(1, int(s.lw))
            if s.dashed:
                # simple dash
                _dashed(draw, x1, y1, x2, y2, s.line, width)
            else:
                draw.line([(x1, y1), (x2, y2)], fill=s.line, width=width)
            if s.end_arrow:
                _arrow_head(draw, x1, y1, x2, y2, s.line)
            if s.begin_arrow:
                _arrow_head(draw, x2, y2, x1, y1, s.line)
            if s.text:
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                font = _font(s.font_pt or 8)
                label = s.text.replace("\n", " ")
                tw = font.getlength(label)
                draw.rectangle([mx - tw / 2 - 3, my - 10, mx + tw / 2 + 3, my + 8], fill="#F7F9FB")
                draw.text((mx - tw / 2, my - 8), label, font=font, fill=s.text_color)
            continue

        cx, cy = px(s.x + s.w / 2, s.y + s.h / 2)
        wpx, hpx = s.w * dpi, s.h * dpi
        l, t = cx - wpx / 2, cy - hpx / 2
        r, b = cx + wpx / 2, cy + hpx / 2
        outline = s.line if s.lw else None
        width = max(1, int(s.lw))

        if s.kind == "text":
            draw_wrapped(cx, cy, wpx, hpx, s.text, s.font_pt, s.bold, s.text_color or "#1B2631", s.align, s.valign)
            continue

        if s.kind == "rect":
            draw.rounded_rectangle([l, t, r, b], radius=2, fill=s.fill, outline=outline, width=width)
        elif s.kind == "rrect":
            draw.rounded_rectangle([l, t, r, b], radius=int(s.rounding * dpi) or 10, fill=s.fill, outline=outline, width=width)
        elif s.kind == "ellipse":
            draw.ellipse([l, t, r, b], fill=s.fill, outline=outline, width=width)
        elif s.kind == "diamond":
            pts = [(cx, t), (r, cy), (cx, b), (l, cy)]
            draw.polygon(pts, fill=s.fill, outline=outline)
        elif s.kind == "hex":
            dx = wpx * 0.18
            pts = [(l + dx, t), (r - dx, t), (r, cy), (r - dx, b), (l + dx, b), (l, cy)]
            draw.polygon(pts, fill=s.fill, outline=outline)
        elif s.kind == "store":
            draw.rectangle([l, t, r, b], fill=s.fill, outline=None)
            draw.line([(l, t), (r, t)], fill=outline, width=width + 1)
            draw.line([(l, b), (r, b)], fill=outline, width=width + 1)
        elif s.kind == "actor":
            head_r = min(wpx, hpx) * 0.16
            hy = t + head_r + 4
            draw.ellipse([cx - head_r, hy - head_r, cx + head_r, hy + head_r], outline=s.line, width=2)
            body_top = hy + head_r
            body_bot = t + hpx * 0.62
            draw.line([(cx, body_top), (cx, body_bot)], fill=s.line, width=2)
            draw.line([(cx - wpx * 0.42, body_top + 8), (cx + wpx * 0.42, body_top + 8)], fill=s.line, width=2)
            draw.line([(cx, body_bot), (cx - wpx * 0.38, b - 18)], fill=s.line, width=2)
            draw.line([(cx, body_bot), (cx + wpx * 0.38, b - 18)], fill=s.line, width=2)
            draw_wrapped(cx, b - 6, wpx * 2.2, 20, s.text, 9, True, "#1B2631")
            continue
        elif s.kind == "table":
            attrs = s.extra.get("attrs") or []
            hdr = int(hpx * 0.22) if attrs else int(hpx)
            draw.rectangle([l, t, r, b], fill="#FBFCFC", outline=s.line, width=width)
            draw.rectangle([l, t, r, t + hdr], fill=s.fill, outline=s.line, width=width)
            draw_wrapped(cx, t + hdr / 2, wpx, hdr, s.text, 10, True, "#FFFFFF")
            if attrs:
                row_h = (hpx - hdr) / max(1, len(attrs))
                font = _font(8)
                for i, a in enumerate(attrs):
                    yy = t + hdr + i * row_h
                    if i:
                        draw.line([(l, yy), (r, yy)], fill="#D5D8DC", width=1)
                    prefix = "PK  " if a.startswith("PK") or a.startswith("• PK") else "    "
                    label = a.replace("PK ", "").replace("• PK ", "").replace("FK ", "")
                    if "PK" in a:
                        prefix = "PK  "
                    elif "FK" in a:
                        prefix = "FK  "
                    else:
                        prefix = "    "
                    draw.text((l + 8, yy + 3), prefix + label, font=font, fill="#1B2631")
            continue

        draw_wrapped(cx, cy, wpx, hpx, s.text, s.font_pt, s.bold, s.text_color if s.text_color != "#000000" else "#1B2631", s.align)

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    img.save(path, "PNG")


def _dashed(draw, x1, y1, x2, y2, color, width):
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy) or 1
    n = max(1, int(dist / 10))
    for i in range(0, n, 2):
        t0, t1 = i / n, min(1, (i + 1) / n)
        draw.line([(x1 + dx * t0, y1 + dy * t0), (x1 + dx * t1, y1 + dy * t1)], fill=color, width=width)


def _arrow_head(draw, x1, y1, x2, y2, color, size=9):
    ang = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2, y2)
    p2 = (x2 - size * math.cos(ang - 0.4), y2 - size * math.sin(ang - 0.4))
    p3 = (x2 - size * math.cos(ang + 0.4), y2 - size * math.sin(ang + 0.4))
    draw.polygon([p1, p2, p3], fill=color)


# ---------- VDX ----------

def _pt(inches_or_pt: float) -> str:
    return f"{inches_or_pt:.6f}"


def save_vdx(d: Drawing, path: str) -> None:
    sid = 1
    parts: List[str] = []

    def next_id():
        nonlocal sid
        i = sid
        sid += 1
        return i

    # title as header shape
    shapes_xml = []
    for s in d.shapes:
        shapes_xml.append(_shape_xml(s, next_id()))

    xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<VisioDocument xmlns="{NS}" xmlns:vx="http://schemas.microsoft.com/visio/2006/extension" xml:space="preserve" key="5A8C2D91" metric="0" DocLangID="1049" start="12">
  <DocumentProperties>
    <Title>{esc(d.title)}</Title>
    <Creator>ИС Автопрокат</Creator>
    <LangID>1049</LangID>
    <Metric>0</Metric>
  </DocumentProperties>
  <Colors>
    <ColorEntry IX="0" RGB="#000000"/>
    <ColorEntry IX="1" RGB="#FFFFFF"/>
  </Colors>
  <FaceNames>
    <FaceName ID="1" NameU="Arial" UnicodeRanges="-665643321 3128828 0 0 0" CharSets="1610612795" Panose="2 11 6 4 2 2 2 2 2 4"/>
  </FaceNames>
  <StyleSheets>
    <StyleSheet ID="0" NameU="No Style" IsDefault="1">
      <TextBlock>
        <LeftMargin Unit="IN">0.04</LeftMargin>
        <RightMargin Unit="IN">0.04</RightMargin>
        <TopMargin Unit="IN">0.02</TopMargin>
        <BottomMargin Unit="IN">0.02</BottomMargin>
        <VerticalAlign>1</VerticalAlign>
        <DefaultTabStop Unit="IN">0.5</DefaultTabStop>
      </TextBlock>
      <Line>
        <LineWeight Unit="PT">1.25</LineWeight>
        <LineColor>#000000</LineColor>
        <LinePattern>1</LinePattern>
        <Rounding Unit="IN">0</Rounding>
        <EndArrowSize>2</EndArrowSize>
        <BeginArrow>0</BeginArrow>
        <EndArrow>0</EndArrow>
      </Line>
      <Fill>
        <FillForegnd>#FFFFFF</FillForegnd>
        <FillBkgnd>#FFFFFF</FillBkgnd>
        <FillPattern>1</FillPattern>
      </Fill>
      <Char IX="0">
        <Font>1</Font>
        <Color>#000000</Color>
        <Size Unit="PT">10</Size>
        <LangID>1049</LangID>
      </Char>
      <Para IX="0">
        <IndFirst Unit="IN">0</IndFirst>
        <HorzAlign>1</HorzAlign>
        <SpLine>-1.2</SpLine>
      </Para>
    </StyleSheet>
    <StyleSheet ID="1" NameU="Text" TextStyle="0" LineStyle="0" FillStyle="0"/>
    <StyleSheet ID="2" NameU="Line" TextStyle="0" LineStyle="0" FillStyle="0"/>
    <StyleSheet ID="3" NameU="Fill" TextStyle="0" LineStyle="0" FillStyle="0"/>
    <StyleSheet ID="4" NameU="Guide" LineStyle="2" FillStyle="0" TextStyle="0"/>
  </StyleSheets>
  <Pages>
    <Page ID="0" NameU="Page-1" Name="Страница-1">
      <PageSheet>
        <PageProps>
          <PageWidth Unit="IN">{_pt(d.width)}</PageWidth>
          <PageHeight Unit="IN">{_pt(d.height)}</PageHeight>
          <ShdwOffsetX Unit="IN">0.118</ShdwOffsetX>
          <ShdwOffsetY Unit="IN">-0.118</ShdwOffsetY>
          <PageScale Unit="IN">1</PageScale>
          <DrawingScale Unit="IN">1</DrawingScale>
          <DrawingSizeType>1</DrawingSizeType>
          <DrawingScaleType>0</DrawingScaleType>
        </PageProps>
        <PrintProps>
          <PageLeftMargin Unit="IN">0.25</PageLeftMargin>
          <PageRightMargin Unit="IN">0.25</PageRightMargin>
          <PageTopMargin Unit="IN">0.25</PageTopMargin>
          <PageBottomMargin Unit="IN">0.25</PageBottomMargin>
          <PrintPageOrientation>2</PrintPageOrientation>
          <PaperKind>8</PaperKind>
        </PrintProps>
        <Layer IX="0">
          <Name>Схема</Name>
          <Visible>1</Visible>
          <Print>1</Print>
          <Active>1</Active>
          <Lock>0</Lock>
        </Layer>
      </PageSheet>
      <Shapes>
{''.join(shapes_xml)}
      </Shapes>
    </Page>
  </Pages>
</VisioDocument>
'''
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


def _shape_xml(s: Shape, sid: int) -> str:
    if s.kind == "line":
        return _line_xml(s, sid)
    if s.kind == "table":
        return _table_xml(s, sid)
    if s.kind == "actor":
        return _actor_xml(s, sid)

    pinx, piny = s.x + s.w / 2, s.y + s.h / 2
    geom = _geom(s)
    rounding = s.rounding if s.kind == "rrect" else 0
    no_line = 1 if s.kind == "text" or s.lw == 0 else 0
    no_fill = 1 if s.kind == "text" else 0
    fill_pat = 0 if no_fill else 1
    line_pat = 2 if s.dashed else (0 if no_line else 1)
    va = {"top": 0, "middle": 1, "bottom": 2}.get(s.valign, 1)
    ha = {"left": 0, "center": 1, "right": 2}.get(s.align, 1)
    text = esc(s.text)
    hide_fill = s.kind == "text"
    fill = "#FFFFFF" if hide_fill else s.fill
    line = "#FFFFFF" if no_line else s.line
    lw_pt = 0 if no_line else max(0.75, s.lw)

    return f'''
        <Shape ID="{sid}" Type="Shape" LineStyle="2" FillStyle="3" TextStyle="1">
          <XForm>
            <PinX Unit="IN">{_pt(pinx)}</PinX>
            <PinY Unit="IN">{_pt(piny)}</PinY>
            <Width Unit="IN">{_pt(s.w)}</Width>
            <Height Unit="IN">{_pt(s.h)}</Height>
            <LocPinX Unit="IN" F="Width*0.5">{_pt(s.w / 2)}</LocPinX>
            <LocPinY Unit="IN" F="Height*0.5">{_pt(s.h / 2)}</LocPinY>
            <Angle>0</Angle>
            <FlipX>0</FlipX>
            <FlipY>0</FlipY>
            <ResizeMode>0</ResizeMode>
          </XForm>
          <Line>
            <LineWeight Unit="PT">{lw_pt:.2f}</LineWeight>
            <LineColor>{line}</LineColor>
            <LinePattern>{line_pat}</LinePattern>
            <Rounding Unit="IN">{_pt(rounding)}</Rounding>
            <BeginArrow>0</BeginArrow>
            <EndArrow>0</EndArrow>
          </Line>
          <Fill>
            <FillForegnd>{fill}</FillForegnd>
            <FillBkgnd>#FFFFFF</FillBkgnd>
            <FillPattern>{fill_pat}</FillPattern>
          </Fill>
          <Char IX="0">
            <Font>1</Font>
            <Color>{s.text_color}</Color>
            <Size Unit="PT">{s.font_pt:.1f}</Size>
            <Style>{1 if s.bold else 0}</Style>
            <LangID>1049</LangID>
          </Char>
          <Para IX="0">
            <HorzAlign>{ha}</HorzAlign>
            <SpLine>-1.15</SpLine>
          </Para>
          <TextBlock>
            <VerticalAlign>{va}</VerticalAlign>
            <LeftMargin Unit="IN">0.04</LeftMargin>
            <RightMargin Unit="IN">0.04</RightMargin>
          </TextBlock>
          {geom}
          <Text>{text}</Text>
        </Shape>'''


def _geom(s: Shape) -> str:
    if s.kind in ("rect", "rrect", "text", "store"):
        extra = ""
        if s.kind == "store":
            extra = ""  # still a rect; top/bottom emphasized by line weight
        return f'''<Geom IX="0">
            <NoFill>0</NoFill>
            <NoLine>0</NoLine>
            <NoShow>0</NoShow>
            <NoSnap>0</NoSnap>
            <MoveTo IX="1"><X F="Width*0">0</X><Y F="Height*0">0</Y></MoveTo>
            <LineTo IX="2"><X F="Width*1">{_pt(s.w)}</X><Y F="Height*0">0</Y></LineTo>
            <LineTo IX="3"><X F="Width*1">{_pt(s.w)}</X><Y F="Height*1">{_pt(s.h)}</Y></LineTo>
            <LineTo IX="4"><X F="Width*0">0</X><Y F="Height*1">{_pt(s.h)}</Y></LineTo>
            <LineTo IX="5"><X F="Width*0">0</X><Y F="Height*0">0</Y></LineTo>
          </Geom>{extra}'''
    if s.kind == "ellipse":
        return f'''<Geom IX="0">
            <NoFill>0</NoFill>
            <NoLine>0</NoLine>
            <Ellipse IX="1">
              <X F="Width*0.5">{_pt(s.w / 2)}</X>
              <Y F="Height*0.5">{_pt(s.h / 2)}</Y>
              <A F="Width*1">{_pt(s.w)}</A>
              <B F="Height*0.5">{_pt(s.h / 2)}</B>
              <C F="Width*0.5">{_pt(s.w / 2)}</C>
              <D F="Height*1">{_pt(s.h)}</D>
            </Ellipse>
          </Geom>'''
    if s.kind == "diamond":
        return f'''<Geom IX="0">
            <MoveTo IX="1"><X F="Width*0.5">{_pt(s.w / 2)}</X><Y F="Height*0">0</Y></MoveTo>
            <LineTo IX="2"><X F="Width*1">{_pt(s.w)}</X><Y F="Height*0.5">{_pt(s.h / 2)}</Y></LineTo>
            <LineTo IX="3"><X F="Width*0.5">{_pt(s.w / 2)}</X><Y F="Height*1">{_pt(s.h)}</Y></LineTo>
            <LineTo IX="4"><X F="Width*0">0</X><Y F="Height*0.5">{_pt(s.h / 2)}</Y></LineTo>
            <LineTo IX="5"><X F="Width*0.5">{_pt(s.w / 2)}</X><Y F="Height*0">0</Y></LineTo>
          </Geom>'''
    if s.kind == "hex":
        dx = s.w * 0.18
        return f'''<Geom IX="0">
            <MoveTo IX="1"><X>{_pt(dx)}</X><Y F="Height*1">{_pt(s.h)}</Y></MoveTo>
            <LineTo IX="2"><X>{_pt(s.w - dx)}</X><Y F="Height*1">{_pt(s.h)}</Y></LineTo>
            <LineTo IX="3"><X F="Width*1">{_pt(s.w)}</X><Y F="Height*0.5">{_pt(s.h / 2)}</Y></LineTo>
            <LineTo IX="4"><X>{_pt(s.w - dx)}</X><Y F="Height*0">0</Y></LineTo>
            <LineTo IX="5"><X>{_pt(dx)}</X><Y F="Height*0">0</Y></LineTo>
            <LineTo IX="6"><X F="Width*0">0</X><Y F="Height*0.5">{_pt(s.h / 2)}</Y></LineTo>
            <LineTo IX="7"><X>{_pt(dx)}</X><Y F="Height*1">{_pt(s.h)}</Y></LineTo>
          </Geom>'''
    return _geom(Shape(kind="rect", x=s.x, y=s.y, w=s.w, h=s.h))


def _line_xml(s: Shape, sid: int) -> str:
    x1, y1, x2, y2 = s.extra["x1"], s.extra["y1"], s.extra["x2"], s.extra["y2"]
    pinx, piny = (x1 + x2) / 2, (y1 + y2) / 2
    width = math.hypot(x2 - x1, y2 - y1) or 0.01
    angle = math.atan2(y2 - y1, x2 - x1)
    end_arrow = 4 if s.end_arrow else 0
    begin_arrow = 4 if s.begin_arrow else 0
    pat = 2 if s.dashed else 1
    text = esc(s.text)
    txt = f"<Text>{text}</Text>" if s.text else "<Text/>"
    return f'''
        <Shape ID="{sid}" Type="Shape" LineStyle="2" FillStyle="3" TextStyle="1">
          <XForm>
            <PinX Unit="IN">{_pt(pinx)}</PinX>
            <PinY Unit="IN">{_pt(piny)}</PinY>
            <Width Unit="IN">{_pt(width)}</Width>
            <Height Unit="IN">0</Height>
            <LocPinX Unit="IN" F="Width*0.5">{_pt(width / 2)}</LocPinX>
            <LocPinY Unit="IN" F="Height*0.5">0</LocPinY>
            <Angle>{angle:.6f}</Angle>
            <FlipX>0</FlipX>
            <FlipY>0</FlipY>
            <ResizeMode>0</ResizeMode>
          </XForm>
          <XForm1D>
            <BeginX Unit="IN">{_pt(x1)}</BeginX>
            <BeginY Unit="IN">{_pt(y1)}</BeginY>
            <EndX Unit="IN">{_pt(x2)}</EndX>
            <EndY Unit="IN">{_pt(y2)}</EndY>
          </XForm1D>
          <Line>
            <LineWeight Unit="PT">{max(1.0, s.lw):.2f}</LineWeight>
            <LineColor>{s.line}</LineColor>
            <LinePattern>{pat}</LinePattern>
            <BeginArrow>{begin_arrow}</BeginArrow>
            <EndArrow>{end_arrow}</EndArrow>
            <EndArrowSize>2</EndArrowSize>
            <BeginArrowSize>2</BeginArrowSize>
          </Line>
          <Fill>
            <FillPattern>0</FillPattern>
          </Fill>
          <Char IX="0">
            <Font>1</Font>
            <Color>{s.text_color}</Color>
            <Size Unit="PT">{(s.font_pt or 8):.1f}</Size>
            <LangID>1049</LangID>
          </Char>
          <Para IX="0"><HorzAlign>1</HorzAlign></Para>
          <TextBlock><VerticalAlign>1</VerticalAlign></TextBlock>
          <Geom IX="0">
            <NoFill>1</NoFill>
            <MoveTo IX="1"><X F="Width*0">0</X><Y>0</Y></MoveTo>
            <LineTo IX="2"><X F="Width*1">{_pt(width)}</X><Y>0</Y></LineTo>
          </Geom>
          {txt}
        </Shape>'''


def _table_xml(s: Shape, sid: int) -> str:
    attrs = s.extra.get("attrs") or []
    lines = [s.text] + list(attrs)
    # one grouped-looking rect with multiline text
    body = s.text + "\n" + "\n".join(attrs)
    clone = Shape(
        kind="rect",
        x=s.x,
        y=s.y,
        w=s.w,
        h=s.h,
        text=body,
        fill="#EBF5FB",
        line=s.line,
        font_pt=8,
        bold=False,
        align="left",
        valign="top",
        text_color="#1B2631",
        lw=1.5,
    )
    # header bar as second shape would need two IDs; keep one text block
    clone.text = s.text + "\n" + "—" * 12 + "\n" + "\n".join(attrs)
    clone.fill = "#D4E6F1"
    clone.bold = False
    return _shape_xml(clone, sid)


def _actor_xml(s: Shape, sid: int) -> str:
    pinx, piny = s.x + s.w / 2, s.y + s.h / 2
    w, h = s.w, s.h
    hw, hh = w * 0.28, h * 0.18
    cx, hy = w / 2, h * 0.78
    text = esc(s.text)
    return f'''
        <Shape ID="{sid}" Type="Shape" LineStyle="2" FillStyle="3" TextStyle="1">
          <XForm>
            <PinX Unit="IN">{_pt(pinx)}</PinX>
            <PinY Unit="IN">{_pt(piny)}</PinY>
            <Width Unit="IN">{_pt(w)}</Width>
            <Height Unit="IN">{_pt(h)}</Height>
            <LocPinX Unit="IN" F="Width*0.5">{_pt(w / 2)}</LocPinX>
            <LocPinY Unit="IN" F="Height*0.5">{_pt(h / 2)}</LocPinY>
            <Angle>0</Angle>
            <FlipX>0</FlipX>
            <FlipY>0</FlipY>
            <ResizeMode>0</ResizeMode>
          </XForm>
          <Line>
            <LineWeight Unit="PT">1.75</LineWeight>
            <LineColor>#1C2833</LineColor>
            <LinePattern>1</LinePattern>
            <BeginArrow>0</BeginArrow>
            <EndArrow>0</EndArrow>
          </Line>
          <Fill>
            <FillForegnd>#FFFFFF</FillForegnd>
            <FillPattern>0</FillPattern>
          </Fill>
          <Char IX="0">
            <Font>1</Font>
            <Color>#1C2833</Color>
            <Size Unit="PT">9</Size>
            <Style>1</Style>
            <LangID>1049</LangID>
          </Char>
          <Para IX="0"><HorzAlign>1</HorzAlign></Para>
          <TextBlock><VerticalAlign>2</VerticalAlign></TextBlock>
          <Geom IX="0">
            <NoFill>1</NoFill>
            <Ellipse IX="1">
              <X>{_pt(cx)}</X>
              <Y>{_pt(hy)}</Y>
              <A>{_pt(cx + hw)}</A>
              <B>{_pt(hy)}</B>
              <C>{_pt(cx)}</C>
              <D>{_pt(hy + hh)}</D>
            </Ellipse>
          </Geom>
          <Geom IX="1">
            <NoFill>1</NoFill>
            <MoveTo IX="1"><X>{_pt(cx)}</X><Y>{_pt(h * 0.62)}</Y></MoveTo>
            <LineTo IX="2"><X>{_pt(cx)}</X><Y>{_pt(h * 0.32)}</Y></LineTo>
          </Geom>
          <Geom IX="2">
            <NoFill>1</NoFill>
            <MoveTo IX="1"><X>{_pt(w * 0.08)}</X><Y>{_pt(h * 0.52)}</Y></MoveTo>
            <LineTo IX="2"><X>{_pt(w * 0.92)}</X><Y>{_pt(h * 0.52)}</Y></LineTo>
          </Geom>
          <Geom IX="3">
            <NoFill>1</NoFill>
            <MoveTo IX="1"><X>{_pt(cx)}</X><Y>{_pt(h * 0.32)}</Y></MoveTo>
            <LineTo IX="2"><X>{_pt(w * 0.15)}</X><Y>{_pt(h * 0.08)}</Y></LineTo>
          </Geom>
          <Geom IX="4">
            <NoFill>1</NoFill>
            <MoveTo IX="1"><X>{_pt(cx)}</X><Y>{_pt(h * 0.32)}</Y></MoveTo>
            <LineTo IX="2"><X>{_pt(w * 0.85)}</X><Y>{_pt(h * 0.08)}</Y></LineTo>
          </Geom>
          <Text>{text}</Text>
        </Shape>'''


# ---------- draw.io / diagrams.net ----------

DRAWIO_SCALE = 100  # px per inch


def _mx_text(text: str) -> str:
    return esc(text or "").replace("\n", "&lt;br&gt;")


def _mx_align(s: Shape) -> str:
    ha = {"left": "left", "center": "center", "right": "right"}.get(s.align, "center")
    va = {"top": "top", "middle": "middle", "bottom": "bottom"}.get(s.valign, "middle")
    return f"align={ha};verticalAlign={va};"


def _mx_font(s: Shape) -> str:
    size = max(8, int(round(s.font_pt or 10)))
    style = 1 if s.bold else 0
    color = (s.text_color or "#000000").replace("#", "")
    return f"fontFamily=Arial;fontSize={size};fontStyle={style};fontColor=#{color};"


def _to_drawio_xy(d: Drawing, x: float, y: float):
    return x * DRAWIO_SCALE, (d.height - y) * DRAWIO_SCALE


def drawing_to_diagram_xml(d: Drawing, page_id: str, name: str) -> str:
    pw, ph = int(d.width * DRAWIO_SCALE), int(d.height * DRAWIO_SCALE)
    cells = ['        <mxCell id="0"/>', '        <mxCell id="1" parent="0"/>']
    cid = 2

    def nid():
        nonlocal cid
        i = str(cid)
        cid += 1
        return i

    for s in d.shapes:
        if s.kind == "line":
            x1, y1 = _to_drawio_xy(d, s.extra["x1"], s.extra["y1"])
            x2, y2 = _to_drawio_xy(d, s.extra["x2"], s.extra["y2"])
            end_a = "classic" if s.end_arrow else "none"
            begin_a = "classic" if s.begin_arrow else "none"
            dash = "dashed=1;dashPattern=8 8;" if s.dashed else ""
            color = (s.line or "#000000").replace("#", "")
            label = _mx_text(s.text)
            i = nid()
            cells.append(
                f'        <mxCell id="{i}" value="{label}" '
                f'style="edgeStyle=none;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;'
                f'endArrow={end_a};startArrow={begin_a};strokeColor=#{color};strokeWidth={max(1, int(s.lw))};'
                f'{dash}{_mx_font(s)}labelBackgroundColor=#F7F9FB;" edge="1" parent="1">'
                f'<mxGeometry relative="1" as="geometry">'
                f'<mxPoint x="{x1:.1f}" y="{y1:.1f}" as="sourcePoint"/>'
                f'<mxPoint x="{x2:.1f}" y="{y2:.1f}" as="targetPoint"/>'
                f"</mxGeometry></mxCell>"
            )
            continue

        dx = s.x * DRAWIO_SCALE
        dy = (d.height - s.y - s.h) * DRAWIO_SCALE
        dw, dh = s.w * DRAWIO_SCALE, s.h * DRAWIO_SCALE
        fill = (s.fill or "#FFFFFF").replace("#", "")
        stroke = (s.line or "#000000").replace("#", "")
        i = nid()

        if s.kind == "table":
            attrs = s.extra.get("attrs") or []
            header = (s.extra.get("header") or s.fill or "#1F618D").replace("#", "")
            rows = "".join(f"&lt;div style=&quot;padding:3px 8px;border-top:1px solid #D5D8DC;text-align:left;color:#1B2631;&quot;&gt;{_mx_text(a)}&lt;/div&gt;" for a in attrs)
            val = (
                f"&lt;div style=&quot;background:#{header};color:#ffffff;padding:8px;font-weight:bold;&quot;&gt;"
                f"{_mx_text(s.text)}&lt;/div&gt;{rows}"
            )
            cells.append(
                f'        <mxCell id="{i}" value="{val}" '
                f'style="rounded=0;whiteSpace=wrap;html=1;overflow=fill;fillColor=#FBFCFC;'
                f'strokeColor=#1B2631;strokeWidth=1;align=left;verticalAlign=top;spacing=0;" '
                f'vertex="1" parent="1">'
                f'<mxGeometry x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" as="geometry"/>'
                f"</mxCell>"
            )
            continue

        if s.kind == "text":
            style = (
                f"text;html=1;strokeColor=none;fillColor=none;whiteSpace=wrap;"
                f"{_mx_align(s)}{_mx_font(s)}"
            )
            cells.append(
                f'        <mxCell id="{i}" value="{_mx_text(s.text)}" style="{style}" vertex="1" parent="1">'
                f'<mxGeometry x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" as="geometry"/>'
                f"</mxCell>"
            )
            continue

        if s.kind == "actor":
            style = (
                "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;"
                "outlineConnect=0;fillColor=#FFFFFF;"
                f"strokeColor=#{stroke};strokeWidth=2;{_mx_font(s)}"
            )
            cells.append(
                f'        <mxCell id="{i}" value="{_mx_text(s.text)}" style="{style}" vertex="1" parent="1">'
                f'<mxGeometry x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" as="geometry"/>'
                f"</mxCell>"
            )
            continue

        shape_style = {
            "rect": "rounded=0;",
            "rrect": "rounded=1;arcSize=12;",
            "ellipse": "ellipse;",
            "diamond": "rhombus;",
            "hex": "shape=hexagon;perimeter=hexagonPerimeter2;",
            "store": "shape=partialRectangle;top=0;bottom=0;fillColor=#{fill};".format(fill=fill),
        }.get(s.kind, "rounded=0;")
        no_fill = "fillColor=none;" if s.kind == "store" else f"fillColor=#{fill};"
        if s.kind == "store":
            no_fill = f"fillColor=#{fill};"
        stroke_w = 0 if s.lw == 0 else max(1, int(s.lw))
        style = (
            f"{shape_style}whiteSpace=wrap;html=1;{no_fill}strokeColor=#{stroke};"
            f"strokeWidth={stroke_w};{_mx_align(s)}{_mx_font(s)}"
        )
        cells.append(
            f'        <mxCell id="{i}" value="{_mx_text(s.text)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" as="geometry"/>'
            f"</mxCell>"
        )

    inner = "\n".join(cells)
    return (
        f'  <diagram id="{page_id}" name="{esc(name)}">\n'
        f'    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" '
        f'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{pw}" pageHeight="{ph}" '
        f'math="0" shadow="0">\n'
        f"      <root>\n{inner}\n      </root>\n"
        f"    </mxGraphModel>\n"
        f"  </diagram>"
    )


def save_drawio(d: Drawing, path: str) -> None:
    page = drawing_to_diagram_xml(d, "page1", d.title)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<mxfile host="app.diagrams.net" agent="ИС Автопрокат" version="22.1.0" type="device" pages="1">\n'
        f"{page}\n"
        "</mxfile>\n"
    )
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


def save_mxfile(pages: List[tuple], path: str) -> None:
    """pages: list of (Drawing, tab_name)."""
    parts = []
    for i, (dr, name) in enumerate(pages, 1):
        parts.append(drawing_to_diagram_xml(dr, f"p{i}", name))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<mxfile host="app.diagrams.net" agent="ИС Автопрокат" version="22.1.0" type="device" pages="{len(pages)}">\n'
        + "\n".join(parts)
        + "\n</mxfile>\n"
    )
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


def export(d: Drawing, vdx_path: str, png_path: str, drawio_path: str | None = None) -> None:
    save_vdx(d, vdx_path)
    save_png(d, png_path)
    if drawio_path:
        save_drawio(d, drawio_path)
