import argparse
from pathlib import Path

import pypdfium2 as pdfium


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_pdf")
    parser.add_argument("output_dir")
    parser.add_argument("--scale", type=float, default=1.8)
    args = parser.parse_args()

    input_pdf = Path(args.input_pdf).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    pdf = pdfium.PdfDocument(input_pdf)
    for index in range(len(pdf)):
        page = pdf[index]
        bitmap = page.render(scale=args.scale)
        image = bitmap.to_pil()
        image.save(output_dir / f"page-{index + 1}.png")
        page.close()
    pdf.close()
    print(f"Rendered {len(list(output_dir.glob('page-*.png')))} pages")


if __name__ == "__main__":
    main()
