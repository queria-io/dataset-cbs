select * from read_csv('data/statline/categories.csv', all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
