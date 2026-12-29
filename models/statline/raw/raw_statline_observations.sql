select * from read_parquet('data/statline/parts/*/observations.parquet')
semi join read_csv('data/statline/selected.csv', header = true, all_varchar = true) using (table_id)
