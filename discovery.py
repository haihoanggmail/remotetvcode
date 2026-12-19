# Dò tìm thiết bị trong mạng LAN: mDNS + ARP + quét cổng + nhận dạng hãng (UPnP)
import asyncio, ipaddress, json, os, re, socket, subprocess, sys, time, tempfile
import concurrent.futures, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
import psutil
from zeroconf import Zeroconf, ServiceBrowser

PRIVATE=[ipaddress.ip_network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
def allowed(ip):
    try: return any(ipaddress.IPv4Address(ip) in n for n in PRIVATE)
    except ValueError: return False

def networks():
    result=set(); own=set()
    for name, addresses in psutil.net_if_addrs().items():
        stat=psutil.net_if_stats().get(name)
        if not stat or not stat.isup: continue
        for a in addresses:
            if a.family!=socket.AF_INET or not a.netmask or not allowed(a.address): continue
            own.add(a.address)
            n=ipaddress.ip_network(f'{a.address}/{a.netmask}',strict=False)
            if n.prefixlen<24: n=ipaddress.ip_network(f'{a.address}/24',strict=False)
            result.add(n)
    return sorted(result,key=str),own

# Quét mở rộng chỉ theo yêu cầu, không gửi traceroute ra Internet.
TOI_DA=2048
MAX_RANGES=8
def tep_cau_hinh(): return Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'HACHIHI'/'SmartRemote'/'dai_mang.json'

def doc_cau_hinh():
    try:
        c=json.loads(tep_cau_hinh().read_text(encoding='utf8'))
        ds=c.get('ranges',[]) if isinstance(c,dict) else []
    except (OSError, ValueError): ds=[]
    if not isinstance(ds,list): ds=[]
    # Không kế thừa tùy chọn tự traceroute từ v2.4.
    return {'auto':False,'ranges':[r for r in ds if isinstance(r,str)][:MAX_RANGES]}

def ghi_cau_hinh(c):
    p=tep_cau_hinh(); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=p.parent,delete=False) as f:
            tmp=Path(f.name)
            json.dump({'auto':False,'ranges':c['ranges']},f,ensure_ascii=False)
        os.replace(tmp,p)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

def phan_tich_dai(ds):
    ok=[]; loi=[]
    if len(ds)>MAX_RANGES: return [],[f'Chỉ nhập tối đa {MAX_RANGES} dải mạng']
    for r in ds:
        r=r.strip()
        if not r: continue
        try:
            n=ipaddress.ip_network(r if '/' in r else r+'/24',strict=False)
            if n.version!=4 or not any(n.subnet_of(p) for p in PRIVATE):
                loi.append(f'{r}: chỉ nhận IPv4 riêng (192.168.x, 10.x, 172.16-31.x)')
            elif n.prefixlen<21: loi.append(f'{r}: dải quá lớn, tối đa /21')
            else: ok.append(n)
        except ValueError: loi.append(f'{r}: không đúng định dạng, ví dụ 192.168.1.0/24')
    return list(dict.fromkeys(ok)),loi

def lap_ke_hoach(nets,own,them=()):
    """Mỗi IP thuộc đúng một dải quét, LAN trước. Không âm thầm cắt dải thêm."""
    seen=set(own); batches=[]; total=0
    for scope, ranges in (('local',nets),('extra',them)):
        for n in ranges:
            hosts=[]
            for h in n.hosts():
                ip=str(h)
                if ip in seen or not allowed(ip): continue
                seen.add(ip); hosts.append(ip)
            total+=len(hosts)
            batches.append({'network':str(n),'scope':scope,'hosts':hosts})
    if total>TOI_DA:
        # Giữ giới hạn cũ của quét LAN, nhưng báo lỗi nếu có thêm subnet.
        if them: raise ValueError(f'Có {total} IP cần quét, vượt giới hạn {TOI_DA}. Hãy bỏ bớt dải hoặc chia lượt.')
        remaining=TOI_DA
        for b in batches:
            b['hosts']=b['hosts'][:remaining]
            remaining-=len(b['hosts'])
        return batches,[f'Mạng LAN vượt {TOI_DA} IP; chỉ quét {TOI_DA} địa chỉ đầu.']
    return batches,[]

def scan_settings():
    cfg=doc_cau_hinh(); nets,own=networks()
    suggested=[n for n in ('192.168.0.0/24','192.168.1.0/24')
               if not any(ipaddress.ip_network(n).subnet_of(x) for x in nets)]
    return dict(cfg, local_networks=list(map(str,nets)),suggested=suggested,max_hosts=TOI_DA)

# mDNS chỉ là tín hiệu nhận dạng, không xác nhận khả năng điều khiển.
MDNS_TYPES={
    '_androidtvremote2._tcp.local.':'Android TV Remote v2',
    '_googlecast._tcp.local.':'Google Cast',
    '_airplay._tcp.local.':'AirPlay',
    '_raop._tcp.local.':'RAOP',
    '_companion-link._tcp.local.':'Apple Companion',
    '_adb-tls-connect._tcp.local.':'ADB TLS',
}
def mdns(interfaces=None):
    import threading
    found={}; lock=threading.Lock(); z=Zeroconf(interfaces=sorted(interfaces)) if interfaces else Zeroconf(); browsers=[]
    class Listener:
        def add_service(self,z,t,n):
            info=z.get_service_info(t,n,1200)
            if not info: return
            label=MDNS_TYPES[t]; props=info.properties or {}
            def prop(k): return (props.get(k) or b'').decode('utf8','replace')[:100]
            ten=(prop(b'fn') if label=='Google Cast' else '') or n.split('._')[0][:100]
            for ip in info.parsed_addresses():
                if not allowed(ip): continue
                with lock:
                    d=found.setdefault(ip,{'ip':ip,'name':'','services':set(),'modelName':'','manufacturer':'','hostname':'','advertised_ports':{}})
                    d['services'].add(label)
                    if ten and (label=='Google Cast' or not d['name']): d['name']=ten
                    if label=='Google Cast' and prop(b'md'): d['modelName']=prop(b'md')
                    if label in ('AirPlay','RAOP','Apple Companion'):
                        if not d['modelName'] and prop(b'model'): d['modelName']=prop(b'model')
                        if not d['manufacturer'] and prop(b'manufacturer'): d['manufacturer']=prop(b'manufacturer')
                    if isinstance(info.server,str): d['hostname']=info.server[:150]
                    if isinstance(info.port,int) and 1<=info.port<=65535: d['advertised_ports'][label]=info.port
        update_service=add_service
        def remove_service(self,*args): pass
    try:
        for t in MDNS_TYPES: browsers.append(ServiceBrowser(z,t,Listener()))
        time.sleep(5)
    finally:
        for b in browsers: b.cancel()
        z.close()
    return found

# Giữ nguyên tất cả cổng cũ, bổ sung ADB/AirPlay để nhận dạng (chưa có driver).
CORE_PORTS=(6466,6467,8008,8009,4123,8001,8002,3000,3001,8060)
PORTS=CORE_PORTS+(5555,7000,7100,36669,52323,55000)  # các cổng mới chỉ là gợi ý, không phải driver
async def probe(ip,port,sem,timeout):
    async with sem:
        try:
            _,w=await asyncio.wait_for(asyncio.open_connection(ip,port),timeout)
            w.close()
            return port
        except (OSError,asyncio.TimeoutError): return None

async def ports(ip,sem,timeout=2.0,ds=PORTS):
    return sorted(set(await asyncio.gather(*(probe(ip,p,sem,timeout) for p in ds)))-{None})

def neighbors():
    """Bảng ARP là tín hiệu, có thể chứa IP/MAC đã cũ; không chứng minh thiết bị đang online."""
    out={}
    try:
        if sys.platform.startswith('linux'):
            for l in open('/proc/net/arp',encoding='utf8').read().split('\n')[1:]:
                p=l.split()
                if len(p)>=4 and p[2]!='0x0' and p[3]!='00:00:00:00:00:00': out[p[0]]=p[3]
        else:
            flag=getattr(subprocess,'CREATE_NO_WINDOW',0)
            txt=subprocess.run(['arp','-a'] if os.name=='nt' else ['arp','-an'],capture_output=True,text=True,timeout=6,creationflags=flag).stdout
            for m in re.finditer(r'(\d+\.\d+\.\d+\.\d+)\)?\s+(?:at\s+)?((?:[0-9a-fA-F]{1,2}[-:]){5}[0-9a-fA-F]{1,2})',txt):
                out[m.group(1)]=':'.join(x.zfill(2) for x in re.split('[-:]',m.group(2).lower()))
    except Exception: pass
    return {ip:mac for ip,mac in out.items() if mac not in ('ff:ff:ff:ff:ff:ff','00:00:00:00:00:00') and not (int(mac.split(':')[0],16)&1) and allowed(ip)}

def lam_nong(hosts):
    """Gửi gói UDP nhỏ để hệ điều hành hỏi ARP, nhờ đó thiết bị đang bật xuất hiện trong bảng ARP"""
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        for ip in hosts:
            try: s.sendto(b'\0',(ip,9))
            except OSError: pass
    finally: s.close()

# SSDP theo từng card, có hạn thời gian tuyệt đối, chỉ xử lý IP trong kế hoạch quét.
DIAL='urn:dial-multiscreen-org:service:dial:1'
SSDP_BRANDS={
    'roku:ecp':'Roku',
    'urn:samsung.com:device:remotecontrolreceiver:1':'Samsung',
    'urn:samsung.com:service:maintvagent2:1':'Samsung',
    'urn:lge-com:service:webos-second-screen:1':'LG',
}
SSDP_TARGETS=('ssdp:all',DIAL,'urn:schemas-upnp-org:device:MediaRenderer:1','roku:ecp',
              'urn:samsung.com:device:RemoteControlReceiver:1','urn:samsung.com:service:MainTVAgent2:1',
              'urn:lge-com:service:webos-second-screen:1')

def safe_location(url,ip):
    try:
        u=urllib.parse.urlsplit(url)
        return (allowed(ip) and u.scheme in ('http','https') and u.hostname==ip
                and u.username is None and u.password is None and (u.port is None or 1<=u.port<=65535))
    except ValueError: return False

def merge_ssdp(dst,src):
    for ip,info in src.items():
        d=dst.setdefault(ip,{'locations':[],'types':set()})
        d['locations']=list(dict.fromkeys(d['locations']+info['locations']))[:2]
        d['types'].update(info['types'])

def send_search(s,destination,st):
    msg=f'M-SEARCH * HTTP/1.1\r\nHOST: {destination}:1900\r\nMAN: "ssdp:discover"\r\nMX: 1\r\nST: {st}\r\n\r\n'
    try: s.sendto(msg.encode(),(destination,1900))
    except OSError: pass

def receive_ssdp(s,scope,deadline):
    found={}
    while True:
        remaining=deadline-time.monotonic()
        if remaining<=0: break
        s.settimeout(remaining)
        try: data,addr=s.recvfrom(8192)
        except OSError: break
        ip=addr[0]
        if ip not in scope or not allowed(ip): continue
        lines=data.decode('latin1').splitlines()
        if not lines or not re.match(r'^HTTP/1\.[01] 200(?: |$)',lines[0],re.I): continue
        h={k.strip().lower():v.strip() for line in lines[1:] if ':' in line for k,v in [line.split(':',1)]}
        row=found.setdefault(ip,{'locations':[],'types':set()})
        st=h.get('st','').lower()
        if st==DIAL or st in SSDP_BRANDS or st=='urn:schemas-upnp-org:device:mediarenderer:1': row['types'].add(st)
        loc=h.get('location','')
        if len(loc)<=2048 and safe_location(loc,ip) and loc not in row['locations'] and len(row['locations'])<2:
            row['locations'].append(loc)
    return found

def ssdp_search(source,destination,scope,timeout=2.8):
    multicast=destination=='239.255.255.250'
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP) as s:
            s.bind((source,0))
            if multicast:
                s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_IF,socket.inet_aton(source))
                s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,1)
            elif destination not in scope or not allowed(destination): return {}
            for st in SSDP_TARGETS if multicast else ('upnp:rootdevice',)+SSDP_TARGETS[1:]: send_search(s,destination,st)
            return receive_ssdp(s,scope,time.monotonic()+timeout)
    except OSError: return {}

def ssdp_routed(hosts):
    """Quét UDP unicast cho dải mở rộng do người dùng chọn, 64 IP/lô, không cần cổng TCP mở."""
    all_found={}; hosts=list(dict.fromkeys(ip for ip in hosts if allowed(ip)))[:TOI_DA]
    for i in range(0,len(hosts),64):
        batch=hosts[i:i+64]
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP) as s:
                s.bind(('0.0.0.0',0))
                for ip in batch:
                    for st in ('upnp:rootdevice',DIAL,'roku:ecp','urn:samsung.com:device:RemoteControlReceiver:1','urn:lge-com:service:webos-second-screen:1'): send_search(s,ip,st)
                merge_ssdp(all_found,receive_ssdp(s,set(batch),time.monotonic()+1.8))
        except OSError: continue
    return all_found

def ssdp_multicast(own,scope):
    all_found={}
    # Từng card mạng LAN, không hướng multicast sang subnet mở rộng.
    if not own or not scope: return all_found
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,len(own))) as pool:
        for part in pool.map(lambda ip:ssdp_search(ip,'239.255.255.250',scope),sorted(own)):
            merge_ssdp(all_found,part)
    return all_found

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def read_payload(url,ip):
    """GET cùng IP, không redirect/proxy, giới hạn payload. Không gửi thông tin đăng nhập."""
    if not safe_location(url,ip): return b''
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        with opener.open(url,timeout=2) as r: raw=r.read(65537)
        return raw if len(raw)<=65536 else b''
    except Exception: return b''

def xml_root(raw):
    if not raw or b'<!doctype' in raw.replace(b'\0',b'').lower() or b'<!entity' in raw.replace(b'\0',b'').lower(): return None
    try: return ET.fromstring(raw)
    except (ValueError,ET.ParseError): return None

def clean(value):
    return value.strip()[:150] if isinstance(value,str) else ''

def read_description(url,ip):
    root=xml_root(read_payload(url,ip))
    if root is None: return {}
    wanted={'friendlyName','manufacturer','modelName','modelNumber','deviceType'}
    device=next((x for x in root.iter() if x.tag.rsplit('}',1)[-1]=='device'),None)
    if device is None: return {}
    return {x.tag.rsplit('}',1)[-1]:clean(x.text) for x in device if x.tag.rsplit('}',1)[-1] in wanted and clean(x.text)}

def json_data(raw):
    try:
        j=json.loads(raw)
        return j if isinstance(j,dict) else {}
    except (ValueError,UnicodeError,RecursionError): return {}

def normalize_mac(value):
    value=clean(value).replace('-',':').lower()
    if re.fullmatch(r'[0-9a-f]{12}',value): value=':'.join(value[i:i+2] for i in range(0,12,2))
    if not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',value): return ''
    if value=='00:00:00:00:00:00' or int(value[:2],16)&1: return ''
    return value

def http_fingerprints(ip,cong):
    """Chỉ gọi endpoint GET cố định trên cổng đã mở. Kiểm tra cấu trúc, không tin JSON bất kỳ."""
    if not allowed(ip): return []
    found=[]
    if 8008 in cong:
        j=json_data(read_payload(f'http://{ip}:8008/setup/eureka_info?params=device_info,name',ip))
        if not j: j=json_data(read_payload(f'http://{ip}:8008/setup/eureka_info',ip))
        di=j.get('device_info') if isinstance(j.get('device_info'),dict) else {}
        cap=di.get('capabilities') if isinstance(di.get('capabilities'),dict) else {}
        model=clean(di.get('model_name')) or clean(j.get('model_name'))
        name=clean(j.get('name'))
        # Cast build revision hoặc device_info với capabilities thực, không chỉ name/model tùy ý.
        if (model or name) and (clean(j.get('cast_build_revision')) or (model and ('display_supported' in cap or clean(di.get('manufacturer'))))):
            found.append(dict(protocol='Google Cast',brand=clean(di.get('manufacturer')),model=model,name=name,display_supported=cap.get('display_supported') if isinstance(cap.get('display_supported'),bool) else None,reported_mac=normalize_mac(j.get('mac_address')) or normalize_mac(di.get('mac_address'))))
    if 8001 in cong:
        j=json_data(read_payload(f'http://{ip}:8001/api/v2/',ip)); dev=j.get('device')
        if isinstance(dev,dict):
            model=clean(dev.get('modelName')) or clean(dev.get('model'))
            sig=' '.join(clean(x) for x in (j.get('type'),dev.get('type'),dev.get('OS'),dev.get('manufacturer'))).lower()
            if model and ('samsung' in sig or 'tizen' in sig):
                found.append(dict(protocol='Samsung Tizen',brand='Samsung',model=model,name=clean(dev.get('name')) or clean(j.get('name')),display_supported=True,reported_mac=normalize_mac(dev.get('wifiMac'))))
    if 8060 in cong:
        root=xml_root(read_payload(f'http://{ip}:8060/query/device-info',ip))
        if root is not None and root.tag.rsplit('}',1)[-1]=='device-info':
            data={x.tag.rsplit('}',1)[-1]:clean(x.text) for x in root}; model=data.get('model-name','')
            if model and ('roku' in data.get('vendor-name','').lower() or 'is-tv' in data or 'software-version' in data):
                found.append(dict(protocol='Roku ECP',brand='Roku',model=model,name=data.get('user-device-name') or data.get('friendly-device-name') or '',display_supported=True,is_tv=data.get('is-tv','').lower()=='true'))
    if 52323 in cong:
        u=read_description(f'http://{ip}:52323/dmr.xml',ip)
        if re.search(r'\b(?:sony|bravia)\b',' '.join(u.get(k,'') for k in ('manufacturer','modelName')),re.I):
            found.append(dict(protocol='Sony UPnP',brand='Sony',model=u.get('modelName',''),name=u.get('friendlyName',''),display_supported=True))
    return found

def upnp_thong_tin(ip,ssdp=None):
    if not allowed(ip): return {}
    try:
        info=ssdp or ssdp_search('0.0.0.0',ip,{ip}).get(ip,{})
        if ssdp and not ssdp.get('locations') and not ssdp.get('types'):
            info=ssdp_search('0.0.0.0',ip,{ip}).get(ip,ssdp)
        out={}
        for loc in info.get('locations',[])[:2]:
            for k,v in read_description(loc,ip).items():
                if v: out.setdefault(k,v)
        kinds=set(info.get('types',()))
        if DIAL in kinds: out['dial']=True
        if kinds-{DIAL}: out['ssdp_types']=sorted(kinds-{DIAL})
        return out
    except Exception: return {}

def media_hint(upnp):
    return bool(upnp.get('dial') or upnp.get('ssdp_types') or re.search(r':(?:MediaRenderer|DIALDevice|DigitalMediaRenderer):',upnp.get('deviceType',''),re.I))

BRAND_PATTERNS=(('FPT Play Box',r'\bfpt\b|play.?box'),('Xiaomi',r'\bxiaomi\b|mi.?box|mi.?tv'),('Samsung',r'\bsamsung\b'),('LG',r'\blg\b'),('Sony',r'\bsony\b|bravia'),('TCL',r'\btcl\b|ms6586'),('Hisense',r'\bhisense\b'),('Skyworth',r'\bskyworth\b'),('Apple',r'apple.?tv'),('Roku',r'\broku\b'),('NVIDIA',r'\bnvidia\b|shield android'),('Philips',r'\bphilips\b'),('Panasonic',r'\bpanasonic\b|viera'),('Toshiba',r'\btoshiba\b'),('Google',r'\bgoogle (?:inc|llc)\b|^google$|chromecast'))
def known_brand(*values):
    # Ưu tiên lần lượt manufacturer/model trước tên do người dùng đặt.
    for value in values:
        for brand,pattern in BRAND_PATTERNS:
            if re.search(pattern,clean(value),re.I): return brand
    return ''

def tv_metadata_hint(upnp):
    brand=known_brand(upnp.get('manufacturer'),upnp.get('modelName'))
    if not brand: return False
    text=' '.join(clean(upnp.get(k)) for k in ('modelName','friendlyName','deviceType'))
    return bool(re.search(r'\b(?:smart.?tv|tv|television|box|bravia|apple.?tv|chromecast|shield android)\b|ms6586|mi.?box|mi.?tv|\bS[56]50\b',text,re.I))

def non_tv_metadata(upnp):
    # Chỉ loại thiết bị có loại UPnP rõ ràng, không lọc cứng theo tên/nhãn người dùng.
    return bool(re.search(r':(?:InternetGatewayDevice|WANDevice|WANConnectionDevice|Printer|Scanner|DigitalSecurityCamera|NetworkVideoTransmitter):',clean(upnp.get('deviceType')),re.I))

def describe_signals(cong,upnp,md,mac,fp):
    p=set(cong); services=set(md.get('services',())); kinds=set(upnp.get('ssdp_types',()))
    proofs={x['protocol'] for x in fp}; brands={SSDP_BRANDS[x] for x in kinds if x in SSDP_BRANDS}
    model=next((x['model'] for x in fp if x.get('model')), '') or upnp.get('modelName','') or md.get('modelName','')
    # Hãng lấy từ nội dung nhận dạng; không suy ra hãng chắc chắn chỉ từ số cổng/MAC.
    brand=known_brand(*(x.get('brand') for x in fp),upnp.get('manufacturer'),md.get('manufacturer'),model) or (next(iter(brands)) if len(brands)==1 else '')
    hint=brand or known_brand(upnp.get('friendlyName'),md.get('name'))
    apple=brand=='Apple' and bool(re.search(r'apple.?tv',model,re.I))
    audio=(any(x.get('display_supported') is False for x in fp) and not any(x.get('display_supported') is True for x in fp) and not ({6466,6467}<=p or 'Android TV Remote v2' in services)) or (not apple and bool(re.search(r'homepod|speaker|cast audio|chromecast audio',model,re.I)) and not ({6466,6467}<=p))
    strong=bool(proofs or brands or apple or 'Android TV Remote v2' in services)
    # Không cộng mỗi cổng riêng: cùng dịch vụ có thể mở nhiều cổng. Không cấp điểm vì ARP/OUI.
    score=(6 if proofs else 0)+(4 if brands else 0)+(4 if 'Android TV Remote v2' in services else 0)+(3 if 'Google Cast' in services else 0)+(4 if apple else 0)
    score+=3 if {6466,6467}<=p else 2 if p.intersection(CORE_PORTS+(36669,52323,55000)) else (1 if p or services else 0)
    if (media_hint(upnp) or tv_metadata_hint(upnp)) and not brands: score+=2
    if brand and model: score+=1
    # TV/Box khác loa/điện thoại, một dấu hiệu chung không đủ để xác nhận.
    non_tv=non_tv_metadata(upnp) and not strong and 'Google Cast' not in services and not {6466,6467}<=p
    if audio or non_tv: score=min(score,2)
    score=min(score,10)
    level='high' if score>=6 else 'medium' if score>=3 else 'low'
    platform='unknown'
    if 'Android TV Remote v2' in services or {6466,6467}<=p: platform='android_tv'
    elif apple: platform='tvos'
    elif 'Samsung Tizen' in proofs or 'Samsung' in brands: platform='tizen'
    elif 'LG' in brands or (brand=='LG' and p.intersection({3000,3001})): platform='webos'
    elif 'Roku ECP' in proofs or 'Roku' in brands: platform='roku'
    elif brand=='Hisense' and 36669 in p: platform='vidaa_candidate'
    typed_tv=any(x.get('display_supported') is True for x in fp) or apple or 'Android TV Remote v2' in services or bool(brands) or {6466,6467}<=p or tv_metadata_hint(upnp) or bool(brand and re.search(r'\b(?:tv|television|box|bravia)\b|ms6586|mitv|mibox',model,re.I))
    kind='non_tv' if non_tv else 'media' if audio else 'tv_candidate' if typed_tv or (score>=3 and strong) else 'candidate'
    oui=''
    if re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}',mac or '') and not int(mac[:2],16)&2: oui=mac[:8].upper()
    return dict(brand=brand,brand_hint=hint,model=model,os_platform=platform,confidence_score=score,confidence_level=level,device_kind=kind,oui=oui,hostname=md.get('hostname',''),advertised_ports=md.get('advertised_ports',{}),verified_protocols=sorted(proofs),last_seen=int(time.time()))

def nhan_dang(ip,cong,upnp,md=None,mac='',ssdp=False,fp=()):
    import nhandang
    md=md or {}; upnp=dict(upnp); upnp_present=bool(upnp)
    arp_mac=normalize_mac(mac)
    reported_macs=sorted({m for x in fp if (m:=normalize_mac(x.get('reported_mac')))})
    # ARP có ưu tiên; MAC API có thể thuộc Wi-Fi khác với Ethernet đang dùng. Không ghi đè ARP.
    mac=arp_mac or (reported_macs[0] if len(reported_macs)==1 else '')
    mac_source='arp' if arp_mac else 'device_api' if mac else ''
    old_gy=nhandang.goi_y(cong,upnp,md.get('name',''))
    desc=describe_signals(cong,upnp,md,mac,fp)
    # Thông tin thật dùng để gợi ý từ danh mục cũ, không tự bổ sung driver.
    if desc['brand'] and not upnp.get('manufacturer'): upnp['manufacturer']=desc['brand']
    if desc['model'] and not upnp.get('modelName'): upnp['modelName']=desc['model']
    if md.get('modelName') and not upnp.get('modelName'): upnp['modelName']=md['modelName']
    ten=next((x['name'] for x in fp if x.get('name')), '') or md.get('name','')
    gy=nhandang.goi_y(cong,upnp,ten)
    if old_gy and old_gy.get('driver') and (not gy or not gy.get('driver')): gy=old_gy
    if desc['device_kind']=='non_tv': gy=None
    sources=[]
    if cong: sources.append('TCP')
    if arp_mac: sources.append('ARP')
    if reported_macs: sources.append('MAC do API báo')
    sources.extend('mDNS: '+x for x in sorted(md.get('services',())))
    if ssdp or upnp_present: sources.append('SSDP/UPnP')
    if upnp.get('dial'): sources.append('DIAL')
    if 5555 in cong: sources.append('ADB (TCP 5555)')
    if 7000 in cong or 7100 in cong: sources.append('AirPlay (TCP)')
    if 36669 in cong: sources.append('VIDAA? (TCP 36669)')
    if 52323 in cong: sources.append('Sony? (TCP 52323)')
    if 55000 in cong: sources.append('Samsung Legacy? (TCP 55000)')
    sources.extend('HTTP: '+x for x in desc['verified_protocols'])
    d={'ip':ip,'ports':cong,'upnp':upnp,'goi_y':gy,'mac':mac,'mac_source':mac_source,'reported_macs':reported_macs,'sources':sources,**desc}
    d['remote']=6466 in cong and 6467 in cong
    d['cast']=8009 in cong or 8008 in cong
    # Không phát sinh driver từ MAC/mDNS/SSDP. Giữ nguyên tiêu chí cổng đã có.
    d['mode']=gy['driver'] if gy and gy.get('driver') and desc['device_kind']!='non_tv' else None
    d['name']=(next((x['name'] for x in fp if x.get('name')), '') or upnp.get('friendlyName') or ten or desc['model'] or (f"{desc['brand'] or (gy['hang'] if gy else 'Thiết bị')} {ip.rsplit('.',1)[-1]}"))[:80]
    return d

async def check(ip):
    """Nhận dạng một IP: thử TCP tối đa hai lần, thêm SSDP/DIAL kể cả không có cổng TV."""
    for _ in range(2):
        cong=await ports(ip,asyncio.Semaphore(16),timeout=3.0)
        if cong: break
    upnp,fp=await asyncio.gather(asyncio.to_thread(upnp_thong_tin,ip),asyncio.to_thread(http_fingerprints,ip,cong))
    if cong or media_hint(upnp) or tv_metadata_hint(upnp):
        return nhan_dang(ip,cong,upnp,fp=fp)
    return None

async def discover(extra_ranges=()):
    t0=time.monotonic(); nets,own=networks()
    batches,warnings=lap_ke_hoach(nets,own,extra_ranges)
    hosts=[ip for b in batches if b['scope']=='local' for ip in b['hosts']]
    hosts_xa=[ip for b in batches if b['scope']=='extra' for ip in b['hosts']]
    local_set=set(hosts)
    # Ba kênh dò chạy cùng lúc; multicast chỉ nhận IP thuộc LAN đang quét.
    md=asyncio.create_task(asyncio.to_thread(mdns,own)) if hosts else None
    sd=asyncio.create_task(asyncio.to_thread(ssdp_multicast,own,local_set)) if hosts else None
    routed=asyncio.create_task(asyncio.to_thread(ssdp_routed,hosts_xa)) if hosts_xa else None
    await asyncio.to_thread(lam_nong,hosts); await asyncio.sleep(2.5)
    hang={ip:mac for ip,mac in (await asyncio.to_thread(neighbors)).items() if ip in local_set}
    async def collect(task,label,scope=local_set):
        if task is None: return {}
        try: return {ip:v for ip,v in (await task).items() if ip in scope}
        except Exception as e: warnings.append(label+': '+str(e)); return {}
    # Không lọc theo ping hay yêu cầu phải mở HTTP trước. Tất cả IP được thử đủ cổng.
    sem=asyncio.Semaphore(128); kq={}
    async def sweep(ips,timeout):
        for i in range(0,len(ips),64):
            batch=ips[i:i+64]
            vals=await asyncio.gather(*(ports(ip,sem,timeout=timeout) for ip in batch))
            kq.update((ip,p) for ip,p in zip(batch,vals) if p)
    await sweep([ip for ip in hosts if ip in hang],2.0)
    found=await collect(md,'mDNS')
    ssdp=await collect(sd,'SSDP')
    candidates=set(hang)|set(found)|set(ssdp)
    await sweep([ip for ip in hosts if ip in candidates and ip not in hang],2.0)
    await sweep([ip for ip in hosts if ip not in candidates],0.8)
    # Dải ngoài LAN được chọn rõ ràng, không phụ thuộc ARP/multicast.
    await sweep(hosts_xa,1.0)
    merge_ssdp(ssdp,await collect(routed,'SSDP dải bổ sung',set(hosts_xa)))
    # Gen1 đọc ARP sau sweep; bổ sung lượt đọc cuối để giữ các host mới xuất hiện.
    hang.update({ip:mac for ip,mac in (await asyncio.to_thread(neighbors)).items() if ip in local_set})
    # SSDP multicast tái sử dụng LOCATION; chỉ fallback unicast trên IP có tín hiệu.
    ung=sorted(set(kq)|set(found)|set(ssdp)|set(hang),key=ipaddress.IPv4Address)
    gh=asyncio.Semaphore(12)
    async def lay(ip):
        async with gh:
            u=await asyncio.to_thread(upnp_thong_tin,ip,ssdp.get(ip))
            f=await asyncio.to_thread(http_fingerprints,ip,kq.get(ip,[]))
            return u,f
    upnp=dict(zip(ung,await asyncio.gather(*(lay(ip) for ip in ung))))
    devices=[]
    for ip in ung:
        p=kq.get(ip,[]); u,f=upnp[ip]
        # Router/printer UPnP thường không có cổng TV: đưa vào danh sách thiết bị khác.
        if not p and ip not in found and not (media_hint(u) or tv_metadata_hint(u)): continue
        devices.append(nhan_dang(ip,p,u,found.get(ip),hang.get(ip,''),ip in ssdp,f))
    index={ip:b for b in batches for ip in b['hosts']}
    for d in devices:
        b=index[d['ip']]; d['net']=b['network']; d['scope']=b['scope']
    detected={d['ip'] for d in devices}
    summary=[{'network':b['network'],'scope':b['scope'],'scanned':len(b['hosts']),
              'detected':sum(ip in detected for ip in b['hosts'])} for b in batches]
    others=[]
    for ip in sorted((set(hang)|set(ssdp))-detected,key=ipaddress.IPv4Address):
        u,f=upnp.get(ip,({},[]))
        b=index[ip]
        # Giữ tất cả IP quan sát được để xuất báo cáo; không coi ARP cũ là TV/online.
        others.append(dict(ip=ip,mac=hang.get(ip,''),mac_source='arp' if hang.get(ip) else '',name=u.get('friendlyName',''),brand=u.get('manufacturer',''),model=u.get('modelName',''),device_kind='non_tv' if non_tv_metadata(u) else 'unidentified',confidence_score=0,confidence_level='low',ports=[],sources=(['ARP'] if ip in hang else [])+(['SSDP/UPnP'] if ip in ssdp or u else []),net=b['network'],scope=b['scope']))
    if not nets: warnings.append('Không tìm thấy card mạng LAN (IPv4 riêng)')
    # Ưu tiên độ tin cậy TV/Box, sau đó driver; media không phải TV nằm cuối.
    devices.sort(key=lambda d:(d['device_kind'] in ('media','non_tv'),-d['confidence_score'],not bool(d['mode']),ipaddress.IPv4Address(d['ip'])))
    return dict(devices=devices,networks=[b['network'] for b in batches],scanned=len(hosts)+len(hosts_xa),
                seconds=round(time.monotonic()-t0,1),alive=len(set(hang)|set(ssdp)|detected),others=others,
                warnings=warnings,scan_summary=summary)
