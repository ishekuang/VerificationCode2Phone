import unittest
import json
from unittest.mock import patch, MagicMock
from app import app, generate_verification_code

class VerificationCodeServiceTests(unittest.TestCase):
    
    def setUp(self):
        # 设置测试客户端
        app.config['TESTING'] = True
        self.client = app.test_client()
        
    @patch('app.redis_client')
    @patch('app.send_sms')
    def test_send_verification_code_success(self, mock_send_sms, mock_redis):
        """测试成功发送验证码"""
        # 配置模拟对象
        mock_redis.exists.return_value = False
        mock_send_sms.return_value = (True, "验证码发送成功")
        
        # 发送请求
        response = self.client.post(
            '/api/send-verification-code',
            data=json.dumps({'phone_number': '13800138000'}),
            content_type='application/json'
        )
        
        # 验证响应
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['message'], "验证码发送成功")
        
        # 验证方法调用
        mock_redis.exists.assert_called_once_with('cool_down:13800138000')
        mock_send_sms.assert_called_once()
        mock_redis.setex.assert_any_call(
            'verification_code:13800138000', 300, unittest.mock.ANY
        )
        mock_redis.setex.assert_any_call('cool_down:13800138000', 60, '1')
    
    def test_send_verification_code_missing_phone(self):
        """测试缺少手机号码"""
        response = self.client.post(
            '/api/send-verification-code',
            data=json.dumps({}),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], '请提供手机号码')
    
    def test_send_verification_code_invalid_phone(self):
        """测试无效的手机号码格式"""
        response = self.client.post(
            '/api/send-verification-code',
            data=json.dumps({'phone_number': '1234567890'}),  # 10位数字
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], '请提供有效的手机号码')
    
    @patch('app.redis_client')
    def test_send_verification_code_rate_limited(self, mock_redis):
        """测试发送频率限制"""
        # 配置Redis模拟对象，表示用户正在冷却期
        mock_redis.exists.return_value = True
        
        response = self.client.post(
            '/api/send-verification-code',
            data=json.dumps({'phone_number': '13800138000'}),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 429)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], '请稍后再试，验证码发送过于频繁')
    
    def test_generate_verification_code(self):
        """测试验证码生成函数"""
        code = generate_verification_code()
        self.assertEqual(len(code), 6)  # 默认为6位
        self.assertTrue(code.isdigit())  # 应为纯数字
        
        # 测试自定义长度
        code = generate_verification_code(4)
        self.assertEqual(len(code), 4)
        self.assertTrue(code.isdigit())

if __name__ == '__main__':
    unittest.main()