from factory import *
from capture import Capture
class Source:
    name=tag
    def __truediv__(self,name):return out/name
def load():
    return Capture(Source())

