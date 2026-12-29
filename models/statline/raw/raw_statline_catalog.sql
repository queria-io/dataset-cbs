select * from read_csv('data/statline/catalog.csv', all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
