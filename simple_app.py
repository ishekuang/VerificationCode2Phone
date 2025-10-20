from flask import Flask, request, jsonify
import os

app = Flask(__name__)

@app.route('/api/send-verification-code', methods=['POST'])
def send_verification_code():
    try:
        data = request.get_json()
        if not data or 'phone_number' not in data:
            return jsonify({
                'success': False,
                'message': '请提供手机号码'
            }), 400
        
        phone_number = data['phone_number']
        print(f"收到发送验证码请求，手机号: {phone_number}")
        
        return jsonify({
            'success': True,
            'message': '验证码发送成功（模拟）',
            'simulated_code': '123456'  # 仅用于测试
        }), 200
        
    except Exception as e:
        print(f"错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'服务器内部错误: {str(e)}'
        }), 500

if __name__ == '__main__':
    print("启动简化版验证码服务...")
    app.run(host='0.0.0.0', port=5000, debug=True)