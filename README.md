# Documentation

Comparing Nepal's 2021 Census results against 2011 population projections for 2021 (medium variant).

## Disclaimers

The data parsing for districts census data was not 100% accurate. I manually checked the data for all 75 districts and updated the final file with the correct values. If you reproduce the data extraction using the python scripts, your data might slightly vary due to the the manual corrections. 

The Male and Female numbers in `district_joined.csv` could have errors, I did not manually verify these. However we don't use these in the analysis done yet. TODO: Manually correct these. 

## Methodology

1. Extracted data from pdfs using `gpt.5-2` vision to csv files. In `scripts/extract.py`
2. Processed data using a python script to the schema evident in `data/final`.
3. Analyzed the data using an R script `analysis.R`

--------

## Directory Structure

```
nepal-census/
├── scripts/
│   ├── extract.py      # PDF → CSV extraction using OpenAI Vision
│   └── process.py      # Data cleaning, merging, joining
├── data/
│   ├── source/         # Original PDFs
│   ├── extracted/      # Raw extracted tables + screenshots
│   │   ├── census_2021/
│   │   └── projections_2011/
│   ├── processed/      # Cleaned projection data (7 CSVs)
│   └── final/          # Merged analysis-ready datasets
├── plots/              # Generated visualizations
├── analysis.R          # R script for data visualization
```

## Data Files

These are the final data for export/research.

**Final datasets** (`data/final/`):
- `whole_dataset(age,gender).csv` - Age-by-sex comparison (census vs projection, total & urban)
- `district_joined.csv` - 77 districts with census & projection data
- `belt_data.csv` - Mountain/Hill/Terai ecological belt comparison

## Scripts

### Extract (PDF → CSV)
```bash
export OPENAI_API_KEY="your-key"       # You can populate the .env file

python scripts/extract.py census       # Census PDF (pages 99-150)
python scripts/extract.py projections  # Projections PDF (all pages)
```

### Process (Clean & Merge)
```bash
python scripts/process.py age       # Merge age data → whole_dataset.csv
python scripts/process.py district  # Compile district data from census
python scripts/process.py join      # Join census + projection districts
python scripts/process.py all       # Run all processing
```

### Analysis and Visualization (R)
```bash
Rscript analysis.R
```

Generates plots in `plots/`:
- `population_pyramid.png` - Age-sex pyramid from census data
- `district_comparison.png` - Top 20 districts: actual vs projected
- `belt_comparison.png` - Mountain/Hill/Tarai comparison
- `pie_chart_percent_error.png` - Population share by top 5 districts with largest projection error
- `district_error_distribution.png` - Distribution of relative projection error across all districts
- `age_error_distribution.png` - Distribution of relative projection error across all age groups

**Requirements:** `ggplot2`, `dplyr`, `tidyr`, `gridExtra`

## Data Sources

- **CensusReport2021.pdf** - Nepal 2021 Census (CBS)
- **Nepal2011Projections.pdf** - 2011-2031 Population Projections (CBS)
