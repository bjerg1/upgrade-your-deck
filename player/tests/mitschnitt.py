"""USB-Mitschnitte (pcapng) auf das kürzen, was pruefen braucht. Aufruf: mitschnitt.py ZIELORDNER DATEI.pcapng …
Je Eintrag: Zeit (double), Art (0 Jog-Displays, 1 MIDI zum DDJ, 2 HID vom DDJ, 3 MIDI vom DDJ, 4 Steuerung), Endpunkt, Länge (u16), Daten."""
import sys,struct,os,mmap
def main(p,out):
    f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ); n=len(m); o=0; t0=None; cnt={}
    w=open(out,'wb'); res=1e-6; U=struct.unpack_from
    while o+12<=n:
        bt,bl=U('<II',m,o)
        if bl<12: break
        if bt==6 and bl>=32+27:
            _,th,tl,cap,_=U('<IIIII',m,o+8); q=o+28
            ep=m[q+21]; info=m[q+16]; hl=U('<H',m,q)[0]; dl=cap-hl
            if dl>0:
                e=ep&0x7f; k=None
                tr=m[q+22]
                if tr!=0:
                    if e==6 and not info&1: k=0
                    elif e==4 and not info&1 and tr==3: k=1
                    elif ep==0x87 and info&1: k=2
                    elif ep&0x80 and info&1 and tr==3: k=3
                    elif tr==2: k=4
                if k is not None and dl<=4096:
                    t=((th<<32)|tl)*res
                    if t0 is None:t0=t
                    w.write(struct.pack('<dBBH',t-t0,k,ep,dl)); w.write(m[q+hl:q+cap]); cnt[(k,ep)]=cnt.get((k,ep),0)+1
        o+=bl
    print(os.path.basename(p),cnt,flush=True)
if __name__=='__main__':
    for p in sys.argv[2:]:
        main(p,os.path.join(sys.argv[1],os.path.basename(p)[:-7]+'.bin'))
