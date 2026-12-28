from build30 import *
ROOT=Path(__file__).resolve().parent
fleet.HERE=ROOT
fleet.run('30','After')
j=read(ROOT/'After/30.json')
for a,b,hit in j['hits']:
 if a in (175,177,214,216) or b in (175,177,214,216) or b>=370 or a>=370 or a in (119,121) or b in (119,121):print(j['names'][a],j['names'][b],hit[:4])
