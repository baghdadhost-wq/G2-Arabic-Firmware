#!/usr/bin/env python3
"""Real upstream flasher against an isolated, explicitly modeled OTA peer.
No BLE sockets, hardware, bootloader or simulated physical recovery claim.
"""
import binascii,contextlib,hashlib,importlib.util,io,json,pathlib,queue,struct,sys,time,types,zlib
root=pathlib.Path(sys.argv[1]);peer=pathlib.Path(sys.argv[2]);stock=pathlib.Path(sys.argv[3])
pin=json.loads((root/'dynamic-report.json').read_text())
assert pin['revision']=='G2Arabic/4' and pin['flashAuthorized'] is False
assert pin['stockSha256']==json.loads(pathlib.Path(sys.argv[4]).read_text())['stockSha256']
spec=importlib.util.spec_from_file_location('pinned_g2flash',peer/'g2flash.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
sha=lambda b:hashlib.sha256(b).hexdigest()
base=stock.read_bytes();candidate=(root/'arabic-experiment.bin').read_bytes()
assert sha(base)==pin['stockSha256'] and sha(candidate)==pin['candidateSha256']
g.FAULT_COMPONENT=-1;g.LOSS_RATE=0
# Shorten host waiting only; actual retry counts, wire, validation unchanged.
g.time=types.SimpleNamespace(time=time.time,monotonic=time.monotonic,sleep=lambda _:None)
g.BLOCK_ACK_TIMEOUT=.1
def crc16(b):return struct.pack('<H',binascii.crc_hqx(b,0xffff))
def components(image):
    segs=g.validate_firmware(image)
    for s in segs:
        assert s['size']==s['ps']+128 and s['off']+s['size']<=len(image)
        if s['fn']==g.REQUIRED_SEGMENT:
            data=image[s['off']+128:s['off']+128+s['ps']]
            assert zlib.crc32(data[8:])&0xffffffff==struct.unpack_from('<I',data,4)[0]
    return segs
stock_segs=components(base);candidate_segs=components(candidate)
class Lens:
    def __init__(self,name):
        self.name=name;self.notes=queue.Queue();self.connected=False
        self.installed=sha(base);self.frames=0;self.sessions=0
    def prepare(self,image,segs,fault=None):
        self.image=image;self.expected={s['fn']:s for s in segs}
        self.verified={};self.fault=fault;self.fired=False;self.current=None
        self.body=bytearray();self.frags=None;self.marker=None
        self.naks=0;self.lost=0;self.interruptions=0;self.ends_failed=0;self.starts=0;self.begin_count=0
    def status(self):return {'virtualLens':self.name}
    def disconnect(self):
        self.connected=False;self.auth=False;self.begun=False
        self.frags=None;self.marker=None;self.current=None;self.body=bytearray()
    def connect(self):self.connected=True;self.sessions+=1;self.auth=False;self.begun=False
    def discover(self):return self.connected
    def set_notify(self,*args):assert self.connected
    def connection_state(self):return 'virtual connected' if self.connected else 'virtual disconnected'
    def reply(self,sid,body,ch):
        wire=body+crc16(body)
        self.notes.put((ch.lower(),bytes([0xaa,0x12,0,len(wire),1,1,sid,0])+wire))
    def ack(self,op,status=0):self.reply(0xc0,bytes([op,status]),g.DATA[2])
    def write(self,svc,ch,hexdata,wtype):
        assert self.connected
        f=bytes.fromhex(hexdata);self.frames+=1
        assert f[:2]==b'\xaa\x21' and len(f)==8+f[3] and 1<=f[5]<=f[4]
        seq,total,index,sid=f[2],f[4],f[5],f[6]
        if index==1:self.frags=(seq,total,sid,[])
        assert self.frags is not None
        a,b,c,parts=self.frags
        assert (a,b,c)==(seq,total,sid) and index==len(parts)+1
        parts.append(f[8:])
        if index!=total:return
        self.frags=None;packet=b''.join(parts);pb=packet[:-2]
        assert crc16(pb)==packet[-2:]
        if sid==0x80:
            assert (svc,ch)==g.CTRL[:2] and pb[:2]==b'\x08\x04'
            self.auth=True;self.reply(0x80,pb[:4]+b'\x1a\x00',g.CTRL[2]);return
        assert (svc,ch)==g.DATA[:2] and self.auth
        if sid==0xc0:
            op=pb[0]
            if op==0:
                self.begun=True;self.begin_count+=1;self.ack(op);return
            assert self.begun
            if op==1:
                sub=pb[1:];assert len(sub)==128
                name=sub[48:128].split(b'\0')[0].decode('latin1')
                assert name in self.expected and sub==self.expected[name]['sub']
                self.current=self.expected[name];self.body=bytearray();self.starts+=1
                self.marker=None;self.ack(op);return
            assert self.current is not None
            if op==2:
                assert len(pb)==1;self.marker=seq;return
            if op==3:
                s=self.current;assert len(pb)==1 and self.marker is None
                expected=self.image[s['off']+128:s['off']+128+s['ps']]
                assert bytes(self.body)==expected and g.crc32c_msb(self.body)==s['crc']
                if self.fault=='end' and not self.fired:
                    self.fired=True;self.ends_failed+=1;self.ack(op,7);return
                self.verified[s['fn']]=sha(self.body)
                self.current=None;self.ack(op)
                # Modeled installation only when all components verified.
                if set(self.verified)==set(self.expected):self.installed=sha(self.image)
                return
            raise AssertionError('unknown control')
        assert sid==0xc1 and self.begun and self.current is not None and self.marker==seq
        self.marker=None;s=self.current;off=len(self.body)
        expected=self.image[s['off']+128+off:s['off']+128+min(s['ps'],off+4096)]
        assert pb==expected and 0<len(pb)<=4096
        if self.fault=='permanent-nak' or (self.fault=='nak' and not self.fired):
            self.fired=True;self.naks+=1;self.ack(2,3);return
        self.body.extend(pb)
        if self.fault=='late-cut' and not self.fired and s['fn']==g.REQUIRED_SEGMENT and len(self.body)>=s['ps']//2:
            self.fired=True;self.interruptions+=1
            # Discard the staged volatile component on a modeled disconnect.
            # No actual MRAM write/boot state is assumed.
            self.disconnect()
            return
        if self.fault=='lost-ack' and not self.fired:
            self.fired=True;self.lost+=1;return
        self.ack(2)
def run(lens,image,segs,fault=None):
    lens.prepare(image,segs,fault)
    # Real flash_lens, auth, framing, component and block retry code.
    with contextlib.redirect_stdout(io.StringIO()):
        g.flash_lens(lens,image,segs,'done')
    assert lens.installed==sha(image)
    assert len(lens.verified)==len(segs)
    if fault=='lost-ack':assert lens.lost==1 and lens.begin_count>=2
    if fault=='nak':assert lens.naks==1
    if fault=='end':assert lens.ends_failed==1
    if fault=='late-cut':assert lens.interruptions==1 and lens.begin_count>=2
    return {'lens':lens.name,'fault':fault,'verifiedComponents':len(lens.verified),'beginCount':lens.begin_count,'fileChecks':lens.starts,'naks':lens.naks,'lostAcks':lens.lost,'failedEnds':lens.ends_failed,'interruptions':lens.interruptions,'installedModelSha256':lens.installed}
right=Lens('right');left=Lens('left')
cases=[run(right,candidate,candidate_segs,'late-cut'),run(left,candidate,candidate_segs,'nak')]
assert right.installed==left.installed==pin['candidateSha256']
cases.extend([run(right,base,stock_segs,'end'),run(left,base,stock_segs)])
assert right.installed==left.installed==pin['stockSha256']
blocked=Lens('permanent-failure');blocked.prepare(candidate,candidate_segs,'permanent-nak')
try:
    with contextlib.redirect_stdout(io.StringIO()):
        g.flash_lens(blocked,candidate,candidate_segs,'done')
except RuntimeError as e:
    assert 'failed after' in str(e)
else:raise AssertionError('persistent failure accepted')
assert not blocked.verified and blocked.installed==pin['stockSha256']
assert blocked.naks==g.BLOCK_NAK_RETRIES*g.COMPONENT_RETRIES
cases.append({'lens':blocked.name,'persistentNakRejected':True,'naks':blocked.naks,'verifiedComponents':0})
for name,image in [('truncated',candidate[:-1]),('corrupted',candidate[:-1]+bytes([candidate[-1]^1]))]:
    try:components(image)
    except (ValueError,AssertionError,struct.error):pass
    else:raise AssertionError(name+' accepted')
    cases.append({'case':name,'rejectedBeforeTransport':True})
report={'scope':'real upstream host flasher with in-memory OTA endpoint, not device bootloader or power-loss recovery','candidateSha256':sha(candidate),'stockSha256':sha(base),'cases':cases,'physicalRecoveryVerified':False,'fullBootVerified':False,'flashAuthorized':False}
(root/'ota-recovery-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
