rod('Bearing',p+u*149,p+u*156,5.6,S,be=.8)
rod('Bearing seat',p+u*152,p+u*155,8.4,U,be=.6)
rod('Axle',p+u*148.4,p+u*153,2.3,B)
band('Buttress',a,44.6,90.5,149.4,173.85,U,4,18,18)
for lo,hi in [(90.5,93),(147.4,149.4)]: band('Skirting',a,44.55,lo,hi,174.73,S,2.2,18)
for da in [-15,15]:
    arch('Niche',a+da,9.65,81,62,39,174.45,S,1.55,True)
    arch('Inlay',a+da,7.85,79,61,43,174.82,A,1.37,True)
