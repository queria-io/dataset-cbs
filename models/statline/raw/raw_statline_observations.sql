select * from read_csv('data/statline/observations.csv', all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
