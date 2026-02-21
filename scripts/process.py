"""
Data Processing for Nepal Census Analysis

Handles cleaning, merging, and joining of census and projection data.
"""

import pandas as pd
import json
import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

# District spelling variations (projection name -> census name)
DISTRICT_SPELLING_MAP = {
    'Sindhupalchowk': 'Sindhupalchok',
    'Kavrepalanchowk': 'Kavrepalanchok',
    'Makawanpur': 'Makwanpur',
    'Illam': 'Ilam',
    'Aachham': 'Achham',
    'Tehrathum': 'Terhathum',
    'Nawalparasi': 'Nawalparasi (East)',
    'Rukum': 'Rukum (East)',
    'Dhanusha': 'Dhanusa',
    'Chitwan': 'Chitawan',
    'Tanahun': 'Tanahu',
    'Dailekha': 'Dailekh',
}


def clean_num(val):
    """Convert value to integer, handling strings with commas."""
    if pd.isna(val):
        return 0
    if isinstance(val, str):
        val = re.sub(r'[^\d]', '', val)
        return int(val) if val else 0
    return int(val)


def aggregate_80_plus(df, total_col, male_col, female_col):
    """Combine 80+ age groups into single category."""
    age_groups = ['80-84 Yrs.', '85-89 Yrs.', '90-94 Yrs.', '95+ Yrs.']
    df_80_plus = df[df['Age'].isin(age_groups)]
    summed = df_80_plus.sum(numeric_only=True)

    new_row = pd.DataFrame([{
        'Age': '80+ Yrs.',
        total_col: summed[total_col],
        male_col: summed[male_col],
        female_col: summed[female_col]
    }])

    df_cleaned = df[~df['Age'].isin(age_groups)].copy()
    return pd.concat([df_cleaned, new_row], ignore_index=True)


def merge_age_data():
    """
    Merge census and projection data by age group.
    Creates whole_dataset.csv with total, urban, and gender breakdowns.
    """
    proj_dir = BASE_DIR / "data/processed"
    census_dir = BASE_DIR / "data/extracted/census_2021/tables"
    output_path = BASE_DIR / "data/final/whole_dataset.csv"

    # Load projection data
    df_proj = pd.read_csv(proj_dir / "pop_by_age_medium.csv")
    df_proj.columns = ['Age', 'Total_Proj', 'Male_Proj', 'Female_Proj']

    df_urban_proj = pd.read_csv(proj_dir / "urban_pop_by_age_medium.csv")
    df_urban_proj.columns = ['Age', 'Total_Urban_Proj', 'Male_Urban_Proj', 'Female_Urban_Proj']

    # Load census data
    df_census = pd.read_csv(census_dir / "table_001_page99.csv")
    cols_to_drop = [col for col in df_census.columns if 'Percent' in col]
    df_census = df_census.drop(columns=cols_to_drop, errors='ignore')
    df_census.columns = ['Age', 'Total_Census', 'Male_Census', 'Female_Census']

    df_urban_census = pd.read_csv(census_dir / "urban_census.csv")
    df_urban_census.columns = ['Age', 'Total_Urban_Census', 'Male_Urban_Census', 'Female_Urban_Census']
    df_urban_census['Age'] = df_urban_census['Age'].apply(
        lambda x: x + '.' if 'Yrs' in str(x) and not str(x).endswith('.') else x
    )

    # Aggregate 80+ age groups
    df_census = aggregate_80_plus(df_census, 'Total_Census', 'Male_Census', 'Female_Census')
    df_urban_census = aggregate_80_plus(df_urban_census, 'Total_Urban_Census', 'Male_Urban_Census', 'Female_Urban_Census')

    # Merge all datasets
    df = pd.merge(df_proj, df_census, on='Age', how='inner')
    df = pd.merge(df, df_urban_proj, on='Age', how='inner')
    df = pd.merge(df, df_urban_census, on='Age', how='inner')

    # Reorder columns
    cols = [
        'Age',
        'Total_Census', 'Total_Proj', 'Total_Urban_Census', 'Total_Urban_Proj',
        'Male_Census', 'Male_Proj', 'Male_Urban_Census', 'Male_Urban_Proj',
        'Female_Census', 'Female_Proj', 'Female_Urban_Census', 'Female_Urban_Proj'
    ]
    df = df[cols]

    # Rename Census to Actual
    df.columns = [col.replace('Census', 'Actual') for col in df.columns]

    # Add percentage difference columns
    df['Total_Pct_Diff'] = ((df['Total_Actual'] - df['Total_Proj']) / df['Total_Proj'] * 100).round(2)
    df['Total_Urban_Pct_Diff'] = ((df['Total_Urban_Actual'] - df['Total_Urban_Proj']) / df['Total_Urban_Proj'] * 100).round(2)
    df['Male_Pct_Diff'] = ((df['Male_Actual'] - df['Male_Proj']) / df['Male_Proj'] * 100).round(2)
    df['Male_Urban_Pct_Diff'] = ((df['Male_Urban_Actual'] - df['Male_Urban_Proj']) / df['Male_Urban_Proj'] * 100).round(2)
    df['Female_Pct_Diff'] = ((df['Female_Actual'] - df['Female_Proj']) / df['Female_Proj'] * 100).round(2)
    df['Female_Urban_Pct_Diff'] = ((df['Female_Urban_Actual'] - df['Female_Urban_Proj']) / df['Female_Urban_Proj'] * 100).round(2)

    os.makedirs(output_path.parent, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")
    print(f"Shape: {df.shape}")


def compile_district_data():
    """
    Extract district-level population from census tables.
    Creates district_data.csv from raw extracted tables.
    """
    census_dir = BASE_DIR / "data/extracted/census_2021"
    tables_dir = census_dir / "tables"
    proj_path = BASE_DIR / "data/processed/pop_by_district_medium.csv"
    output_path = BASE_DIR / "data/final/district_data.csv"

    with open(census_dir / "metadata.json", "r") as f:
        metadata = json.load(f)

    df_districts = pd.read_csv(proj_path)
    all_districts = sorted(df_districts['Area'].tolist())

    def get_district_match(text):
        if not text:
            return None
        text_lower = text.lower()

        # Check spelling map first
        for proj_name, census_name in DISTRICT_SPELLING_MAP.items():
            if census_name.lower() in text_lower:
                return proj_name

        # Check direct match
        for d in all_districts:
            if d.lower() in text_lower:
                return d
        return None

    # Map files to districts
    file_to_district = {}
    for entry in metadata:
        district = get_district_match(entry.get('description', ''))
        if district:
            file_to_district[entry['filename']] = district

    districts_data = []

    # Extract from metadata-matched files
    for filename, district in file_to_district.items():
        try:
            df = pd.read_csv(tables_dir / filename)
        except Exception:
            continue

        for _, row in df.iterrows():
            row_values = [str(v) for v in row.values]
            row_text = " ".join(row_values)

            if 'All Ages' in row_text:
                nums = [clean_num(v) for v in row_values if clean_num(v) > 1000]
                if len(nums) >= 3:
                    districts_data.append({
                        'District': district,
                        'Total': nums[0],
                        'Male': nums[1],
                        'Female': nums[2]
                    })

    # Aggressive search on all files
    for filename in os.listdir(tables_dir):
        if not filename.endswith('.csv'):
            continue
        try:
            df = pd.read_csv(tables_dir / filename)
        except Exception:
            continue

        for _, row in df.iterrows():
            row_values = [str(v) for v in row.values]
            row_text = " ".join(row_values)

            if 'All Ages' in row_text:
                district = get_district_match(row_text)
                if district:
                    nums = [clean_num(v) for v in row_values if clean_num(v) > 1000]
                    if len(nums) >= 3:
                        districts_data.append({
                            'District': district,
                            'Total': nums[0],
                            'Male': nums[1],
                            'Female': nums[2]
                        })

    df_results = pd.DataFrame(districts_data)
    df_results = df_results[df_results['Total'] > 5000]
    df_final = df_results.sort_values('Total', ascending=False).drop_duplicates(subset=['District'], keep='first')
    df_final = df_final.sort_values('District')[['District', 'Total', 'Male', 'Female']]

    missing = set(all_districts) - set(df_final['District'].tolist())
    if missing:
        print(f"Warning: Missing districts: {missing}")
    else:
        print("All 77 districts extracted.")

    os.makedirs(output_path.parent, exist_ok=True)
    df_final.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")


def join_district_data():
    """
    Join census and projection district data.
    Creates district_joined.csv for comparison analysis.
    """
    census_path = BASE_DIR / "data/final/district_data.csv"
    proj_path = BASE_DIR / "data/processed/pop_by_district_medium.csv"
    output_path = BASE_DIR / "data/final/district_joined.csv"

    df_census = pd.read_csv(census_path)
    df_proj = pd.read_csv(proj_path)

    df_census = df_census.rename(columns={
        'Total': 'Total_Census',
        'Male': 'Male_Census',
        'Female': 'Female_Census'
    })

    df_proj = df_proj.rename(columns={
        'Area': 'District',
        'Total': 'Total_Projection',
        'Male': 'Male_Projection',
        'Female': 'Female_Projection'
    })

    df_joined = pd.merge(df_census, df_proj, on='District', how='outer')
    df_joined = df_joined[[
        'District',
        'Total_Census', 'Total_Projection',
        'Male_Census', 'Male_Projection',
        'Female_Census', 'Female_Projection'
    ]]

    # Rename Census to Actual
    df_joined.columns = [col.replace('Census', 'Actual') for col in df_joined.columns]

    # Add percentage difference columns (relative to actual)
    df_joined['Total_Pct_Diff'] = ((df_joined['Total_Actual'] - df_joined['Total_Projection']) / df_joined['Total_Actual'] * 100).round(2)
    df_joined['Male_Pct_Diff'] = ((df_joined['Male_Actual'] - df_joined['Male_Projection']) / df_joined['Male_Actual'] * 100).round(2)
    df_joined['Female_Pct_Diff'] = ((df_joined['Female_Actual'] - df_joined['Female_Projection']) / df_joined['Female_Actual'] * 100).round(2)

    df_joined.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")

    missing_census = df_joined[df_joined['Total_Census'].isna()]['District'].tolist()
    missing_proj = df_joined[df_joined['Total_Projection'].isna()]['District'].tolist()

    if missing_census:
        print(f"Missing in census: {missing_census}")
    if missing_proj:
        print(f"Missing in projection: {missing_proj}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python process.py [age|district|join|all]")
        sys.exit(1)

    target = sys.argv[1].lower()

    if target == "age":
        merge_age_data()
    elif target == "district":
        compile_district_data()
    elif target == "join":
        join_district_data()
    elif target == "all":
        merge_age_data()
        compile_district_data()
        join_district_data()
    else:
        print(f"Unknown target: {target}")
        print("Usage: python process.py [age|district|join|all]")
