from datetime import date

from backend.domain.models.document import Document, DocumentMetadata


SAMPLE_DOCUMENTS = [
    Document(
        doc_id="rep-ningde-2025-p12",
        content=(
            "宁德时代 2025 年海外业务保持增长，海外客户结构持续优化。"
            "研报测算海外收入占比约为 32%，较上一年提升 5 个百分点。"
            "公司强调欧洲储能与动力电池订单是主要增量来源。"
        ),
        metadata=DocumentMetadata(
            report_id="rep-ningde-2025",
            title="宁德时代全球化业务跟踪报告",
            company="宁德时代",
            industry="新能源",
            report_date=date(2025, 8, 12),
            analyst="示例证券研究所",
            page_number=12,
            doc_type="点评",
        ),
    ),
    Document(
        doc_id="rep-semi-2025-p4",
        content=(
            "半导体行业 2025 年库存周期进入修复阶段，先进封装、AI 服务器链条需求更强。"
            "多数公司仍提示价格波动和海外限制政策风险。"
            "研报建议关注资本开支恢复对设备材料环节的拉动，但未给出未来股价预测。"
        ),
        metadata=DocumentMetadata(
            report_id="rep-semi-2025",
            title="半导体行业 2025 年中期策略",
            industry="半导体",
            report_date=date(2025, 6, 20),
            analyst="示例证券研究所",
            page_number=4,
            doc_type="策略",
        ),
    ),
    Document(
        doc_id="rep-bank-2024-p8",
        content=(
            "银行业净息差仍处低位，资产质量整体平稳。"
            "股份行零售贷款增速放缓，对公信贷投放集中在制造业和绿色金融。"
            "报告认为利润弹性取决于负债成本改善与拨备释放节奏。"
        ),
        metadata=DocumentMetadata(
            report_id="rep-bank-2024",
            title="银行业经营质量观察",
            industry="银行",
            report_date=date(2024, 11, 5),
            analyst="示例证券研究所",
            page_number=8,
            doc_type="行业深度",
        ),
    ),
    Document(
        doc_id="rep-solar-2025-p6",
        content=(
            "光伏产业链 2025 年仍面临供给出清压力，硅料和组件价格处于低位。"
            "龙头企业通过一体化和海外渠道维持份额。"
            "研报提示盈利拐点需要观察库存去化、落后产能退出和终端装机节奏。"
        ),
        metadata=DocumentMetadata(
            report_id="rep-solar-2025",
            title="光伏产业链供需再平衡专题",
            industry="新能源",
            report_date=date(2025, 3, 18),
            analyst="示例证券研究所",
            page_number=6,
            doc_type="专题",
        ),
    ),
]
