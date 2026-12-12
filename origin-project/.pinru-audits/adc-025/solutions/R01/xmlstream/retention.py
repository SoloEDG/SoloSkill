from xml.sax.saxutils import escape,quoteattr
class Retention:
    """Own compact UTF-8 candidate buffers; nested roots retain separate copies."""
    def __init__(self):self.active={};self.bytes_live=0;self.peak_bytes=0
    def _append(self,key,text):
        encoded=text.encode();self.active[key].extend(encoded);self.bytes_live+=len(encoded);self.peak_bytes=max(self.peak_bytes,self.bytes_live)
    def start(self,frame,attrs,scope,selected):
        for key in tuple(self.active):self._append(key,'<'+frame.raw_name+''.join(' '+k+'='+quoteattr(v) for k,v in attrs.items())+'>')
        if selected:
            copied=dict(attrs)
            for prefix,uri in scope.items():
                if prefix=='xml':continue
                copied['xmlns'+(':'+prefix if prefix else '')]=uri
            self.active[frame.node_id]=bytearray()
            self._append(frame.node_id,'<'+frame.raw_name+''.join(' '+k+'='+quoteattr(v) for k,v in copied.items())+'>')
    def text(self,value):
        # Byte buffers keep arbitrary byte-cut callback overhead bounded.
        for key in tuple(self.active):self._append(key,escape(value).replace('\r','&#13;'))
    def end(self,frame):
        for key in tuple(self.active):self._append(key,'</'+frame.raw_name+'>')
        if frame.node_id not in self.active:return None
        parts=self.active.pop(frame.node_id);self.bytes_live-=len(parts);return parts.decode()
