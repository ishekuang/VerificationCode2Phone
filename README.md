# 验证码发送服务

这是一个基于Python Flask的验证码发送服务，提供HTTP API接口用于向目标手机发送验证码和验证用户输入的验证码。

## 功能特性

- 提供API接口发送短信验证码
- 提供API接口验证验证码
- 使用Redis存储验证码，支持设置过期时间
- 实现发送频率限制，防止滥用
- 可配置的验证码长度和过期时间
- 支持各种短信服务提供商集成（需自行实现具体API调用）

## 技术栈

- Python 3.7+
- Flask 2.3.2
- Redis 4.6.0
- python-dotenv

## 安装步骤

1. 克隆或下载本项目到本地

2. 安装依赖包：

```bash
pip install -r requirements.txt
```

3. 配置环境变量：

复制 `.env.example` 文件为 `.env`，并根据实际情况修改配置：

```bash
cp .env.example .env
# 编辑 .env 文件，填写相关配置
```

4. 确保Redis服务已经启动

## 配置说明

在 `.env` 文件中，你可以配置以下参数：

- **短信服务配置**：
  - `SMS_API_KEY`: 短信服务API密钥
  - `SMS_API_SECRET`: 短信服务API密钥密码
  - `SMS_SIGNATURE`: 短信签名
  - `SMS_TEMPLATE_ID`: 短信模板ID

- **Redis配置**：
  - `REDIS_HOST`: Redis服务器地址
  - `REDIS_PORT`: Redis端口
  - `REDIS_PASSWORD`: Redis密码
  - `REDIS_DB`: Redis数据库索引

- **验证码配置**：
  - `VERIFICATION_CODE_LENGTH`: 验证码长度，默认为6位
  - `VERIFICATION_CODE_EXPIRY`: 验证码过期时间（秒），默认为300秒（5分钟）

## 使用方法

### 启动服务

```bash
flask run
```

或

```bash
python app.py
```

服务将在 http://localhost:5000 启动

### API接口

#### 1. 发送验证码

**URL**: `/api/send-verification-code`
**方法**: `POST`
**请求体**:

```json
{
  "phone_number": "13800138000"
}
```

**成功响应**:

```json
{
  "success": true,
  "message": "验证码发送成功"
}
```

**失败响应**:

```json
{
  "success": false,
  "message": "错误信息"
}
```

#### 2. 获取验证码内容

**URL**: `/api/get-verification-code`
**方法**: `GET` 或 `POST`

**GET请求参数**:
- `phone_number`: 手机号码

**POST请求体**:
```json
{
  "phone_number": "13800138000"
}
```

**成功响应**:

```json
{
  "success": true,
  "message": "获取验证码成功",
  "verification_code": "123456"
}
```

**失败响应**:

```json
{
  "success": false,
  "message": "验证码不存在或已过期"
}
```

#### 3. 验证验证码

**URL**: `/api/verify-code`
**方法**: `POST`
**请求体**:

```json
{
  "phone_number": "13800138000",
  "code": "123456"
}
```

**成功响应**:

```json
{
  "success": true,
  "message": "验证码验证成功"
}
```

**失败响应**:

```json
{
  "success": false,
  "message": "错误信息"
}```

## 集成短信服务

当前项目中的短信发送功能是模拟实现的。要集成真实的短信服务，你需要：

1. 注册并获取短信服务提供商的API密钥
2. 在 `.env` 文件中配置相关参数
3. 修改 `app.py` 中的 `send_sms` 函数，实现具体的API调用

## 阿里云短信配置
- 设置环境变量：
  - `SMS_PROVIDER=aliyun`
  - `SMS_API_KEY`（AccessKeyId）
  - `SMS_API_SECRET`（AccessKeySecret）
  - `SMS_SIGNATURE`（短信签名）
  - `SMS_TEMPLATE_ID`（短信模板Code）
  - `ALIYUN_REGION_ID=cn-hangzhou`（默认）
- 安装依赖：`python -m pip install aliyun-python-sdk-core aliyun-python-sdk-dysmsapi`
- 启动服务后，调用 `POST /api/send-verification-code` 即会通过阿里云发送验证码。

### 兼容与回退
- 如果 `SMS_PROVIDER!=aliyun` 或缺少依赖/配置，将自动使用模拟发送（仅用于开发）。
- 生产环境请务必配置完整并确保依赖已安装。

### 常见问题
- 依赖安装失败：使用 `python -m pip install -r requirements.txt` 或逐包安装。
- 返回非 `OK`：检查签名、模板、模板变量与审核状态；确认手机号格式与国内/国际短信开通情况。
- 频率限制：服务内置每号码60秒冷却；可在 Redis 中调整或扩展限流策略。
def send_sms(phone_number, verification_code):
    """使用阿里云短信服务发送验证码"""
    from aliyunsdkcore.client import AcsClient
    from aliyunsdkcore.request import CommonRequest
    
    client = AcsClient(SMS_API_KEY, SMS_API_SECRET, 'default')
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
    request.add_query_param('TemplateParam', f'{{"code":"{verification_code}"}}')
    
    try:
        response = client.do_action_with_exception(request)
        result = json.loads(response.decode('utf-8'))
        if result.get('Code') == 'OK':
            return True, "验证码发送成功"
        else:
            return False, f"发送失败: {result.get('Message', '未知错误')}"
    except Exception as e:
        print(f"发送短信失败: {str(e)}")
        return False, f"发送失败: {str(e)}"
## 部署说明

在生产环境中部署时，建议：

1. 使用Gunicorn或uWSGI作为WSGI服务器
2. 使用Nginx作为反向代理
3. 配置SSL证书，启用HTTPS
4. 确保Redis服务安全配置
5. 增加更多的安全措施，如IP限制、请求频率限制等

## 注意事项

1. 本项目默认使用的是模拟短信发送，实际应用中需要集成真实的短信服务
2. 在生产环境中，建议关闭调试模式
3. 请妥善保管API密钥等敏感信息
4. 建议定期更新依赖包以确保安全性