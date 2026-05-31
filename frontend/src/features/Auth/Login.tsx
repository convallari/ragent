import { Button, Card, Form, Input, message } from "antd";

import { login } from "../../api/auth";

export function Login({ onSuccess }: { onSuccess: () => void }) {
  const [form] = Form.useForm();

  async function submit(values: { username: string; password: string }) {
    try {
      await login(values.username, values.password);
      onSuccess();
    } catch (error) {
      message.error(error instanceof Error ? error.message : "登录失败");
    }
  }

  return (
    <main className="authShell">
      <Card className="authCard" title="金融研报 RAG 登录">
        <Form form={form} layout="vertical" onFinish={submit}>
          <Form.Item name="username" label="用户名" rules={[{ required: true, message: "请输入用户名" }]}
>
            <Input placeholder="admin" />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true, message: "请输入密码" }]}
>
            <Input.Password placeholder="请输入密码" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            登录
          </Button>
        </Form>
      </Card>
    </main>
  );
}
