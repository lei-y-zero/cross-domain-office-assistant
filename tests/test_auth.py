"""
认证相关测试
"""
import pytest


class TestAuth:
    """认证测试"""

    def test_register_success(self, client):
        """测试成功注册"""
        response = client.post(
            "/api/v1/auth/register",
            json={"username": "newuser", "password": "password123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data
        assert data["user_id"] > 0

    def test_register_duplicate_username(self, client, test_user):
        """测试重复用户名注册"""
        response = client.post(
            "/api/v1/auth/register",
            json={"username": "testuser", "password": "password123"}
        )
        assert response.status_code == 400
        assert "已存在" in response.json()["detail"]

    def test_register_invalid_username(self, client):
        """测试无效用户名"""
        response = client.post(
            "/api/v1/auth/register",
            json={"username": "ab", "password": "password123"}
        )
        assert response.status_code == 422  # 验证错误

    def test_login_success(self, client, test_user):
        """测试成功登录"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "password123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data

    def test_login_wrong_password(self, client, test_user):
        """测试错误密码"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "wrongpassword"}
        )
        assert response.status_code == 401

    def test_login_nonexistent_user(self, client):
        """测试登录不存在的用户"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "nonexistent", "password": "password123"}
        )
        assert response.status_code == 401


class TestHealthCheck:
    """健康检查测试"""

    def test_root(self, client):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data

    def test_health(self, client):
        """测试健康检查"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"