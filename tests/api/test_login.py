import requests
# 1. 登录接口地址
url="http://localhost:8000/api/v1/auth/login/"

# 2. 构造测试数据：正确邮箱 + 空密码
data={
    "email": "demo-attendee@ticket.example",
    "password": ""
}

# 3. 向后端发送 POST 请求
response=requests.post(url,json=data,timeout=10)

# 4. 查看服务器的真实响应
print("HTTP 状态码：", response.status_code)
print("响应内容：", response.json())