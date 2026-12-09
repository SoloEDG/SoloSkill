"""Record independent P5 triage and retire known-failing current prompt sets."""
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / ".pinru-audits"
HERE = Path(__file__).resolve().parent
HISTORICAL = HERE / "historical"
COUNT = {"generation": 10, "feature": 10, "bug": 2}

# A = below difficult, U = evidence insufficient. Order: G1..G10,F1..F10,B1..B2.
LEVELS = {
    "adc-011": "AAA AAA AAA UUU UAA AAA UUU AAA AAA UUU UUU UUU AAA AAA AAA AAA UUU UUU AAA AAA AAA AAA".split(),
    "adc-012": "AAA UUU UUA AAA UUU UUU UUU UUA AAA AAA UUU AAA AAA UUA AAA UUU UUU AAA UUA AAA AAA AAA".split(),
    "adc-013": "AAA AAA AAA UAA UUA AAA AAA AAA UAA UAU AAA AAA AAA AAA AAA AAA UUU AAA AAA AAA AAA AAA".split(),
    "adc-014": "AAA AAA AAA AAA AAA UAA AAA UUU AAA AAA AAA AAA AAA AAA AAA AAA AAA AAA AAA AAA AAA AAA".split(),
    "adc-015": "AAA UUU AAA UUU AAA AAA UUU UUU AAA AAA AAA AAA AAA AAA AAA AAA AAA AAA UAA AAA AAA AAA".split(),
}
REASONS = {
    "adc-011": [
        "加权分子分母可直接累计", "标量参数扩成向量即可", "两任务分开计数后合并即可",
        "异步提交与超时入口不存在", "低精度只形成精度/资源比较", "外层重复运行即可",
        "缺持久提交与恢复入口", "合并后统一限制是直接正确方案", "设备只是标记，集中动量即可",
        "缺真实片段输入与重发", "设备持续发送入口不存在", "跨周期长样本的正确边界未定义",
        "已有局部统计可直接对照", "追加不可变记录即可", "增加来源计数器即可",
        "逐 Token 可加，片段求和即可", "网络重送入口不存在", "故障入口不存在且与提交题重复",
        "保存每步结果即可", "无慢设备，设备只是标签", "真实缺陷但重复身份检查是局部修复",
        "真实缺陷但有限性扫描是局部修复"],
    "adc-012": [
        "完整性字段加结束校验即可", "缺片段身份与旧代次边界", "单流暂停和无损继续的契约未定",
        "每通道增量文本解码即可", "业务记录格式与边界未定义", "需验证拒绝后排空和恢复",
        "缺持久交付与重放入口", "坏帧头后无同步锚，安全恢复不可证", "同步返回，无交付取消竞争",
        "已有消息跨交错帧能力", "帧不携带代次，旧帧无法辨认", "加通道完成计数即可",
        "增加切分测试夹具即可", "闲置期限只是局部生命周期，半帧归属未定",
        "保存输入偏移和事件即可", "全局容量/隔离可能冲突但缺预算与失败语义",
        "缺消费确认边界", "增加随机夹具和基准即可", "与通道暂停题同核心且单流无流控",
        "逐前缀对照即可", "真实缺陷但检查通道残留即可", "真实缺陷但拒绝未取消重开即可"],
    "adc-013": [
        "通用位读取可处理位宽与边界", "零点缩放是局部数值变换", "行边界索引即可",
        "缺真实矩阵消费者，两路线主要差资源", "完整缓冲统一发布未被预算排除",
        "按段独立解码即可", "指令路径差异主要是速度", "按段解释符号规则即可",
        "完整验证后提交是简单方案", "缺下游误差链与可信精度预算", "范围起点与组索引换算即可",
        "容量和写入范围检查即可", "增加分阶段计时即可", "扩展守卫页测试而非业务目标",
        "零组跳过只改变性能", "逐张量调用已有解码器即可", "并行分段提交可能成立但无真实链路",
        "短负载零计时现象未测", "按索引输出诊断字段即可", "只读 span 已支持映射输入",
        "真实溢出但乘后有限性检查即可", "只抽样校验真实存在但完整对照即可"],
    "adc-014": [
        "逐个调用现有归约器即可", "单趟维护极值与最早索引即可", "掩码读取并计数即可",
        "成对遍历与长度检查即可", "按跨度索引即可", "双精度累计状态是简单方案",
        "先转换后归约即可", "并行可重放可能成立但无调度提交链", "常规前缀累计即可",
        "指令分派主要影响性能", "在已有三方法中选择即可", "测试矩阵与报告扩展",
        "依赖不存在的成对/跨度任务", "扩充输入分布与误差报告", "基准已有短数组重复纳秒计时",
        "非有限扫描定位即可", "逻辑越界未复现，已有界内读取", "冷热缓存只是测量环境",
        "性能误差联合报告无正确性路线", "只读 span 已支持映射输入",
        "真实溢出但扩大累计精度即可", "与 B1 同属单精度向量累计根因"],
    "adc-015": [
        "聚合前逐行检查即可，与 F1/B1 同核心", "缺请求身份及窗口边界", "累计桶直接给分位范围",
        "缺事件时间和时钟偏移输入", "附抽样身份不能证明全部请求", "可直接报告不可比较",
        "缺原始请求证据约束", "只有静态元组无上报修订", "增加桶和延迟上下界检查即可",
        "增加带种子样本生成器即可", "集合与补集分别聚合即可", "两个聚合结果逐字段相减",
        "附相邻桶数值即可", "逐字段比较候选并重跑检查", "扩充测试夹具即可",
        "集合去重后聚合即可", "附行身份摘要即可", "序列化输入和结果即可",
        "缺正常漂移模型且只需展示差值", "现有验证已检查全部传入行",
        "真实缺陷但逐行检查即可且题面泄漏症状",
        "真实缺陷但跨字段边界检查即可且题面泄漏漏检规则"],
}
BASELINE_GAPS = {
    "adc-011": "设备只是整数标签，训练与归约同步串行；无异步提交、持久状态或真实故障入口。",
    "adc-012": "同步 feed 返回元组；帧没有消息序号、代次或损坏后安全同步依据。",
    "adc-013": "只支持 4 bit 半字节，单值不会跨机器字；无模型消费者或真实分段提交。",
    "adc-014": "尾部采用安全暂存后整向量读取，非真实掩码加载；无并行提交链。",
    "adc-015": "只有六条静态快照，缺请求来源、事件时间、桶版本与修订；项目内测试泄漏异常节点。",
}


def sha(body):
    return hashlib.sha256(body).hexdigest()


def parse(body):
    section = None
    items = []
    for line in body.decode().splitlines():
        if line.startswith("**") and line.endswith("**"):
            section = line.strip("*")
        match = re.match(r"^(\d+)\. 【困难】(.+)$", line)
        if match:
            prefix = {"0-1代码生成": "G", "Feature迭代": "F", "Bug修复": "B"}[section]
            items.append((f"{prefix}{int(match.group(1))}", section, match.group(2)))
    assert len(items) == 22
    return items


def main():
    HISTORICAL.mkdir(parents=True, exist_ok=True)
    for project in LEVELS:
        prompt = ROOT / project / f"{project}_提示词_1209.md"
        body = prompt.read_bytes()
        destination = HISTORICAL / prompt.name
        if not destination.exists():
            shutil.copy2(prompt, destination)
        assert destination.read_bytes() == body
        items = parse(body)
        assert len(LEVELS[project]) == len(REASONS[project]) == len(items)
        acceptance_path = AUDIT / project / "acceptance.json"
        acceptance = json.loads(acceptance_path.read_text())
        snapshot = acceptance["project"]["snapshotSha256"]
        review_items = []
        for (task_id, category, text), triple, reason in zip(items, LEVELS[project], REASONS[project]):
            assert len(triple) == 3
            dimensions = {}
            for dimension, level in zip(("H1", "H2", "H3"), triple):
                dimensions[dimension] = {"level": "不足困难" if level == "A" else "待验证",
                                          "verdict": "fail" if level == "A" else "pending"}
            verdict = "fail" if "A" in triple else "pending"
            review_items.append({"id": task_id, "category": category, "promptSha256": sha(text.encode()),
                                 "p5Dimensions": dimensions, "p5Verdict": verdict,
                                 "shortestPathOrGap": reason,
                                 "disposition": "retired_p5_below_difficult" if verdict == "fail"
                                                else "research_only_needs_new_baseline"})
        review = {"schemaVersion": 1, "project": project, "originalPrompt": str(destination),
                  "originalPromptSha256": sha(body), "reviewedSnapshotSha256": snapshot,
                  "reviewer": "independent read-only agent",
                  "rule": "all H1/H2/H3 >= 困难; any fail rejects, unknown stays pending",
                  "baselineGap": BASELINE_GAPS[project], "items": review_items}
        review_path = HERE / f"{project}-p5-review.json"
        review_path.write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n")
        acceptance["status"] = "p5_redesign_required"
        acceptance["currentWrittenCounts"] = {key: 0 for key in COUNT}
        acceptance["qualificationShortfall"] = COUNT
        acceptance["formattedPrompt"] = None
        acceptance["researchGoals"] = [
            {"id": item["id"], "status": "research_only_needs_new_baseline",
             "p5": "pending", "reason": item["shortestPathOrGap"]}
            for item in review_items if item["p5Verdict"] == "pending"]
        acceptance["historicalTasks"] = [
            {"id": item["id"], "status": item["disposition"],
             "originalPromptFile": str(destination), "promptSha256": item["promptSha256"],
             "p5Review": str(review_path)}
            for item in review_items]
        acceptance["review"]["independent"] = True
        acceptance["review"]["P5"] = "failed_or_pending_no_pass"
        acceptance["review"]["verdict"] = "redesign_required"
        acceptance["review"]["report"] = str(review_path)
        acceptance["promptBank"]["newEntries"] = 0
        acceptance_path.write_text(json.dumps(acceptance, ensure_ascii=False, indent=2) + "\n")
        prompt.unlink()
        fail = sum(item["p5Verdict"] == "fail" for item in review_items)
        pending = len(review_items) - fail
        print(project, "retired", fail, "failed", pending, "pending", sha(body))


if __name__ == "__main__":
    main()
