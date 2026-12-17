# SQL handoff

The supplied dashboard reads the cleaned CSV directly and does not require MySQL. These SQL files provide the relational database submission component.

1. Run `schema.sql` with MySQL 8+.
2. Import `output/products_cleaned.csv` into `products` first, followed by `output/transactions_cleaned.csv` into `transactions`.
3. Map blank CSV values to SQL `NULL`; retain blank festival names as NULL. Boolean columns are exported as `1`/`0` for database compatibility.
4. Run the examples in `queries.sql`. For formal evaluation, capture query output or screenshots in the configured MySQL environment.

The SQL schema and query files are provided, but import execution requires a MySQL server and local CSV import settings.

