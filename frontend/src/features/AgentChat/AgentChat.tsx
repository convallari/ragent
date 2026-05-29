import { Button, Form, Input, Select, Space } from "antd";
import { SendOutlined } from "@ant-design/icons";

import { MessageBubble } from "../../components/Chat/MessageBubble";
import { useChatStream } from "../../hooks/useChatStream";
import { useChatStore } from "../../stores/chatStore";

export function AgentChat() {
  const [form] = Form.useForm();
  const { ask } = useChatStream();
  const { messages, streaming } = useChatStore();

  async function submit(values: { question: string; industry?: string }) {
    const preferences = values.industry ? { industry: values.industry } : {};
    form.setFieldValue("question", "");
    await ask(values.question, preferences);
  }

  return (
    <main className="appShell">
      <section className="chatPane">
        <header className="topBar">
          <div>
            <h1>金融研报 RAG Agent</h1>
            <p>基于研报片段检索、压缩、引用校验的可追溯问答</p>
          </div>
          <Select
            className="industrySelect"
            placeholder="行业过滤"
            allowClear
            options={[
              { label: "金融工程", value: "金融工程" },
              { label: "新能源", value: "新能源" },
              { label: "半导体", value: "半导体" },
              { label: "银行", value: "银行" }
            ]}
            onChange={(value) => form.setFieldValue("industry", value)}
          />
        </header>

        <div className="messages">
          {messages.length === 0 ? (
            <div className="emptyState">
              <h2>输入一个研报问题开始分析</h2>
              <p>例如：2025 年宁德时代海外营收占比是多少？</p>
            </div>
          ) : (
            messages.map((item) => <MessageBubble key={item.id} message={item} />)
          )}
        </div>

        <Form form={form} className="composer" onFinish={submit}>
          <Form.Item name="industry" hidden>
            <Input />
          </Form.Item>
          <Space.Compact className="composerInput">
            <Form.Item name="question" rules={[{ required: true, message: "请输入问题" }]} noStyle>
              <Input.TextArea
                autoSize={{ minRows: 1, maxRows: 4 }}
                placeholder="询问研报摘要、指标解释、行业对比..."
                disabled={streaming}
                onPressEnter={(event) => {
                  if (!event.shiftKey) {
                    event.preventDefault();
                    form.submit();
                  }
                }}
              />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={streaming} icon={<SendOutlined />} />
          </Space.Compact>
        </Form>
      </section>
    </main>
  );
}
