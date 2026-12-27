"""Scan the linked variant without overwriting the independently scanned free joints."""
import survey,sys
from pathlib import Path
p=Path(__file__).resolve().parent/'Locked'
survey.here=p
survey.out=p
if __name__=='__main__':survey.whole(sys.argv[1],4)
