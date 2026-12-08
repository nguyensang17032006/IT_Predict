import re, unicodedata
from html.parser import HTMLParser
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]
    def handle_data(self,data): self.parts.append(data)
    def handle_starttag(self,tag,attrs):
        if tag in {'p','br','div','li','ul','ol','h1','h2','h3'}: self.parts.append(' ')
    def handle_endtag(self,tag): self.handle_starttag(tag,[])
def clean_text(value):
    if not isinstance(value,str): return ''
    p=Parser(); p.feed(value); p.close()
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',''.join(p.parts))).strip()
