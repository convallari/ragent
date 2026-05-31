import { useState } from "react";
import { Button, Card, Form, Input, Space, Table, Tag, message } from "antd";

import type { ReportItem } from "../../types";
import { searchReports } from "../../api/reports";

export function ReportView({ activeKey, onNavigate }: { activeKey: string; onNavigate: (key: string) => void }) {
  const [form] = Form.useForm();
  const [items, setItems] = useState<ReportItem[]>([]);
  const [loading, setLoading] = useState(false);

  async function submit(values: { query?: string; industry?: string; company?: string }) {
    setLoading(true);
    try {
      const result = await searchReports(values);
      setItems(result);
    } catch (error) {
      message.error(error instanceof Error ? error.message : "检索失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="appShell">
      <section className="adminPane">
        <header className="topBar">
          <div>
            <h1>研报库</h1>
            <p>检索与浏览已索引的研报片段</p>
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

        <Card title="研报检索" className="panel">
          <Form form={form} layout="inline" onFinish={submit} className="reportSearch">
            <Form.Item name="query">
              <Input placeholder="关键词" allowClear />
            </Form.Item>
            <Form.Item name="industry">
              <Input placeholder="行业" allowClear />
            </Form.Item>
            <Form.Item name="company">
              <Input placeholder="公司" allowClear />
            </Form.Item>
            <Button type="primary" htmlType="submit">
              搜索
            </Button>
          </Form>
        </Card>

        <Card title="结果列表" className="panel">
          <Table
            rowKey={(item) => item.doc_id}
            loading={loading}
            dataSource={items}
            columns={[
              { title: "Doc ID", dataIndex: "doc_id" },
              { title: "标题", dataIndex: "title" },
              { title: "行业", dataIndex: "industry", render: (value) => <Tag>{value || "-"}</Tag> },
              { title: "页码", dataIndex: "page" },
              { title: "片段", dataIndex: "snippet" }
            ]}
            pagination={{ pageSize: 8 }}
          />
        </Card>
      </section>
    </main>
  );
}
