from source import *
import survey
survey.here=folder
def current(n):return source(n) if n[0].isalpha() else folder/'Models'
if __name__=='__main__':
    n=sys.argv[1]
    survey.out=current(n)
    survey.whole(n,4)
