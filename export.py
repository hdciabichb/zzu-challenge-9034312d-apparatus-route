"""Export an SVG next to its source. Usage: python3 export.py figure.svg [dpi]."""
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET


def export(svg, dpi=300, notes=()):
    svg = Path(svg).resolve()
    raw = svg.read_bytes()
    root = ET.fromstring(raw)
    report = dict(source=svg.name, sha256=hashlib.sha256(raw).hexdigest(),
                  svg_size=[root.get(k) for k in ('width', 'height', 'viewBox')],
                  dpi_requested=dpi, warnings=list(notes), files={})
    try:
        import pymupdf as mu
    except (ImportError, OSError):
        try:
            import fitz as mu
        except (ImportError, OSError):
            mu = None

    def inkscape(pdf, png):
        for dest in (pdf, png):
            subprocess.run(['inkscape', str(svg), '--export-filename=' + str(dest),
                            '--export-dpi=' + str(dpi), '--export-area-page'],
                           check=True, timeout=75)

    def mupdf(pdf, png):
        if b'stroke-dasharray' in raw or b'marker-end' in raw:
            report['warnings'].append('MuPDF may omit dashes or markers. Inspect the rendered lines.')
        with mu.open(stream=raw, filetype='svg') as src:
            doc = mu.open(stream=src.convert_to_pdf(), filetype='pdf')
        with doc:
            doc[0].get_pixmap(dpi=dpi).save(str(png))
            try:
                doc.subset_fonts()
            except Exception as err:
                report['warnings'].append(str(err))
            doc.save(str(pdf), garbage=4, deflate=True)

    def cairo(pdf, png):
        import cairosvg
        cairosvg.svg2pdf(url=str(svg), write_to=str(pdf))
        cairosvg.svg2png(url=str(svg), write_to=str(png), scale=dpi/96)

    engines = []
    if shutil.which('inkscape'):
        engines.append(inkscape)
    if mu is not None:
        engines.append(mupdf)
    engines.append(cairo)
    for render in engines:
        with tempfile.TemporaryDirectory(dir=svg.parent) as td:
            pdf, png = [Path(td) / ('plot.' + ext) for ext in ('pdf', 'png')]
            try:
                render(pdf, png)
            except Exception as err:
                report['warnings'].append(f'{render.__name__}: {err}')
            for file, magic in ((pdf, b'%PDF-'), (png, b'\x89PNG\r\n\x1a\n')):
                if not file.exists() or not file.read_bytes().startswith(magic):
                    continue
                dst = svg.with_suffix(file.suffix)
                file.replace(dst)
                report['files'][dst.name] = dict(bytes=dst.stat().st_size, engine=render.__name__)
            if len(report['files']) == 2:
                break
    if len(report['files']) != 2:
        report['warnings'].append('Incomplete export. Only files listed here belong to this run.')
    png, pdf = svg.with_suffix('.png'), svg.with_suffix('.pdf')
    if png.name in report['files']:
        with png.open('rb') as stream:
            report['png_px'] = struct.unpack('>II', stream.read(24)[16:24])
    if mu and pdf.name in report['files']:
        try:
            with mu.open(str(pdf)) as doc:
                page = doc[0]
                report['pdf_mm'] = [round(x*25.4/72, 2) for x in (page.rect.width, page.rect.height)]
                report['fonts'] = {f[3]: bool(doc.extract_font(f[0])[-1]) for f in page.get_fonts()}
                report['pdf_paths'] = len(page.get_drawings())
                if 'png_px' in report:
                    report['effective_dpi'] = [round(px*72/pt, 1) for px, pt in
                                               zip(report['png_px'], (page.rect.width, page.rect.height))]
        except Exception as err:
            report['warnings'].append(f'PDF inspection: {err}')
    result = json.dumps(report, ensure_ascii=False, indent=2)
    svg.with_suffix('.render.json').write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    export(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300)
