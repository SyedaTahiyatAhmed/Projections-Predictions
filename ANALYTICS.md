# Analytics Reference

## Data Processing (`scripts/process.py`)

### Percentage Difference Columns

All percentage differences measure how much the actual census differs from the projection, relative to the actual value:

```
Pct_Diff = (Actual - Projection) / Actual × 100
```

| Column | Formula |
|--------|---------|
| `Total_Pct_Diff` | `(Total_Actual - Total_Projection) / Total_Actual × 100` |
| `Male_Pct_Diff` | `(Male_Actual - Male_Projection) / Male_Actual × 100` |
| `Female_Pct_Diff` | `(Female_Actual - Female_Projection) / Female_Actual × 100` |

**Interpretation:** Positive values mean census counted more people than projected; negative means fewer.

### Age Group Aggregation

Age groups 80-84, 85-89, 90-94, and 95+ are combined into a single "80+ Yrs." category.

---

## Visualizations (`analysis.R`)

### 1. Population Pyramid (`population_pyramid.png`)
- **Bars:** Actual census data by age group and gender
- **Lines:** Projected values overlaid for comparison
- **Units:** Population in millions

### 2. District Comparison (`district_comparison.png`)
- Top 20 districts by population
- Side-by-side bars: Actual vs Projection

### 3. Belt Comparison (`belt_comparison.png`)
- Geographic belts (Mountain, Hill, Terai)
- Side-by-side bars: Actual vs Projection

### 4. Pie Charts (`pie_chart_percent_error.png`)
- Top 5 districts by **absolute error**
- Absolute Error = `|Total_Actual - Total_Projection|`
- Shows each district's share of total population

### 5. District Error Distribution (`district_error_distribution.png`)
- Histogram + density curve of relative projection error across all 77 districts
- **Relative Error** = `(Projection - Actual) / Actual × 100`
- Positive = over-projected; Negative = under-projected

### 6. Age Error Distribution (`age_error_distribution.png`)
- Same formula as above, applied to age groups
- **Relative Error** = `(Projection - Actual) / Actual × 100`

---

## Output Files

| File | Description |
|------|-------------|
| `data/final/whole_dataset(age,gender).csv` | Age-group level data with actual, projection, and urban breakdowns |
| `data/final/district_joined.csv` | District-level actual vs projection with percentage differences |
| `data/final/belt_data.csv` | Geographic belt aggregations |
