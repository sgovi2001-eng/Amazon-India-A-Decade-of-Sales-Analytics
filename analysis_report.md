# Analysis Report

## Project objective

Analyze the supplied Amazon India transaction and product files for sales and operations patterns from 2015 through 2025. This report summarizes the data provided with the assignment. Its provenance is not documented in the project files, so the findings should not be treated as independently verified Amazon corporate results.

## Data scope and fit to the brief

The pipeline reads 11 annual transaction files and the product catalog. It regenerated 1,127,609 transaction rows and 2,004 catalog rows. The source transactions have 34 fields; the cleaned transaction output has 38 fields after four calendar/source-quality fields are added. The catalog has 11 fields.

The catalog contains only Electronics across all 2,004 products and 29 brands. Transaction rows contain 1,127,391 Electronics records and 218 Electronics & Accessories records. This differs from the project guide's broader category and brand scope, so cross-category analysis requested by the guide cannot be meaningfully completed from these files. Ask the evaluator whether this supplied dataset version is acceptable if the rubric requires broad category comparisons.

## Data quality and processing

- All 1,127,609 source transaction rows are preserved; no duplicate transaction IDs were found.
- All dates parsed, and all parsed calendar years match the source `order_year`.
- The slash-formatted dates use both `DD/MM/YYYY` and `MM/DD/YYYY` conventions. The pipeline infers unambiguous rows from the component greater than 12: 24,757 day-first and 16,466 month-first values. For 26,670 ambiguous values, where both components are 1–12, it uses a stated month-first assumption because the row itself cannot disambiguate the date.
- All transaction product IDs match the catalog; the catalog has no duplicate product IDs.
- Festival names are blanked for rows marked non-festival. No flag/name conflicts remain after this rule.
- 67,576 amount outliers are flagged for review and retained. Rows with missing source values are retained; there is no blanket mode or median imputation.

See `output/quality_report.json` for the complete run-level details.

## Metric definitions

- **Orders:** distinct transaction IDs.
- **Delivered sales:** sum of `final_amount_inr` for rows marked Delivered. Returned and cancelled values are not included in this KPI.
- **Average order value:** delivered sales divided by distinct delivered orders.
- **Return rate:** returned order count divided by delivered plus returned order count; cancellations are excluded.
- Sales are revenue values, not profit. The source does not include cost of goods sold or operating costs.

## Findings in the supplied data

- The data covers January 1, 2015 through December 31, 2025. Delivered sales peak in 2020 at ₹1,086.2 crore, then decline to ₹352.0 crore in 2025. The supplied files do not explain why.
- Total delivered sales are ₹7,032.9 crore across 1,022,431 delivered orders. Average delivered order value is approximately ₹68,786.
- 79,125 orders are marked Returned. The return rate under the definition above is 7.18%.
- UPI is the largest payment method by total transaction count (384,228), followed by COD (322,831). This is descriptive and does not explain customer choice.
- The dataset is overwhelmingly Electronics, so category comparisons are not decision-useful.

### Delivered sales by year

| Year | Delivered sales (INR crore) |
|---:|---:|
| 2015 | 195.5 |
| 2016 | 330.3 |
| 2017 | 504.3 |
| 2018 | 662.7 |
| 2019 | 788.3 |
| 2020 | 1,086.2 |
| 2021 | 1,006.4 |
| 2022 | 778.4 |
| 2023 | 703.9 |
| 2024 | 624.9 |
| 2025 | 352.0 |

## Recommendations

1. Confirm with the evaluator that the supplied single-category catalog is the intended dataset for this assignment.
2. Treat month-level and festival-season findings as provisional for the 26,670 ambiguous slash dates unless the source's date convention can be confirmed.
3. Investigate the post-2020 decline with the data provider; do not attribute a cause from these files alone.
4. Review return patterns by product, state, delivery type, and payment method before proposing interventions.
5. Request cost/COGS data if the assignment expects profit or margin analysis.

## Submission checklist

- [x] Repeatable Python cleaning pipeline and machine-readable quality report
- [x] Cleaned transaction and product CSV outputs
- [x] EDA notebook with analysis tables and charts
- [x] Streamlit dashboard source; locally launched and visually checked
- [x] MySQL schema and analytical query scripts
- [x] README, requirements, and complete data dictionary
- [x] Dataset scope and unresolved assumptions documented
- [ ] External confirmation that this dataset version meets the evaluator's rubric
- [ ] MySQL import/query run on the evaluator's database environment, if required by the rubric
