import { Button, Collapse, Space, Tag, Typography } from "antd";
import { LikeOutlined, DislikeOutlined } from "@ant-design/icons";

import { sendFeedback } from "../../api/chat";
import { useChatStore } from "../../stores/chatStore";
import type { ChatMessage } from "../../types";

const { Paragraph, Text } = Typography;

export function MessageBubble({ message }: { message: ChatMessage }) {
  const sessionId = useChatStore((state) => state.sessionId);
  const isAssistant = message.role === "assistant";

  return (
    <div className={`messageRow ${message.role}`}>
      <div className="messageBubble">
        <Paragraph className="messageText">{message.content || "..."}</Paragraph>
        {isAssistant && message.citations.length > 0 ? (
          <Collapse
            size="small"
            ghost
            items={[
              {
                key: "citations",
                label: `引用片段 ${message.citations.length}`,
                children: (
                  <Space direction="vertical" size={10} className="citationList">
                    {message.citations.map((citation) => (
                      <div className="citation" key={citation.doc_id}>
                        <Space wrap>
                          <Tag color="blue">{citation.doc_id}</Tag>
                          <Text strong>{citation.title}</Text>
                          {citation.page ? <Text type="secondary">p.{citation.page}</Text> : null}
                        </Space>
                        <Paragraph className="snippet">{citation.snippet}</Paragraph>
                      </div>
                    ))}
                  </Space>
                )
              }
            ]}
          />
        ) : null}
        {isAssistant && sessionId ? (
          <Space className="feedback">
            <Button aria-label="有用" icon={<LikeOutlined />} onClick={() => sendFeedback(sessionId, "useful")} />
            <Button aria-label="无用" icon={<DislikeOutlined />} onClick={() => sendFeedback(sessionId, "not_useful")} />
          </Space>
        ) : null}
      </div>
    </div>
  );
}
