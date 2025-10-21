import os
import random
import string
import logging
from flask import Flask, request, jsonify
import redis
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

app = Flask(__name__)

# 尝试连接Redis，添加错误处理
redis_client = None
try:
    redis_client = redis.Redis(
        host=os.getenv('REDIS_HOST', 'localhost'),
        port=int(os.getenv('REDIS_PORT', 6379)),
        password=os.getenv('REDIS_PASSWORD', ''),
        db=int(os.getenv('REDIS_DB', 0)),
        decode_responses=True  # 自动解码响应为字符串
    )
    # 测试连接
    redis_client.ping()
    logger.info("Redis连接成功")
except Exception as e:
    logger.error(f"Redis连接失败: {str(e)}")
    logger.warning("将使用内存存储模式作为后备方案")
    # 使用内存字典作为后备存储
    redis_client = type('MockRedis', (), {})
    redis_client._data = {}
    
    def setex(self, key, expiry, value):
        self._data[key] = value
        # 简单实现，不处理过期逻辑
        logger.info(f"在内存中设置键: {key}, 值: {value}, 过期时间: {expiry}秒")
    
    def get(self, key):
        return self._data.get(key)
    
    def exists(self, key):
        return key in self._data
    
    def delete(self, key):
        if key in self._data:
            del self._data[key]
            return 1
        return 0
    
    redis_client.setex = setex.__get__(redis_client)
    redis_client.get = get.__get__(redis_client)
    redis_client.exists = exists.__get__(redis_client)
    redis_client.delete = delete.__get__(redis_client)

# 验证码配置
CODE_LENGTH = int(os.getenv('VERIFICATION_CODE_LENGTH', 6))
CODE_EXPIRY = int(os.getenv('VERIFICATION_CODE_EXPIRY', 300))  # 5分钟

# 短信服务配置
SMS_API_KEY = os.getenv('SMS_API_KEY')
SMS_API_SECRET = os.getenv('SMS_API_SECRET')
SMS_SIGNATURE = os.getenv('SMS_SIGNATURE')
SMS_TEMPLATE_ID = os.getenv('SMS_TEMPLATE_ID')
# 新增：短信提供商与区域配置（默认使用阿里云）
SMS_PROVIDER = os.getenv('SMS_PROVIDER', 'aliyun')
ALIYUN_REGION_ID = os.getenv('ALIYUN_REGION_ID', 'cn-hangzhou')


def generate_verification_code(length=CODE_LENGTH):
    """生成指定长度的随机验证码"""
    digits = string.digits
    return ''.join(random.choice(digits) for _ in range(length))


def send_sms(phone_number, verification_code):
    """发送短信验证码（优先使用阿里云 Tea SDK，失败回退旧SDK）"""
    try:
        if SMS_PROVIDER.lower() == 'aliyun':
            # 优先使用阿里云 Tea SDK (Dysmsapi 20170525)
            try:
                from alibabacloud_dysmsapi20170525.client import Client as DysmsClient
                from alibabacloud_credentials.client import Client as CredentialClient
                from alibabacloud_tea_openapi import models as open_api_models
                from alibabacloud_dysmsapi20170525 import models as dys_models
                from alibabacloud_tea_util import models as util_models
            except ImportError:
                dysms_tea_available = False
            else:
                dysms_tea_available = True
            
            if dysms_tea_available:
                # 使用 Credentials 默认凭据链（更安全）。若失败且提供了 AK，则使用 AK。
                client = None
                try:
                    credential = CredentialClient()
                    config = open_api_models.Config(credential=credential)
                    config.endpoint = 'dysmsapi.aliyuncs.com'
                    client = DysmsClient(config)
                except Exception:
                    if SMS_API_KEY and SMS_API_SECRET:
                        config = open_api_models.Config(
                            access_key_id=SMS_API_KEY,
                            access_key_secret=SMS_API_SECRET,
                        )
                        config.endpoint = 'dysmsapi.aliyuncs.com'
                        client = DysmsClient(config)
                if client is None:
                    return False, '无法初始化阿里云凭据，请配置凭据链或设置AccessKey'
                # 构造请求
                req = dys_models.SendSmsRequest(
                    phone_numbers=phone_number,
                    sign_name=SMS_SIGNATURE,
                    template_code=SMS_TEMPLATE_ID,
                    template_param=json.dumps({"code": verification_code})
                )
                try:
                    resp = client.send_sms_with_options(req, util_models.RuntimeOptions())
                    body = getattr(resp, 'body', None) or {}
                    code = getattr(body, 'code', None) if hasattr(body, 'code') else (body.get('Code') if isinstance(body, dict) else None)
                    message = getattr(body, 'message', None) if hasattr(body, 'message') else (body.get('Message') if isinstance(body, dict) else None)
                    if code == 'OK':
                        return True, '验证码发送成功'
                    else:
                        logger.error(f"阿里云短信失败: Code={code}, Message={message}")
                        return False, f"发送失败: {message or '未知错误'}"
                except Exception as e:
                    logger.error(f"阿里云短信发送异常: {str(e)}")
                    return False, f"发送失败: {str(e)}"
            
            # 回退至旧版SDK (CommonRequest 2017-05-25)
            try:
                from aliyunsdkcore.client import AcsClient
                from aliyunsdkcore.request import CommonRequest
            except ImportError:
                # 依赖不可用时给出提示
                return False, "未安装阿里云SDK，请安装: alibabacloud_dysmsapi20170525, alibabacloud_credentials, alibabacloud_tea_openapi, alibabacloud_tea_util 或 aliyun-python-sdk-core, aliyun-python-sdk-dysmsapi"
            if not all([SMS_API_KEY, SMS_API_SECRET, SMS_SIGNATURE, SMS_TEMPLATE_ID]):
                return False, "短信服务配置缺失，请设置 SMS_API_KEY/SMS_API_SECRET/SMS_SIGNATURE/SMS_TEMPLATE_ID"
            try:
                client = AcsClient(SMS_API_KEY, SMS_API_SECRET, ALIYUN_REGION_ID)
                request = CommonRequest()
                request.set_accept_format('json')
                request.set_domain('dysmsapi.aliyuncs.com')
                request.set_method('POST')
                request.set_protocol_type('https')
                request.set_version('2017-05-25')
                request.set_action_name('SendSms')
                request.add_query_param('PhoneNumbers', phone_number)
                request.add_query_param('SignName', SMS_SIGNATURE)
                request.add_query_param('TemplateCode', SMS_TEMPLATE_ID)
                request.add_query_param('TemplateParam', json.dumps({"code": verification_code}))
                response = client.do_action_with_exception(request)
                payload = response.decode('utf-8') if isinstance(response, (bytes, bytearray)) else response
                result = json.loads(payload)
                if result.get('Code') == 'OK':
                    return True, "验证码发送成功"
                else:
                    msg = result.get('Message', '未知错误')
                    logger.error(f"阿里云短信发送失败: Code={result.get('Code')}, Message={msg}")
                    return False, f"发送失败: {msg}"
            except Exception as e:
                logger.error(f"阿里云短信发送异常: {str(e)}")
                return False, f"发送失败: {str(e)}"
        else:
            # 模拟短信发送（开发/测试环境）
            print(f"[模拟] 向 {phone_number} 发送验证码: {verification_code}")
            return True, "验证码发送成功（模拟）"
    except Exception as e:
        logger.error(f"发送短信失败: {str(e)}")
        return False, f"发送失败: {str(e)}"


def store_verification_code(phone_number, code):
    """将验证码存储到Redis中"""
    key = f"verification_code:{phone_number}"
    redis_client.setex(key, CODE_EXPIRY, code)


@app.route('/api/send-verification-code', methods=['POST'])
def send_verification_code():
    """发送验证码的API接口"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data or 'phone_number' not in data:
            return jsonify({
                'success': False,
                'message': '请提供手机号码'
            }), 400
        
        phone_number = data['phone_number']
        
        # 验证手机号格式（这里使用简单的验证，实际应用中可以使用更复杂的验证）
        if not phone_number.isdigit() or len(phone_number) != 11:
            return jsonify({
                'success': False,
                'message': '请提供有效的手机号码'
            }), 400
        
        # 检查是否在冷却期（避免频繁发送）
        cool_down_key = f"cool_down:{phone_number}"
        if redis_client.exists(cool_down_key):
            return jsonify({
                'success': False,
                'message': '请稍后再试，验证码发送过于频繁'
            }), 429
        
        # 生成验证码
        verification_code = generate_verification_code()
        
        # 发送短信
        success, message = send_sms(phone_number, verification_code)
        
        if success:
            # 存储验证码
            store_verification_code(phone_number, verification_code)
            
            # 设置冷却期（60秒内不能重复发送）
            redis_client.setex(cool_down_key, 60, '1')
            
            return jsonify({
                'success': True,
                'message': message
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 500
    
    except Exception as e:
        print(f"发送验证码时出错: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'服务器内部错误: {str(e)}'
        }), 500


@app.route('/api/get-verification-code', methods=['GET', 'POST'])
def get_verification_code():
    """获取验证码内容的API接口"""
    try:
        # 支持GET和POST两种请求方式
        if request.method == 'GET':
            phone_number = request.args.get('phone_number')
        else:
            data = request.get_json()
            phone_number = data.get('phone_number') if data else None
        
        if not phone_number:
            return jsonify({
                'success': False,
                'message': '请提供手机号码'
            }), 400
        
        # 验证手机号格式
        if not phone_number.isdigit() or len(phone_number) != 11:
            return jsonify({
                'success': False,
                'message': '请提供有效的手机号码'
            }), 400
        
        # 从存储中获取验证码
        key = f"verification_code:{phone_number}"
        stored_code = redis_client.get(key)
        
        if stored_code is None:
            return jsonify({
                'success': False,
                'message': '验证码不存在或已过期'
            }), 404
        
        logger.info(f"获取手机号 {phone_number} 的验证码")
        return jsonify({
            'success': True,
            'message': '获取验证码成功',
            'verification_code': stored_code
        }), 200
    
    except Exception as e:
        logger.error(f"获取验证码时出错: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'服务器内部错误: {str(e)}'
        }), 500


@app.route('/api/verify-code', methods=['POST'])
def verify_code():
    """验证验证码的API接口"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data or 'phone_number' not in data or 'code' not in data:
            return jsonify({
                'success': False,
                'message': '请提供手机号码和验证码'
            }), 400
        
        phone_number = data['phone_number']
        code = data['code']
        
        # 从Redis获取验证码
        key = f"verification_code:{phone_number}"
        stored_code = redis_client.get(key)
        
        if stored_code is None:
            return jsonify({
                'success': False,
                'message': '验证码已过期或不存在'
            }), 400
        
        # 由于redis_client配置了decode_responses=True，不需要再解码
        if stored_code == code:
            # 验证成功后删除验证码
            redis_client.delete(key)
            return jsonify({
                'success': True,
                'message': '验证码验证成功'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': '验证码错误'
            }), 400
    
    except Exception as e:
        print(f"验证验证码时出错: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'服务器内部错误: {str(e)}'
        }), 500


if __name__ == '__main__':
    logger.info("启动验证码发送服务...")
    logger.info(f"服务将运行在 http://0.0.0.0:5000")
    logger.info(f"验证码长度: {CODE_LENGTH}位")
    logger.info(f"验证码过期时间: {CODE_EXPIRY}秒")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except KeyboardInterrupt:
        logger.info("服务已手动停止")
    except Exception as e:
        logger.error(f"服务启动失败: {str(e)}")