"""Package actual browser captures as 16:9 pitch slides; no application/runtime dependency."""
from pathlib import Path
import json,zipfile
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from PIL import Image
import fitz
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'docs/pitch/2026-12-05';source=json.loads((folder/'captures.json').read_text());slides=source['slides']
output=folder/'SmartClamp-Pitch-Screenshots.pdf';width,height=1920,1080
pdf=canvas.Canvas(str(output),pagesize=(width,height),pageCompression=1)
pdf.setTitle('SmartClamp - Product Screenshots');pdf.setAuthor('SmartClamp');pdf.setSubject('Actual browser screenshots of the isolated QA product walkthrough; not physical-device or payment evidence.')
forest=HexColor('#214b3f');muted=HexColor('#53675c');base=HexColor('#f4f7f1')
def image_fit(relative,x,y,w,h):
 path=folder/relative
 with Image.open(path) as im:iw,ih=im.size
 factor=min(w/iw,h/ih);dw,dh=iw*factor,ih*factor
 pdf.drawImage(ImageReader(str(path)),x+(w-dw)/2,y+(h-dh)/2,dw,dh,mask='auto')
for index,slide in enumerate(slides,1):
 pdf.setFillColor(base);pdf.rect(0,0,width,height,stroke=0,fill=1)
 image_fit('screenshots/brand.png',80,985,224,55)
 pdf.setFillColor(muted);pdf.setFont('Helvetica',18);pdf.drawRightString(1840,1007,f'{index:02d} / {len(slides):02d}')
 pdf.setFillColor(forest);pdf.setFont('Helvetica-Bold',39);pdf.drawString(80,922,slide['title'])
 pdf.setFillColor(muted);pdf.setFont('Helvetica',21);pdf.drawString(80,880,slide['caption'])
 images=slide['images'];labels=slide.get('labels',[])
 if len(images)==1:image_fit(images[0],80,108,1760,735)
 else:
  with Image.open(folder/images[0]) as im:ratio=im.width/im.height
  if ratio>2.2:
   for i,relative in enumerate(images):
    top=842-i*365;pdf.setFillColor(forest);pdf.setFont('Helvetica-Bold',20);pdf.drawString(340,top,labels[i]);image_fit(relative,240,top-337,1440,315)
  else:
   pdf.setFillColor(forest);pdf.setFont('Helvetica-Bold',20)
   for i,relative in enumerate(images):
    pdf.drawCentredString(700+i*520,831,labels[i]);image_fit(relative,480+i*520,110,440,700)
 pdf.setFillColor(muted);pdf.setFont('Helvetica',16);pdf.drawString(80,47,'Isolated QA | Sample data; no real charges or hardware actions.')
 pdf.drawRightString(1840,47,'SmartClamp | 5 December 2026')
 pdf.showPage()
pdf.save()
page_folder=folder/'slides';page_folder.mkdir(exist_ok=True)
with fitz.open(output) as document:
 assert len(document)==len(slides)
 for number,page in enumerate(document,1):
  assert slides[number-1]['title'] in page.get_text()
  page.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False).save(page_folder/f'{number:02d}.png')
with zipfile.ZipFile(folder/'SmartClamp-Presentation-Slides.zip','w',zipfile.ZIP_DEFLATED) as archive:
 for path in sorted(page_folder.glob('*.png')):archive.write(path,'SmartClamp-Slides/'+path.name)
(folder/'README.md').write_text('''# SmartClamp pitch screenshots - 5 December 2026

- **SmartClamp-Pitch-Screenshots.pdf**: landscape 16:9 pages, ready to import into a presentation.
- **SmartClamp-Presentation-Slides.zip**: the same pages as 1920x1080 PNGs for PowerPoint, Keynote or Canva.
- **screenshots/** and **captures.json**: original actual browser captures and source metadata.

These screenshots come from the functioning isolated `/demo` walkthrough. The sample-data and no-real-hardware/payment disclosure remains on every slide. Cropped regions preserve the actual rendered UI; no generated UI or fabricated production account is used. The power feedback shown is explicitly injected QA feedback, not a signed hardware receipt. Tariffs and balances in this walkthrough are illustrative, not approved launch prices or actual customer transactions.

This is a screenshot pack, not a completed investment deck or evidence of physical production qualification. Production hardware adapters, commissioning and external provider acceptance remain separate work.

Rebuild: run `tools/capture_pitch_screenshots.mjs` against the current local frontend, then `python3 tools/build_pitch_pdf.py`. The document build uses ReportLab, Pillow and PyMuPDF installed in the tooling environment; they are not application dependencies.
''')
print(f'Created {len(slides)} presentation pages: {output}')
print(f'PDF: {output.stat().st_size:,} bytes; slides ZIP: {(folder/"SmartClamp-Presentation-Slides.zip").stat().st_size:,} bytes')
