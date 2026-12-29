select * from read_csv('data/statline/series.csv', all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
