"""
用户配置相关测试
"""
import pytest


class TestUserConfig:
    """用户配置测试"""

    def test_save_feishu_config(self, client, auth_headers):
        """测试保存飞书配置"""
        response = client.post(
            "/api/v1/user/config",
            json={
                "platform": "feishu",
                "config": {
                    "app_id": "test_app_id",
                    "app_secret": "test_secret",
                    "tenant_key": "test_tenant"
                },
                "enabled": True
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_save_dingtalk_config(self, client, auth_headers):
        """测试保存钉钉配置"""
        response = client.post(
            "/api/v1/user/config",
            json={
                "platform": "dingtalk",
                "config": {
                    "client_id": "test_client_id",
                    "client_secret": "test_secret"
                },
                "enabled": True
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_save_wecom_config(self, client, auth_headers):
        """测试保存企微配置"""
        response = client.post(
            "/api/v1/user/config",
            json={
                "platform": "wecom",
                "config": {
                    "corp_id": "test_corp_id",
                    "agent_id": "test_agent_id",
                    "secret": "test_secret"
                },
                "enabled": True
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_save_config_missing_field(self, client, auth_headers):
        """测试保存配置缺少必填字段"""
        response = client.post(
            "/api/v1/user/config",
            json={
                "platform": "feishu",
                "config": {"app_id": "test_app_id"},  # 缺少 app_secret
                "enabled": True
            },
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_get_configs(self, client, auth_headers):
        """测试获取用户配置"""
        # 先保存配置
        client.post(
            "/api/v1/user/config",
            json={
                "platform": "feishu",
                "config": {"app_id": "test", "app_secret": "secret"},
                "enabled": True
            },
            headers=auth_headers
        )

        # 获取配置
        response = client.get("/api/v1/user/config", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "configs" in data
        assert len(data["configs"]) >= 1

    def test_get_configs_unauthorized(self, client):
        """测试未授权获取配置"""
        response = client.get("/api/v1/user/config")
        assert response.status_code == 403

    def test_delete_config(self, client, auth_headers):
        """测试删除配置"""
        # 先保存配置
        client.post(
            "/api/v1/user/config",
            json={
                "platform": "feishu",
                "config": {"app_id": "test", "app_secret": "secret"},
                "enabled": True
            },
            headers=auth_headers
        )

        # 删除配置
        response = client.delete("/api/v1/user/config/feishu", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_enable_disable_config(self, client, auth_headers):
        """测试启用/禁用配置"""
        # 先保存配置
        client.post(
            "/api/v1/user/config",
            json={
                "platform": "feishu",
                "config": {"app_id": "test", "app_secret": "secret"},
                "enabled": True
            },
            headers=auth_headers
        )

        # 禁用配置
        response = client.put(
            "/api/v1/user/config/feishu/enable?enabled=false",
            headers=auth_headers
        )
        assert response.status_code == 200

        # 启用配置
        response = client.put(
            "/api/v1/user/config/feishu/enable?enabled=true",
            headers=auth_headers
        )
        assert response.status_code == 200