import requests
import json
import time

BASE_URL = 'http://localhost:5000/api'

def test_send_and_get_verification_code():
    """测试发送验证码并获取验证码内容"""
    phone_number = '13800138000'
    
    # 1. 发送验证码
    print(f"1. 向 {phone_number} 发送验证码...")
    send_response = requests.post(
        f"{BASE_URL}/send-verification-code",
        json={'phone_number': phone_number}
    )
    
    if send_response.status_code != 200:
        print(f"发送验证码失败: {send_response.status_code}")
        print(send_response.json())
        return
    
    print("发送验证码成功")
    print(send_response.json())
    print()
    
    # 2. 获取验证码内容（使用GET请求）
    print(f"2. 使用GET请求获取 {phone_number} 的验证码...")
    get_response = requests.get(
        f"{BASE_URL}/get-verification-code",
        params={'phone_number': phone_number}
    )
    
    if get_response.status_code != 200:
        print(f"获取验证码失败: {get_response.status_code}")
        print(get_response.json())
        return
    
    get_data = get_response.json()
    print(f"获取验证码成功")
    print(f"验证码内容: {get_data.get('verification_code')}")
    print()
    
    # 3. 使用POST请求获取验证码
    print(f"3. 使用POST请求获取 {phone_number} 的验证码...")
    get_response_post = requests.post(
        f"{BASE_URL}/get-verification-code",
        json={'phone_number': phone_number}
    )
    
    if get_response_post.status_code != 200:
        print(f"POST请求获取验证码失败: {get_response_post.status_code}")
        print(get_response_post.json())
        return
    
    get_data_post = get_response_post.json()
    print(f"POST请求获取验证码成功")
    print(f"验证码内容: {get_data_post.get('verification_code')}")
    print()
    
    # 4. 验证验证码是否正确
    verification_code = get_data.get('verification_code')
    print(f"4. 验证验证码 {verification_code}...")
    verify_response = requests.post(
        f"{BASE_URL}/verify-code",
        json={
            'phone_number': phone_number,
            'code': verification_code
        }
    )
    
    if verify_response.status_code != 200:
        print(f"验证失败: {verify_response.status_code}")
        print(verify_response.json())
        return
    
    print("验证码验证成功")
    print(verify_response.json())
    print()
    
    # 5. 验证后再次获取验证码（应该失败，因为验证成功后验证码已删除）
    print(f"5. 验证后再次获取验证码（应该失败）...")
    get_after_verify = requests.get(
        f"{BASE_URL}/get-verification-code",
        params={'phone_number': phone_number}
    )
    
    print(f"响应状态码: {get_after_verify.status_code}")
    print(get_after_verify.json())

if __name__ == '__main__':
    print("开始测试获取验证码API...")
    print("==================================")
    test_send_and_get_verification_code()
    print("==================================")
    print("测试完成！")