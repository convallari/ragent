from pydantic import BaseModel, Field


class PromptTemplate(BaseModel):
    name: str
    version: str = "1.0"
    system: str
    user: str
    few_shot_examples: list[dict] = Field(default_factory=list)

    def format(self, **variables: object) -> str:
        return f"System:\n{self.system}\n\nUser:\n{self.user.format(**variables)}"


class PromptRegistry:
    def __init__(self) -> None:
        self._templates: dict[str, PromptTemplate] = {}
        self.register(
            PromptTemplate(
                name="final_answer",
                system=(
                    "你是一位严谨的金融研报分析师。只能根据提供的研报片段回答，"
                    "必须标注来源，禁止给出买入、卖出、持有等投资建议。"
                    "如果资料不足，回答“依据现有研报无法回答”。"
                ),
                user=(
                    "研报片段:\n{context}\n\n"
                    "问题: {question}\n\n"
                    "请用中文给出简洁答案，并在相关句子末尾使用 [来源: doc_id]。"
                ),
            )
        )

    def register(self, template: PromptTemplate) -> None:
        self._templates[template.name] = template

    def get_template(self, name: str) -> PromptTemplate:
        if name not in self._templates:
            raise KeyError(f"Prompt template not found: {name}")
        return self._templates[name]

    def list_templates(self) -> list[PromptTemplate]:
        return list(self._templates.values())
