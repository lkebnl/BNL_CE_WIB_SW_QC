"""
Convert the pop-up slide PDF into PNGs used by the pop-up windows.

Each page is saved as output_pngs/<page>.png (1.png, 2.png, ...), so the page
number in the PDF is the image number used in CTS_Patch_Panel_top.py.

Usage (from any directory):
    python3 GUI/slides_converter.py [pdf_file]
Needs: pip install pdf2image, and poppler (pdftoppm) installed.
"""
import glob
import os
import sys
from pdf2image import convert_from_path

HERE = os.path.dirname(os.path.abspath(__file__))
pdf_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "CRP_Patch_Panel_CTS_QC_popup_v5.pdf")
output_dir = os.path.join(HERE, "output_pngs")
os.makedirs(output_dir, exist_ok=True)

# Remove PNGs from an older PDF so no stale page is left behind
for f in glob.glob(os.path.join(output_dir, "*.png")):
    os.remove(f)

# 2000 px wide (same size as before); the pop-up rescales to the screen anyway
pages = convert_from_path(pdf_path, size=(2000, None))

for i, page in enumerate(pages, start=1):
    page.save(os.path.join(output_dir, f"{i}.png"), "PNG")

print(f"Converted {len(pages)} pages of {os.path.basename(pdf_path)} to 1.png ... {len(pages)}.png in '{output_dir}'")
