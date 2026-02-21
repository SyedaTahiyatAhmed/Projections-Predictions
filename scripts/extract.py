"""
PDF Table Extraction using OpenAI Vision API

Extracts tables from Nepal Census and Population Projection PDFs.
Converts PDF pages to images, sends to vision model, parses tables to CSV.
"""

import os
import base64
import json
import io
from pathlib import Path
import pypdfium2 as pdfium
from openai import OpenAI

# Configuration - Set your API key via environment variable
API_KEY = os.environ.get("OPENAI_API_KEY", "")
MODEL = "gpt-5.2"  # or your preferred vision model
BASE_DIR = Path(__file__).parent.parent


def pdf_to_images(pdf_path, output_dir, start_page=None, end_page=None):
    """Convert PDF pages to base64 encoded images."""
    pdf = pdfium.PdfDocument(pdf_path)
    images = []
    screenshots_dir = output_dir / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    start = (start_page - 1) if start_page else 0
    end = end_page if end_page else len(pdf)

    for i in range(start, min(end, len(pdf))):
        page = pdf[i]
        bitmap = page.render(scale=4)  # ~288 DPI
        pil_image = bitmap.to_pil()

        # Save screenshot
        pil_image.save(screenshots_dir / f"page_{i+1:03d}.png")

        # Convert to base64
        buffered = io.BytesIO()
        pil_image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        images.append((i + 1, img_str))

    return images


def extract_tables_from_image(client, base64_image, page_num):
    """Send image to OpenAI and get tables in CSV format."""
    prompt = """
    Identify all tables in this image from a demographic report.
    For each table found, provide:
    1. A short descriptive title/description of the table.
    2. The table content in CSV format.

    Format your response as a JSON object with a "tables" key containing a list of objects:
    {
      "tables": [
        {
          "description": "Table description here",
          "csv": "column1,column2\\nvalue1,value2"
        }
      ]
    }

    If no tables are found, return {"tables": []}.
    Only return the JSON. Do not include markdown code blocks or any other text.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                ]
            }],
            max_tokens=4096,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        data = json.loads(content)
        return data.get("tables", []) if isinstance(data, dict) else data
    except Exception as e:
        print(f"Error processing page {page_num}: {e}")
        return []


def extract_pdf(pdf_path, output_dir, start_page=None, end_page=None):
    """Main extraction function for a single PDF."""
    if not API_KEY:
        raise ValueError("Set OPENAI_API_KEY environment variable")

    client = OpenAI(api_key=API_KEY)
    output_dir = Path(output_dir)
    tables_dir = output_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    print(f"Converting PDF to images: {pdf_path}")
    images = pdf_to_images(pdf_path, output_dir, start_page, end_page)
    print(f"Total pages to process: {len(images)}")

    # Resume functionality
    processed_pages_path = output_dir / "processed_pages.json"
    processed_pages = set()
    if processed_pages_path.exists():
        with open(processed_pages_path, "r") as f:
            processed_pages = set(json.load(f))

    metadata_path = output_dir / "metadata.json"
    if metadata_path.exists():
        with open(metadata_path, "r") as f:
            all_metadata = json.load(f)
            table_idx = len(all_metadata) + 1
    else:
        all_metadata = []
        table_idx = 1

    for page_num, img_b64 in images:
        if page_num in processed_pages:
            print(f"Skipping page {page_num} (already processed)")
            continue

        print(f"Processing page {page_num}...")
        tables = extract_tables_from_image(client, img_b64, page_num)

        processed_pages.add(page_num)
        with open(processed_pages_path, "w") as f:
            json.dump(list(processed_pages), f)

        if not tables:
            print(f"  No tables found on page {page_num}")
            continue

        print(f"  Found {len(tables)} table(s)")

        for table in tables:
            description = table.get("description", "No description")
            csv_content = table.get("csv", "")

            if not csv_content.strip():
                continue

            filename = f"table_{table_idx:03d}_page{page_num}.csv"
            with open(tables_dir / filename, "w") as f:
                f.write(csv_content)

            all_metadata.append({
                "filename": filename,
                "page": page_num,
                "description": description,
                "table_number": table_idx
            })
            table_idx += 1
            print(f"    Saved: {filename}")

        with open(metadata_path, "w") as f:
            json.dump(all_metadata, f, indent=2)

    print(f"\nExtraction complete. {table_idx-1} tables extracted.")


def extract_census():
    """Extract tables from 2021 Census PDF (pages 99-150)."""
    pdf_path = BASE_DIR / "data/source/CensusReport2021.pdf"
    output_dir = BASE_DIR / "data/extracted/census_2021"
    extract_pdf(pdf_path, output_dir, start_page=99, end_page=150)


def extract_projections():
    """Extract tables from 2011 Projections PDF (all pages)."""
    pdf_path = BASE_DIR / "data/source/Nepal2011Projections.pdf"
    output_dir = BASE_DIR / "data/extracted/projections_2011"
    extract_pdf(pdf_path, output_dir)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python extract.py [census|projections|all]")
        sys.exit(1)

    target = sys.argv[1].lower()

    if target == "census":
        extract_census()
    elif target == "projections":
        extract_projections()
    elif target == "all":
        extract_census()
        extract_projections()
    else:
        print(f"Unknown target: {target}")
        print("Usage: python extract.py [census|projections|all]")
