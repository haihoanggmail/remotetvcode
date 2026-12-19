# Chứng chỉ tự ký cho cổng HTTPS trong mạng nội bộ
import datetime as dt, ipaddress
from hethong import local_phone_ip
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

def tao(data):
    ip=local_phone_ip()
    cert,key=data/f'https-{ip}.crt',data/f'https-{ip}.key'
    if not (cert.exists() and key.exists()):
        k=ec.generate_private_key(ec.SECP256R1()); now=dt.datetime.now(dt.timezone.utc)
        ten=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'hachihi.vn Remote')])
        san=x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(a)) for a in {ip,'127.0.0.1'}])
        c=(x509.CertificateBuilder().subject_name(ten).issuer_name(ten).public_key(k.public_key())
           .serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(days=1))
           .not_valid_after(now+dt.timedelta(days=397)).add_extension(san,False).sign(k,hashes.SHA256()))
        key.write_bytes(k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        cert.write_bytes(c.public_bytes(serialization.Encoding.PEM))
    return str(cert),str(key)
