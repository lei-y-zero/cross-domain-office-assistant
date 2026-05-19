"""
ClawBot 相关测试
"""
import pytest


class TestClawBot:
    """ClawBot 桥接测试"""

    def test_health_check(self, client):
        """测试健康检查"""
        response = client.get("/api/v1/clawbot/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_bind_wechat_user(self, client, auth_headers):
        """测试绑定微信用户"""
        response = client.post(
            "/api/v1/clawbot/bind?from_user=user_123&user_id=1",
            headers=auth_headers
        )
        # 可能因为用户不存在而失败，但接口本身正常
        assert response.status_code in [200, 404]

    def test_unbind_wechat_user(self, client, auth_headers):
        """测试解绑微信用户"""
        response = client.delete(
            "/api/v1/clawbot/unbind/test_user",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_receive_message_unbound_user(self, client):
        """测试接收未绑定用户的消息"""
        response = client.post(
            "/api/v1/clawbot/receive",
            json={
                "from_user": "unknown_user_xxx",
                "content": "你好"
            }
        )
        # 未绑定用户应收到提示消息
        assert response.status_code == 200
        data = response.json()
        assert "reply" in data
        assert "未绑定" in data["reply"] or "注册" in data["reply"]


class TestAgent:
    """智能体测试"""

    def test_agent_run_unauthorized(self, client):
        """测试未授权执行任务"""
        response = client.post(
            "/api/v1/agent/run",
            json={"task": "你好"}
        )
        assert response.status_code == 403

    def test_get_history(self, client, auth_headers):
        """测试获取执行历史"""
        response = client.get(
            "/api/v1/agent/history",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert "logs" in response.json()