from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

SRC = Path("/Users/huangliangshuang/Desktop/EMIA4991/DerivBench_Presentation_v1.pptx")
OUT = Path("/Users/huangliangshuang/Desktop/EMIA4991/DerivBench_Presentation_v2.pptx")
SHOTS = Path("/tmp/deck_build/shots")

MAROON = RGBColor(0x7E, 0x10, 0x13); INK = RGBColor(0x1F,0x1F,0x1F)
GRAY = RGBColor(0x6B,0x6B,0x6B); LINE = RGBColor(0xD0,0xD0,0xD0)
WHITE = RGBColor(0xFF,0xFF,0xFF); FONT="Georgia"
W,H,ML = 13.333,7.5,0.85; CW = W-2*ML

prs = Presentation(str(SRC))
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
s = prs.slides.add_slide(prs.slide_layouts[6])

def tb(x,y,w,h,text,size=15,bold=False,color=INK,align=PP_ALIGN.LEFT,line=1.15):
    box = s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf = box.text_frame; tf.word_wrap=True
    for a in ("margin_left","margin_right","margin_top","margin_bottom"): setattr(tf,a,0)
    p = tf.paragraphs[0]; p.alignment=align; p.line_spacing=line
    r = p.add_run(); r.text=text; r.font.size=Pt(size); r.font.bold=bold
    r.font.name=FONT; r.font.color.rgb=color
    return box

def frame(x,y,w,h):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h))
    sh.shadow.inherit=False; sh.fill.background()
    sh.line.color.rgb=LINE; sh.line.width=Pt(0.75)

def fitted(img_path,x,y,maxw,maxh):
    iw,ih = Image.open(img_path).size; k=min(maxw/iw,maxh/ih); w,h=iw*k,ih*k
    px = x+(maxw-w)/2
    s.shapes.add_picture(str(img_path),Inches(px),Inches(y),Inches(w),Inches(h))
    frame(px,y,w,h)
    return h

# header
tb(ML,0.40,CW,0.30,"DEMONSTRATION",size=12,bold=True,color=MAROON)
tb(ML,0.68,CW,0.70,"Live demo: six views, one frozen snapshot",size=30)


gap=0.30; colw=(CW-2*gap)/3
cols=[
 (SHOTS/"shot1_overview.png","1  Overview",
  "280 tasks, 4,480 planned runs. Median MAPE is 0.0004% for the hosted pair; Llama sits at "
  "81-100% on Hedging and American."),
 (SHOTS/"shot2_separation.png","2  Separation at the ceiling",
  "12 of 30 Macro tasks disagree across five runs under DeepSeek against 13 under Doubao, "
  "but the worst single-run error is 857.7% against 0.062%."),
 (SHOTS/"shot3_audit.png","3  Audit: mac_0002",
  "Two of five runs price a 50 bp hike as 500 bp: r passes 0.0799 instead of 0.0349 and the "
  "answer moves from -0.1114 to -1.0665."),
]
y0=1.58
hs=[]
for i,(img,label,cap) in enumerate(cols):
    x = ML + i*(colw+gap)
    tb(x,y0,colw,0.30,label,size=14,bold=True,color=MAROON)
    hs.append(fitted(img,x,y0+0.34,colw,3.45))
capy = y0+0.34+max(hs)+0.16
for i,(img,label,cap) in enumerate(cols):
    x = ML + i*(colw+gap)
    tb(x,capy,colw,1.30,cap,size=13,color=GRAY,line=1.20)

# closing line
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(ML), Inches(6.42), Inches(CW), Inches(0.012))
ln.shadow.inherit=False; ln.fill.solid(); ln.fill.fore_color.rgb=LINE; ln.line.fill.background()
tb(ML,6.55,CW,0.42,"The demo is the reproducibility proof: separation and the mac_0002 audit are "
                   "re-derived on the spot from the same frozen logs.",size=14,color=INK)

tb(W-1.2,H-0.62,0.6,0.3,"6",size=13,color=GRAY,align=PP_ALIGN.RIGHT)

s.notes_slide.notes_text_frame.text = (
 "Everything on this slide is the live app, not a mock-up. The first view is coverage: 280 tasks "
 "and 4,480 planned runs, with median MAPE at 0.0004 percent for both hosted models, so the accuracy "
 "axis is exhausted. The second view is the separation layer: 12 of 30 Macro tasks disagree across "
 "five runs under DeepSeek against 13 under Doubao, but the worst DeepSeek single-run error is 857.7 "
 "percent against 0.062 percent for Doubao. The third view audits task mac_0002: two of five runs turn "
 "a 50 basis point hike into 500, and the answer moves from -0.1114 to -1.0665. The app runs offline "
 "from the frozen snapshot, so any number on the earlier slides can be reproduced in front of the examiners.")

# move to position 6 (after Task Suite, which is page 5)
lst = prs.slides._sldIdLst
ids = list(lst)
lst.remove(ids[-1]); lst.insert(5, ids[-1])

prs.save(str(OUT))
print("saved", OUT, "slides:", len(prs.slides))
for n,sl in enumerate(prs.slides,1):
    txt = " ".join(sh.text_frame.text.replace("\n"," ")[:60] for sh in sl.shapes
                   if sh.has_text_frame and sh.text_frame.text.strip())[:90]
    print(n, txt)
