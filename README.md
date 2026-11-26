# Assembly3D AI — KONSTRUNDA project

This is a custom step-by-step 3D assembly viewer based on the uploaded IKEA KONSTRUNDA manual AA-2617529-2 (20 pages, 19 assembly steps).

## Included
- Interactive 3D preview with orbit, pan and zoom.
- 19-step instruction navigator.
- Exploded 3D view.
- Component list with editable external dimensions.
- Hardware inventory transcribed from page 3.
- STEP assembly and exploded STEP export.
- Per-component STL export and exploded STL where supported.
- Dockerfile and requirements.

## Run
Requires Python 3.11.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Docker
```bash
docker build -t konstrunda-assembly3d .
docker run --rm -p 8501:8501 konstrunda-assembly3d
```

## Critical accuracy limitation
The supplied instruction PDF does not contain complete manufacturing dimensions or fully dimensioned part drawings. The initial 400 x 400 x 450 mm dimensions and panel construction are editable visual assumptions. The CAD exports are concept geometry only, not verified IKEA geometry. Measure the physical product or obtain dimensioned drawings before manufacturing or relying on fit, strength or safety.
