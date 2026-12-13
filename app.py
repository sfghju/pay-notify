import os
import base64
import tempfile
import subprocess
from flask import Flask, request

app = Flask(__name__)

# ================= 配置区域 =================
# 请把下面引号里的内容替换成你自己的平台公钥（你之前截图里那串字母）
PAY_PLATFORM_PUBLIC_KEY = """MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAug++g0xUaXZCMkxkb0vhknVz6pOFdNW/cGQ9F7EQtow3odYseFQ0bp2/DSiHFeiIEvYj7tSFHhDJhHx6fQo1NGnXhUdVUMME4Cd7N6OgzdVBPpOJHuLrPCKSCz7fsDFCWwgUbcIpYWQqEnxfJov66Dv6nwXPKZRbD1gcItogquz0vAnoBZnbfQgKKtc12O+oLsiK17KeDVyHFpOPd/4laQgWPmoyBmmZcsjvr/bi5KXAfDSvDH16x/IwUsicJPEX72jM/0jx/NZv1oGbmUWbssZCDbSPAQnAVPEhtUsnaB4i85+H7kNtT3KekxY7x2+sfZ/Lzr6nvU0+kPLdjr8ZQIDAQAB"""

def verify_rsa_signature(params, sign_base64):
    sign_params = {k: v for k, v in params.items() if k not in ['sign', 'sign_type']}
    sorted_keys = sorted(sign_params.keys())
    sign_str = "&".join([f"{k}={sign_params[k]}" for k in sorted_keys])
    
    pem_key = f"-----BEGIN PUBLIC KEY-----\n"
    for i in range(0, len(PAY_PLATFORM_PUBLIC_KEY), 64):
        pem_key += PAY_PLATFORM_PUBLIC_KEY[i:i+64] + "\n"
    pem_key += "-----END PUBLIC KEY-----\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        pub_key_path = os.path.join(tmpdir, 'pub.pem')
        data_path = os.path.join(tmpdir, 'data.txt')
        sign_path = os.path.join(tmpdir, 'sign.bin')

        with open(pub_key_path, 'w') as f:
            f.write(pem_key)
        with open(data_path, 'w', encoding='utf-8') as f:
            f.write(sign_str)
        with open(sign_path, 'wb') as f:
            f.write(base64.b64decode(sign_base64))

        cmd = ["openssl", "dgst", "-sha256", "-verify", pub_key_path, "-signature", sign_path, data_path]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            return "Verified OK" in result.stdout
        except Exception:
            return False

@app.route('/notify', methods=['POST'])
def notify():
    params = request.form.to_dict() or request.args.to_dict()
    sign = params.get('sign', '')
    out_trade_no = params.get('out_trade_no', '')
    trade_status = params.get('trade_status', '')

    if trade_status not in ['TRADE_SUCCESS', 'SUCCESS']:
        return "success"

    if not verify_rsa_signature(params, sign):
        return "fail", 400

    print(f"✅ 验签通过！准备处理订单: {out_trade_no}")
    
    # =========================================
    # ⚠️ 注意：在这里写你的业务逻辑，比如把数据库里的订单改为已支付
    # ==============================================

    return "success"

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
