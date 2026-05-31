import { useEffect, useState } from "react";
import { Button, Card, Form, Input, Space, Table, Tag, message } from "antd";

import type { PromptTemplate } from "../../types";
import { listPrompts, reindexReports, savePrompt, getTaskStatus } from "../../api/admin";

export function Admin({ activeKey, onNavigate }: { activeKey: string; onNavigate: (key: string) => void }) {
  const [form] = Form.useForm<PromptTemplate>();
  const [prompts, setPrompts] = useState<PromptTemplate[]>([]);
  const [loading, setLoading] = useState(false);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [taskState, setTaskState] = useState<string | null>(null);

  async function loadPrompts() {
    setLoading(true);
    try {
      const items = await listPrompts();
      setPrompts(items);
    } catch (error) {
      message.error(error instanceof Error ? error.message : "加载失败");
    } finally {
      setLoading(false);
    }
  }

  async function submitPrompt(values: PromptTemplate) {
    try {
      await savePrompt(values);
      message.success("Prompt 已保存");
      await loadPrompts();
    } catch (error) {
      message.error(error instanceof Error ? error.message : "保存失败");
    }
  }

  async function startReindex() {
    try {
      const result = await reindexReports();
      setTaskId(result.task_id);
      setTaskState("PENDING");
    } catch (error) {
      message.error(error instanceof Error ? error.message : "提交失败");
    }
  }

  async function refreshTask() {
    if (!taskId) return;
    try {
      const result = await getTaskStatus(taskId);
      setTaskState(result.state);
    } catch (error) {
      message.error(error instanceof Error ? error.message : "任务查询失败");
    }
  }

  useEffect(() => {
    loadPrompts();
  }, []);

  return (
    <main className="appShell">
      <section className="adminPane">
        <header className="topBar">
          <div>
            <h1>Admin 控制台</h1>
            <p>Prompt 管理与索引维护</p>
          </div>
          <Space wrap>
            <Button type={activeKey === "chat" ? "primary" : "default"} onClick={() => onNavigate("chat")}>
              Chat
            </Button>
            <Button type={activeKey === "reports" ? "primary" : "default"} onClick={() => onNavigate("reports")}>
              Reports
            </Button>
            <Button
              type={activeKey === "evaluation" ? "primary" : "default"}
              onClick={() => onNavigate("evaluation")}
            >
              Evaluation
            </Button>
            <Button type={activeKey === "admin" ? "primary" : "default"} onClick={() => onNavigate("admin")}>
              Admin
            </Button>
          </Space>
        </header>

        <div className="adminGrid">
          <Card title="Prompt 列表" className="panel">
            <Table
              size="small"
              rowKey={(item) => `${item.name}-${item.version}`}
              loading={loading}
              dataSource={prompts}
              columns={[
                { title: "名称", dataIndex: "name" },
                { title: "版本", dataIndex: "version", render: (value) => <Tag color="blue">{value}</Tag> }
              ]}
              pagination={false}
            />
          </Card>

          <Card title="编辑 Prompt" className="panel">
            <Form form={form} layout="vertical" onFinish={submitPrompt}>
              <Form.Item name="name" label="名称" rules={[{ required: true, message: "请输入名称" }]}
>
                <Input placeholder="final_answer" />
              </Form.Item>
              <Form.Item name="version" label="版本" rules={[{ required: true, message: "请输入版本" }]}
>
                <Input placeholder="1.0" />
              </Form.Item>
              <Form.Item name="system" label="System Prompt" rules={[{ required: true, message: "请输入 system" }]}
>
                <Input.TextArea autoSize={{ minRows: 4, maxRows: 10 }} />
              </Form.Item>
              <Form.Item name="user" label="User Prompt" rules={[{ required: true, message: "请输入 user" }]}
>
                <Input.TextArea autoSize={{ minRows: 4, maxRows: 10 }} />
              </Form.Item>
              <Button type="primary" htmlType="submit" block>
                保存
              </Button>
            </Form>
          </Card>

          <Card title="索引维护" className="panel">
            <Space direction="vertical" size={12} style={{ width: "100%" }}>
              <Button type="primary" onClick={startReindex}>
                重新构建研报索引
              </Button>
              {taskId ? (
                <Space wrap>
                  <Tag color={taskState === "SUCCESS" ? "green" : "orange"}>任务: {taskState}</Tag>
                  <Button onClick={refreshTask}>刷新状态</Button>
                </Space>
              ) : null}
            </Space>
          </Card>
        </div>
      </section>
    </main>
  );
}
