import { useEffect, useState } from "react";
import { Button, Card, Space, Table, Tag, message } from "antd";

import type { FeedbackItem } from "../../types";
import { listFeedback, runOfflineEvaluation } from "../../api/evaluation";
import { getTaskStatus } from "../../api/admin";

export function Evaluation({ activeKey, onNavigate }: { activeKey: string; onNavigate: (key: string) => void }) {
  const [feedback, setFeedback] = useState<FeedbackItem[]>([]);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [taskState, setTaskState] = useState<string | null>(null);
  const [taskResult, setTaskResult] = useState<any>(null);

  async function loadFeedback() {
    try {
      setFeedback(await listFeedback(50));
    } catch (error) {
      message.error(error instanceof Error ? error.message : "加载反馈失败");
    }
  }

  async function startEvaluation() {
    try {
      const result = await runOfflineEvaluation();
      setTaskId(result.task_id);
      setTaskState("PENDING");
      setTaskResult(null);
    } catch (error) {
      message.error(error instanceof Error ? error.message : "提交失败");
    }
  }

  async function refreshTask() {
    if (!taskId) return;
    try {
      const result = await getTaskStatus(taskId);
      setTaskState(result.state);
      if (result.state === "SUCCESS") {
        setTaskResult(result.result);
      }
    } catch (error) {
      message.error(error instanceof Error ? error.message : "任务查询失败");
    }
  }

  useEffect(() => {
    loadFeedback();
  }, []);

  return (
    <main className="appShell">
      <section className="adminPane">
        <header className="topBar">
          <div>
            <h1>Evaluation 面板</h1>
            <p>离线评估与用户反馈跟踪</p>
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
          <Card title="离线评估" className="panel">
            <Space direction="vertical" size={12} style={{ width: "100%" }}>
              <Button type="primary" onClick={startEvaluation}>
                运行离线评估
              </Button>
              {taskId ? (
                <Space wrap>
                  <Tag color={taskState === "SUCCESS" ? "green" : "orange"}>任务: {taskState}</Tag>
                  <Button onClick={refreshTask}>刷新状态</Button>
                </Space>
              ) : null}
              {taskResult ? (
                <pre className="jsonBlock">{JSON.stringify(taskResult.metrics, null, 2)}</pre>
              ) : null}
            </Space>
          </Card>

          <Card title="用户反馈" className="panel">
            <Table
              size="small"
              rowKey={(item) => `${item.session_id}-${item.message_id || ""}`}
              dataSource={feedback}
              columns={[
                { title: "Session", dataIndex: "session_id" },
                { title: "Rating", dataIndex: "rating", render: (value) => <Tag>{value}</Tag> },
                { title: "Comment", dataIndex: "comment" }
              ]}
              pagination={{ pageSize: 6 }}
            />
          </Card>
        </div>
      </section>
    </main>
  );
}
