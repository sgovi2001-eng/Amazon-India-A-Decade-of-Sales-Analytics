"""Conservative repeatable cleaning and quality checks for the project dataset."""
from __future__ import annotations
import argparse, glob, json, os, re
from pathlib import Path
import numpy as np
import pandas as pd

BOOL_MAP={'true':True,'false':False,'yes':True,'no':False,'y':True,'n':False,'1':True,'0':False}
PRICE_COLS=['original_price_inr','discounted_price_inr','subtotal_inr','delivery_charges','final_amount_inr']

def money_to_number(series):
    return pd.to_numeric(series.astype('string').str.replace(r'[₹,\s]','',regex=True),errors='coerce')

def clean_boolean(series):
    return series.astype('string').str.strip().str.lower().map(BOOL_MAP).astype('boolean')

def normalize_category(series):
    raw=series.astype('string').str.strip()
    key=raw.str.lower().str.replace(r'\s+',' ',regex=True)
    aliases={'electronic':'Electronics','electronicss':'Electronics','electronics':'Electronics'}
    return key.map(aliases).fillna(raw.str.title())

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--data-dir',default=os.environ.get('AMAZON_DATA_DIR','Data'))
    ap.add_argument('--output-dir',default='output')
    args=ap.parse_args(); data=Path(args.data_dir); out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    files=sorted(glob.glob(str(data/'amazon_india_20*.csv')))
    if not files: raise SystemExit(f'No annual transaction files found in {data.resolve()}')
    frames=[]; by_file={}
    for p in files:
        frame=pd.read_csv(p,low_memory=False)
        frame['source_file']=Path(p).name
        by_file[Path(p).name]=len(frame); frames.append(frame)
    tx=pd.concat(frames,ignore_index=True)
    before=len(tx); dup_id=int(tx['transaction_id'].duplicated(keep=False).sum()) if 'transaction_id' in tx else None
    raw_date=tx['order_date'].astype('string').str.strip()
    slash=raw_date.str.extract(r'^(\d{1,2})/(\d{1,2})/(\d{4})$')
    slash_mask=slash.notna().all(axis=1)
    slash_first=pd.to_numeric(slash[0],errors='coerce')
    slash_second=pd.to_numeric(slash[1],errors='coerce')
    ambiguous_mask=slash_mask & slash_first.between(1,12) & slash_second.between(1,12)
    day_first_mask=slash_mask & slash_first.gt(12) & slash_second.between(1,12)
    month_first_mask=slash_mask & slash_second.gt(12) & slash_first.between(1,12)
    ambiguous_slash_dates=int(ambiguous_mask.sum())
    tx['order_date']=pd.to_datetime(raw_date,format='mixed',errors='coerce')
    # The raw data uses both DD/MM/YYYY and MM/DD/YYYY slash dates. Resolve
    # unambiguous rows from the value > 12; use month-first only for rows
    # where both leading values can be either a day or a month.
    tx.loc[day_first_mask,'order_date']=pd.to_datetime(raw_date.loc[day_first_mask],format='%d/%m/%Y',errors='coerce')
    tx.loc[month_first_mask|ambiguous_mask,'order_date']=pd.to_datetime(raw_date.loc[month_first_mask|ambiguous_mask],format='%m/%d/%Y',errors='coerce')
    if 'order_year' in tx:
        source_year=pd.to_numeric(tx['order_year'],errors='coerce')
        tx['source_order_year']=source_year
        tx['source_year_mismatch']=source_year.notna() & tx['order_date'].notna() & source_year.ne(tx['order_date'].dt.year)
    tx['order_year']=tx['order_date'].dt.year.astype('Int64')
    tx['order_month']=tx['order_date'].dt.month.astype('Int64')
    tx['order_quarter']=tx['order_date'].dt.quarter.astype('Int64')
    for c in PRICE_COLS:
        if c in tx: tx[c]=money_to_number(tx[c])
    for c in ['is_prime_member','is_prime_eligible','is_festival_sale']:
        if c in tx: tx[c]=clean_boolean(tx[c])
    if 'customer_rating' in tx:
        tx['customer_rating']=pd.to_numeric(tx.customer_rating.astype('string').str.extract(r'(\d+(?:\.\d+)?)',expand=False),errors='coerce')
    if 'delivery_days' in tx:
        vals=tx.delivery_days.astype('string').str.lower().str.strip()
        same=vals.str.contains('same',na=False); days=pd.to_numeric(vals.str.extract(r'(\d+(?:\.\d+)?)',expand=False),errors='coerce')
        tx['delivery_days']=days.mask(same,0).where(days.le(30)|same)
    if 'category' in tx: tx['category']=normalize_category(tx.category)
    for col in tx.select_dtypes(include=['object','string']).columns:
        tx[col]=tx[col].astype('string').str.strip()
    if 'customer_city' in tx:
        city=tx.customer_city.astype('string').str.lower().str.strip()
        city_alias={'bangalore':'Bengaluru','bengaluru':'Bengaluru','bombay':'Mumbai','mumbai':'Mumbai','new delhi':'Delhi','delhi':'Delhi','madras':'Chennai','chennai':'Chennai','calcutta':'Kolkata','kolkata':'Kolkata'}
        tx['customer_city']=city.map(city_alias).fillna(tx.customer_city.astype('string').str.title())
    if 'customer_state' in tx: tx['customer_state']=tx.customer_state.astype('string').str.title()
    if 'payment_method' in tx:
        payment=tx.payment_method.astype('string').str.lower().str.strip()
        payment_alias={'upi':'UPI','phonepe':'UPI','google pay':'UPI','googlepay':'UPI','gpay':'UPI','credit_card':'Credit Card','credit card':'Credit Card','cc':'Credit Card','debit_card':'Debit Card','debit card':'Debit Card','cash on delivery':'COD','c.o.d':'COD','cod':'COD','net banking':'Net Banking','netbanking':'Net Banking','wallet':'Wallet','bnpl':'BNPL'}
        tx['payment_method']=payment.map(payment_alias).fillna(tx.payment_method.astype('string').str.strip().str.title())
    if 'return_status' in tx: tx['return_status']=tx.return_status.astype('string').str.strip().str.title()
    festival_conflicts_before_policy=int((tx.is_festival_sale.eq(False)&tx.festival_name.notna()).sum()) if {'is_festival_sale','festival_name'}<=set(tx.columns) else None
    if 'festival_name' in tx and 'is_festival_sale' in tx:
        tx.loc[tx.is_festival_sale.eq(False),'festival_name']=pd.NA
    catalog_path=data/'amazon_india_products_catalog.csv'
    product_report={}
    if catalog_path.exists():
        products=pd.read_csv(catalog_path,low_memory=False)
        if 'category' in products: products['category']=normalize_category(products.category)
        if 'is_prime_eligible' in products: products['is_prime_eligible']=clean_boolean(products.is_prime_eligible)
        if 'base_price_2015' in products: products['base_price_2015']=money_to_number(products.base_price_2015)
        missing_ids=int((~tx.product_id.isin(products.product_id)).sum()) if {'product_id'}<=set(tx.columns)&set(products.columns) else None
        product_report={'catalog_rows':len(products),'catalog_duplicate_product_ids':int(products.product_id.duplicated().sum()),'transaction_rows_without_catalog_match':missing_ids}
        products_export=products.copy()
        for c in products_export.select_dtypes(include='boolean').columns:
            products_export[c]=products_export[c].map({True:1,False:0}).astype('Int64')
        products_export.to_csv(out/'products_cleaned.csv',index=False)
    else: products=pd.DataFrame(); product_report={'catalog_file_missing':str(catalog_path)}
    # Preserve one row per source transaction; identify duplicates instead of silently dropping them.
    amount=tx['final_amount_inr'] if 'final_amount_inr' in tx else pd.Series(dtype=float)
    q1,q3=amount.quantile([.25,.75]); iqr=q3-q1
    tx['amount_outlier_flag']=amount.lt(q1-1.5*iqr)|amount.gt(q3+1.5*iqr)
    tx_export=tx.copy()
    for c in tx_export.select_dtypes(include='boolean').columns:
        tx_export[c]=tx_export[c].map({True:1,False:0}).astype('Int64')
    tx_export.to_csv(out/'transactions_cleaned.csv',index=False)
    years=tx.order_year.value_counts(dropna=False).sort_index().rename_axis('year').reset_index(name='rows').to_dict('records')
    festival_conflicts=int((tx.is_festival_sale.eq(False)&tx.festival_name.notna()).sum()) if {'is_festival_sale','festival_name'}<=set(tx.columns) else None
    report={'input_files':by_file,'source_rows':before,'output_rows':len(tx),'slash_dates_day_first_inferred':int(day_first_mask.sum()),'slash_dates_month_first_unambiguous':int(month_first_mask.sum()),'ambiguous_slash_dates_month_first_assumed':ambiguous_slash_dates,'duplicate_transaction_id_rows':dup_id,'unparseable_order_dates':int(tx.order_date.isna().sum()),'source_year_mismatch_rows':int(tx.source_year_mismatch.sum()) if 'source_year_mismatch' in tx else None,'output_missing_cells':int(tx.isna().sum().sum()),'festival_flag_name_conflicts_before_policy':festival_conflicts_before_policy,'festival_flag_name_conflicts_after_policy':festival_conflicts,'category_values':tx.category.value_counts(dropna=False).to_dict() if 'category' in tx else {},'calendar_year_row_counts':years,'product_catalog':product_report,'amount_outlier_rows_flagged_not_removed':int(tx.amount_outlier_flag.sum()),'notes':['Slash-formatted dates include both DD/MM/YYYY and MM/DD/YYYY conventions. Unambiguous values are parsed from the component greater than 12; rows where both components are 1-12 are assigned month-first because their source convention cannot be determined from the value alone.','Missing values are preserved; no blanket median/mode imputation is applied.','Calendar fields are derived from order_date. Source year disagreements are retained as source_order_year/source_year_mismatch for investigation.','Festival names are nulled for rows explicitly marked non-festival.','Amount outliers are flagged and retained.','Review duplicate IDs, date disagreements, product matches, and source definitions before publishing metrics.']}
    (out/'quality_report.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
    print(json.dumps(report,indent=2,default=str))
if __name__=='__main__': main()

