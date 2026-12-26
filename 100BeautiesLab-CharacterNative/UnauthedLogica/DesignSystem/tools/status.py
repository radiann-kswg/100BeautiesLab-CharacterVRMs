S={u:'配置済み' for u in '20 280 112 30 124 14 27 ID1'.split()}
S|={u:'配置済み' for u in '00 05 06 07 11 82 89 93 189 225 273 181 381 182 382 LE2 LR1 LR3'.split()}
S['LD1']='試作'
assert len(S)==27
