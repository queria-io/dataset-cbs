select * from read_csv('data/statline/measures.csv', all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
